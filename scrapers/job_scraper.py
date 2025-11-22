"""
Job scraping module for various job boards.
"""
import time
import re
import os
from datetime import datetime
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

from config import SCRAPER_DELAY, RATE_LIMIT_DELAY, USER_AGENT, LINKEDIN_EMAIL, LINKEDIN_PASSWORD
from database import get_connection


def _get_chromedriver_path():
    """Get the correct chromedriver executable path, avoiding text files."""
    driver_path = ChromeDriverManager().install()
    driver_dir = os.path.dirname(driver_path)
    
    # Check for actual chromedriver executable in various locations
    # Priority: look for files named exactly "chromedriver" (not THIRD_PARTY_NOTICES, etc.)
    possible_paths = [
        os.path.join(driver_dir, 'chromedriver-mac-arm64', 'chromedriver'),
        os.path.join(driver_dir, 'chromedriver-mac-x64', 'chromedriver'),
        os.path.join(driver_dir, 'chromedriver'),
    ]
    
    # Also check if the original path's directory has a file named "chromedriver"
    if os.path.dirname(driver_path):
        parent_dir = os.path.dirname(driver_path)
        if os.path.isdir(parent_dir):
            for item in os.listdir(parent_dir):
                if item == 'chromedriver' and not item.startswith('THIRD_PARTY'):
                    possible_paths.insert(0, os.path.join(parent_dir, item))
    
    # Add original as last fallback
    if driver_path not in possible_paths:
        possible_paths.append(driver_path)
    
    for path in possible_paths:
        if not os.path.exists(path):
            continue
            
        # Skip if it's a text file (THIRD_PARTY_NOTICES, LICENSE, etc.)
        basename = os.path.basename(path).lower()
        if 'third_party' in basename or 'license' in basename:
            continue
            
        # Check if it's the actual binary (not a text file)
        try:
            with open(path, 'rb') as f:
                header = f.read(4)
                # ELF magic number or Mach-O magic (32-bit or 64-bit)
                is_binary = (header.startswith(b'\x7fELF') or 
                           header.startswith(b'\xfe\xed\xfa\xce') or  # Mach-O 32-bit
                           header.startswith(b'\xce\xfa\xed\xfe') or  # Mach-O 32-bit (big endian)
                           header.startswith(b'\xcf\xfa\xed\xfe') or  # Mach-O 64-bit
                           header.startswith(b'\xfe\xed\xfa\xcf'))     # Mach-O 64-bit (big endian)
                
                if is_binary:
                    # Make it executable
                    os.chmod(path, 0o755)
                    return path
        except Exception:
            # If we can't read it, try to make it executable anyway if it's named chromedriver
            if os.path.basename(path) == 'chromedriver':
                try:
                    os.chmod(path, 0o755)
                    if os.path.getsize(path) > 1000000:  # If it's large (>1MB), likely the real binary
                        return path
                except:
                    pass
    
    # If nothing found, return original and let it fail with a better error
    return driver_path


class JobScraper:
    """Base class for job scrapers."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.delay = SCRAPER_DELAY
        
    def scrape_jobs(self, search_query: str, max_results: int = 50) -> List[Dict]:
        """Scrape jobs from the source. Override in subclasses."""
        raise NotImplementedError
        
    def save_job(self, job_data: Dict):
        """Save job to database."""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            job_url = job_data.get('job_url')
            
            # Check if job already exists
            cursor.execute('SELECT id FROM jobs WHERE job_url = ?', (job_url,))
            existing_job = cursor.fetchone()
            if existing_job:
                print(f"Job already exists: {job_data.get('title')}")
                return dict(existing_job)
            
            # Find or create employer
            employer_id = None
            company_name = job_data.get('company_name')
            if company_name:
                cursor.execute('SELECT id FROM employers WHERE name = ?', (company_name,))
                employer = cursor.fetchone()
                
                if employer:
                    employer_id = employer['id']
                else:
                    # Create new employer
                    cursor.execute('''
                        INSERT INTO employers (name, created_at, updated_at)
                        VALUES (?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    ''', (company_name,))
                    employer_id = cursor.lastrowid
            
            # Prepare dates
            posted_date = job_data.get('posted_date')
            if posted_date and hasattr(posted_date, 'isoformat'):
                posted_date = posted_date.isoformat()
            elif posted_date:
                posted_date = str(posted_date)
            
            application_deadline = job_data.get('application_deadline')
            if application_deadline and hasattr(application_deadline, 'isoformat'):
                application_deadline = application_deadline.isoformat()
            elif application_deadline:
                application_deadline = str(application_deadline)
            
            # Insert job
            cursor.execute('''
                INSERT INTO jobs (
                    title, company_name, location, description, job_url, source,
                    posted_date, application_deadline, salary_range, employment_type,
                    employer_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (
                job_data.get('title', ''),
                company_name,
                job_data.get('location'),
                job_data.get('description'),
                job_url,
                job_data.get('source'),
                posted_date,
                application_deadline,
                job_data.get('salary_range'),
                job_data.get('employment_type'),
                employer_id
            ))
            
            job_id = cursor.lastrowid
            conn.commit()
            print(f"Saved job: {job_data.get('title')} at {company_name}")
            
            # Return saved job data
            cursor.execute('SELECT * FROM jobs WHERE id = ?', (job_id,))
            return dict(cursor.fetchone())
            
        except Exception as e:
            conn.rollback()
            print(f"Error saving job: {e}")
            return None


class IndeedScraper(JobScraper):
    """Indeed.com job scraper - uses Selenium to avoid anti-bot measures."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.indeed.com/jobs"
        self.driver = None
        
    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument(f'user-agent={USER_AGENT}')
        
        driver_path = _get_chromedriver_path()
        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        # Hide webdriver property
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
    def scrape_jobs(self, search_query: str, location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Indeed."""
        if not self.driver:
            self._setup_driver()
            
        jobs = []
        
        try:
            params = {
                'q': search_query,
                'l': location,
                'limit': min(max_results, 50)
            }
            
            url = f"{self.base_url}?q={params['q']}"
            if params['l']:
                url += f"&l={params['l']}"
            url += f"&limit={params['limit']}"
            
            self.driver.get(url)
            time.sleep(3)  # Wait for page to load
            
            # Get page source and parse
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Debug: Save page source to see what we're getting
            if len(jobs) == 0:
                print(f"Page loaded successfully. Checking for job listings...")
            
            # Indeed job card selectors - try multiple patterns
            job_cards = soup.find_all('div', class_=re.compile(r'job_seen_beacon|jobsearch-SerpJobCard|result', re.I))
            if not job_cards:
                # Try alternative selectors
                job_cards = soup.find_all('div', {'data-jk': True})  # Indeed uses data-jk attribute
            if not job_cards:
                job_cards = soup.find_all('td', class_=re.compile(r'resultContent', re.I))
            
            if len(jobs) == 0:
                print(f"Found {len(job_cards)} potential job cards on the page")
            
            for card in job_cards[:max_results]:
                try:
                    # Extract job title
                    title_elem = card.find('h2', class_=re.compile(r'title|jobTitle', re.I))
                    if not title_elem:
                        continue
                    
                    title_link = title_elem.find('a')
                    title = title_link.get_text(strip=True) if title_link else title_elem.get_text(strip=True)
                    job_url = title_link['href'] if title_link and title_link.get('href') else ''
                    
                    # Make URL absolute
                    if job_url and not job_url.startswith('http'):
                        job_url = 'https://www.indeed.com' + job_url
                    
                    # Extract company name
                    company_elem = card.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown'
                    
                    # Extract location
                    location_elem = card.find(['div', 'span'], {'data-testid': 'job-location'}) or \
                                   card.find(['div', 'span'], class_=re.compile(r'location', re.I))
                    location = location_elem.get_text(strip=True) if location_elem else ''
                    
                    # Extract description snippet
                    desc_elem = card.find('div', class_=re.compile(r'summary', re.I))
                    description = desc_elem.get_text(strip=True) if desc_elem else ''
                    
                    # Extract salary if available
                    salary_elem = card.find(['span', 'div'], class_=re.compile(r'salary', re.I))
                    salary = salary_elem.get_text(strip=True) if salary_elem else None
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location,
                        'job_url': job_url,
                        'source': 'indeed',
                        'description': description[:500],  # Limit description length
                        'salary_range': salary,
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job from Indeed: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping Indeed: {e}")
            print("Note: Indeed may have anti-scraping measures. Try reducing max_results or adding delays.")
        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None
            
        return jobs


class MonsterScraper(JobScraper):
    """Monster.com job scraper - uses Selenium to avoid anti-bot measures."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.monster.com/jobs/search"
        self.driver = None
        
    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument(f'user-agent={USER_AGENT}')
        
        driver_path = _get_chromedriver_path()
        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        # Hide webdriver property
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
    def scrape_jobs(self, search_query: str, location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Monster."""
        if not self.driver:
            self._setup_driver()
            
        jobs = []
        
        try:
            params = {
                'q': search_query,
                'where': location,
                'page': 1
            }
            
            url = f"{self.base_url}?q={params['q']}"
            if params['where']:
                url += f"&where={params['where']}"
            
            self.driver.get(url)
            time.sleep(3)  # Wait for page to load
            
            # Get page source and parse
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Monster job card selectors
            job_cards = soup.find_all(['div', 'section'], class_=re.compile(r'card-content|job-card', re.I))
            
            for card in job_cards[:max_results]:
                try:
                    # Extract job title and link
                    title_elem = card.find('h2') or card.find('h3') or card.find('a', class_=re.compile(r'title', re.I))
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    job_link = title_elem.find('a') if title_elem.name != 'a' else title_elem
                    job_url = job_link['href'] if job_link and job_link.get('href') else ''
                    
                    if job_url and not job_url.startswith('http'):
                        job_url = 'https://www.monster.com' + job_url
                    
                    # Extract company
                    company_elem = card.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown'
                    
                    # Extract location
                    location_elem = card.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    location = location_elem.get_text(strip=True) if location_elem else ''
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location,
                        'job_url': job_url,
                        'source': 'monster',
                        'description': '',
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job from Monster: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping Monster: {e}")
            print("Note: Monster may have anti-scraping measures. Try reducing max_results or adding delays.")
        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None
            
        return jobs


class LinkedInScraper(JobScraper):
    """LinkedIn job scraper - NOTE: LinkedIn has strong anti-scraping measures."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.linkedin.com/jobs/search"
        self.driver = None
        
    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument(f'user-agent={USER_AGENT}')
        
        driver_path = _get_chromedriver_path()
        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
    def _login(self):
        """Login to LinkedIn (optional, some jobs are public)."""
        if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
            print("LinkedIn credentials not provided. Attempting to scrape public jobs only.")
            return False
            
        try:
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(self.delay)
            
            email_input = self.driver.find_element(By.ID, "username")
            password_input = self.driver.find_element(By.ID, "password")
            
            email_input.send_keys(LINKEDIN_EMAIL)
            password_input.send_keys(LINKEDIN_PASSWORD)
            
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            time.sleep(3)
            return True
        except Exception as e:
            print(f"Login failed: {e}")
            return False
    
    def scrape_jobs(self, search_query: str, location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from LinkedIn.
        
        WARNING: LinkedIn has strong anti-scraping measures and may block requests.
        Consider using Indeed or Monster instead for more reliable scraping.
        """
        if not self.driver:
            self._setup_driver()
            
        jobs = []
        
        try:
            # Build search URL
            params = {
                'keywords': search_query,
                'location': location,
                'f_TPR': 'r86400'  # Past 24 hours
            }
            url = f"{self.base_url}?{'&'.join([f'{k}={v}' for k, v in params.items() if v])}"
            
            self.driver.get(url)
            time.sleep(3)
            
            # Scroll and load more jobs
            for _ in range(max_results // 25):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            # Extract job listings
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.job-search-card")
            
            for card in job_cards[:max_results]:
                try:
                    title_elem = card.find_element(By.CSS_SELECTOR, "h3.base-search-card__title")
                    company_elem = card.find_element(By.CSS_SELECTOR, "h4.base-search-card__subtitle")
                    location_elem = card.find_element(By.CSS_SELECTOR, "span.job-search-card__location")
                    link_elem = card.find_element(By.CSS_SELECTOR, "a.base-card__full-link")
                    
                    job_data = {
                        'title': title_elem.text.strip(),
                        'company_name': company_elem.text.strip(),
                        'location': location_elem.text.strip(),
                        'job_url': link_elem.get_attribute('href'),
                        'source': 'linkedin',
                        'description': '',  # Would need to visit individual page
                        'posted_date': None  # Would need to parse
                    }
                    
                    jobs.append(job_data)
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping LinkedIn: {e}")
            print("Note: LinkedIn often blocks scrapers. Consider using Indeed or Monster instead.")
        finally:
            if self.driver:
                self.driver.quit()
                
        return jobs


class YUCareerScraper(JobScraper):
    """YU Career website scraper."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.yu.edu/career"
        
    def scrape_jobs(self, search_query: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from YU Career website."""
        jobs = []
        
        try:
            # This is a template - actual YU Career site structure may vary
            # You'll need to inspect the actual website and adjust selectors
            
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Example selectors (adjust based on actual site structure)
            # Common patterns for job listings:
            job_listings = soup.find_all(['div', 'li', 'article'], class_=re.compile(r'job|listing|position', re.I))
            
            for listing in job_listings[:max_results]:
                try:
                    # Extract job information
                    title_elem = listing.find(['h2', 'h3', 'a'], class_=re.compile(r'title|heading', re.I))
                    company_elem = listing.find(['span', 'div'], class_=re.compile(r'company|employer', re.I))
                    location_elem = listing.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    link_elem = listing.find('a', href=True)
                    
                    if not title_elem:
                        continue
                    
                    job_data = {
                        'title': title_elem.get_text(strip=True),
                        'company_name': company_elem.get_text(strip=True) if company_elem else 'Unknown',
                        'location': location_elem.get_text(strip=True) if location_elem else '',
                        'job_url': link_elem['href'] if link_elem else '',
                        'source': 'yu_career',
                        'description': '',
                        'posted_date': None
                    }
                    
                    # Make URL absolute if relative
                    if job_data['job_url'] and not job_data['job_url'].startswith('http'):
                        job_data['job_url'] = self.base_url + job_data['job_url']
                    
                    jobs.append(job_data)
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job listing: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping YU Career: {e}")
            print(f"Note: You may need to adjust selectors based on the actual website structure.")
            
        return jobs


class ZipRecruiterScraper(JobScraper):
    """ZipRecruiter.com job scraper - good alternative to LinkedIn."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.ziprecruiter.com/jobs-search"
        
    def scrape_jobs(self, search_query: str, location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from ZipRecruiter."""
        jobs = []
        
        try:
            params = {
                'search': search_query,
                'location': location
            }
            
            url = f"{self.base_url}?search={params['search']}"
            if params['location']:
                url += f"&location={params['location']}"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # ZipRecruiter job card selectors
            job_cards = soup.find_all(['article', 'div'], class_=re.compile(r'job_content|job_result', re.I))
            
            for card in job_cards[:max_results]:
                try:
                    # Extract job title
                    title_elem = card.find('h2') or card.find('a', class_=re.compile(r'title', re.I))
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    job_link = title_elem.find('a') if title_elem.name != 'a' else title_elem
                    job_url = job_link['href'] if job_link and job_link.get('href') else ''
                    
                    if job_url and not job_url.startswith('http'):
                        job_url = 'https://www.ziprecruiter.com' + job_url
                    
                    # Extract company
                    company_elem = card.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown'
                    
                    # Extract location
                    location_elem = card.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    location = location_elem.get_text(strip=True) if location_elem else ''
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location,
                        'job_url': job_url,
                        'source': 'ziprecruiter',
                        'description': '',
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job from ZipRecruiter: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping ZipRecruiter: {e}")
            
        return jobs


class BrighterMondayScraper(JobScraper):
    """BrighterMonday.co.ke scraper - Kenyan job board (uses Selenium for JS-rendered content)."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.brightermonday.co.ke"
        self.driver = None
        
    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument(f'user-agent={USER_AGENT}')
        
        driver_path = _get_chromedriver_path()
        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        # Hide webdriver property
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from BrighterMonday Kenya."""
        jobs = []
        
        try:
            # Use Selenium since page likely uses JavaScript
            if not self.driver:
                self._setup_driver()
            
            # Build search URL
            url = f"{self.base_url}/jobs"
            
            params = {}
            if search_query:
                params['q'] = search_query
            if location:
                params['location'] = location
            
            if params:
                url += "?" + "&".join([f"{k}={v.replace(' ', '+')}" for k, v in params.items()])
            
            print(f"Loading page: {url}")
            self.driver.get(url)
            time.sleep(3)  # Wait for JavaScript to load content
            
            # Get page source after JavaScript execution
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # BrighterMonday uses job listings - look for links to /job/ paths
            # Also look for job cards with job information
            job_links = soup.find_all('a', href=re.compile(r'/job/', re.I))
            
            # If no /job/ links, try other patterns
            if not job_links:
                # Try looking for common job listing patterns, but exclude navigation
                all_job_links = soup.find_all('a', href=re.compile(r'jobs|vacancy|position', re.I))
                
                # Filter out navigation and category links
                exclude_patterns = [
                    r'/jobs$',  # Just "/jobs" - category page
                    r'job-vacancies$',  # Category
                    r'post-a-job',  # Employer action
                    r'job-market-news',  # News section
                    r'job-search-advice',  # Advice section
                    r'cv-review',  # Services
                    r'contact',  # Contact page
                    r'privacy',  # Privacy policy
                    r'terms',  # Terms
                    r'about',  # About page
                    r'career-development',  # Category
                    r'life-at-work',  # Category
                ]
                
                job_links = []
                for link in all_job_links:
                    href = link.get('href', '').lower()
                    text = link.get_text(strip=True).lower()
                    
                    # Skip navigation links
                    should_exclude = False
                    for pattern in exclude_patterns:
                        if re.search(pattern, href, re.I) or re.search(pattern, text, re.I):
                            should_exclude = True
                            break
                    
                    if should_exclude:
                        continue
                    
                    # Skip very short or very long text (likely not job titles)
                    if len(text) < 5 or len(text) > 150:
                        continue
                    
                    # Must have job-related keywords or look like a job title
                    job_keywords = ['engineer', 'developer', 'manager', 'assistant', 'officer', 'representative', 
                                  'executive', 'administrator', 'technician', 'analyst', 'director', 'coordinator',
                                  'clerk', 'accountant', 'tutor', 'teacher', 'sales', 'marketing', 'hr', 'it']
                    
                    if not any(keyword in text for keyword in job_keywords) and not re.search(r'\b(ceo|cto|cfo|po)\b', text, re.I):
                        # But allow if it has uppercase words that look like job titles
                        words = text.split()
                        uppercase_words = [w for w in words if w and w[0].isupper()]
                        if len(uppercase_words) < 2:  # Need at least 2 capitalized words for job title
                            continue
                    
                    job_links.append(link)
            
            processed_urls = set()
            
            for link in job_links[:max_results * 2]:  # Get more links in case some are duplicates
                try:
                    job_url = link.get('href', '')
                    if not job_url or job_url in processed_urls:
                        continue
                    
                    processed_urls.add(job_url)
                    
                    # Make URL absolute
                    if job_url and not job_url.startswith('http'):
                        job_url = self.base_url + job_url
                    
                    # Extract title
                    title = link.get_text(strip=True)
                    if not title:
                        # Try finding title in parent elements
                        parent = link.find_parent(['div', 'article', 'li', 'h2', 'h3'])
                        if parent:
                            title_elem = parent.find(['h2', 'h3', 'h4'])
                            if title_elem:
                                title = title_elem.get_text(strip=True)
                    
                    if not title or len(title) < 5:
                        continue
                    
                    # Additional validation: skip if looks like navigation/category
                    title_lower = title.lower()
                    nav_phrases = ['job vacancies', 'post a job', 'job market news', 'job search advice',
                                 'cv review', 'contact us', 'privacy policy', 'terms', 'about', 
                                 'career development', 'life at work', 'accounting, auditing', 'admin & office']
                    if any(phrase in title_lower for phrase in nav_phrases):
                        continue
                    
                    # Skip if it's just numbers or very generic
                    if re.match(r'^\d+$', title) or len(title.split()) < 2:
                        continue
                    
                    # Find parent container for more info
                    container = link.find_parent(['div', 'article', 'li'])
                    company_name = 'Unknown'
                    location_text = location or 'Nairobi'
                    salary = None
                    description = ''
                    work_type = None
                    
                    if container:
                        # Extract company name - look for text patterns or specific elements
                        container_text = container.get_text()
                        
                        # Basic validation: skip obvious non-jobs
                        # Skip category links (end with numbers like "IT & Telecoms174")  
                        if re.search(r'\d{2,}$', title.strip()):  # Ends with 2+ digits - likely category count
                            continue
                        
                        # Skip category patterns like "Accounting, Auditing & Finance" with numbers
                        if re.search(r',\s*[A-Z].*\d', title) or re.search(r'&\s*[A-Z].*\d', title):
                            continue
                        
                        # Skip single word category names
                        if len(title.split()) == 1 and title.lower() in ['accounting', 'admin', 'creative', 'engineering', 'hospitality', 'it', 'marketing', 'sales', 'legal']:
                            continue
                        
                        # Skip if container text is too short (likely navigation)
                        if not container_text or len(container_text) < 10:
                            continue
                        
                        # Skip navigation items that are clearly not jobs
                        nav_keywords = ['job vacancies', 'post a job', 'cv review', 'contact us', 'privacy', 'terms', 'about us']
                        if any(keyword in title.lower() for keyword in nav_keywords):
                            continue
                        
                        # Try to find company name (often appears after title)
                        company_patterns = [
                            r'Anonymous Employer',
                            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Limited|Ltd|Inc|LLC))',
                        ]
                        
                        for pattern in company_patterns:
                            match = re.search(pattern, container_text)
                            if match:
                                company_name = match.group(0).strip()
                                break
                        
                        # Look for company in specific elements
                        company_elem = container.find(['span', 'div', 'a'], class_=re.compile(r'company|employer', re.I))
                        if company_elem:
                            company_text = company_elem.get_text(strip=True)
                            if company_text and len(company_text) > 2:
                                company_name = company_text
                        
                        # Extract location
                        location_elem = container.find(['span', 'div'], class_=re.compile(r'location|place|area', re.I))
                        if location_elem:
                            location_text = location_elem.get_text(strip=True)
                        else:
                            # Look for location in text (Nairobi, Mombasa, Kisumu, etc.)
                            location_match = re.search(r'\b(Nairobi|Mombasa|Kisumu|Nakuru|Thika|Remote)\b', container_text, re.I)
                            if location_match:
                                location_text = location_match.group(1)
                        
                        # Extract salary (KSh format)
                        salary_match = re.search(r'KSh\s*([\d,\s-]+)', container_text)
                        if salary_match:
                            salary = 'KSh ' + salary_match.group(1).strip()
                        
                        # Extract work type
                        work_type_match = re.search(r'\b(Full Time|Part Time|Contract|Internship)\b', container_text, re.I)
                        if work_type_match:
                            work_type = work_type_match.group(1)
                        
                        # Extract description snippet
                        desc_elem = container.find(['div', 'p'], class_=re.compile(r'description|summary|details', re.I))
                        if desc_elem:
                            description = desc_elem.get_text(strip=True)
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location_text,
                        'job_url': job_url,
                        'source': 'brightermonday',
                        'description': description[:500] if description else '',
                        'salary_range': salary,
                        'employment_type': work_type,
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    
                    if len(jobs) >= max_results:
                        break
                        
                    time.sleep(self.delay)
                    
                except Exception as e:
                    print(f"Error extracting job from BrighterMonday: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping BrighterMonday: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Clean up driver
            if self.driver:
                try:
                    self.driver.quit()
                    self.driver = None
                except:
                    pass
            
        return jobs
