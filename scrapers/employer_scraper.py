"""
Employer scraping module for Glassdoor and other sources.
"""
import time
import re
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from config import SCRAPER_DELAY, RATE_LIMIT_DELAY, USER_AGENT, GLASSDOOR_URL
from database import get_connection


class EmployerScraper:
    """Base class for employer scrapers."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.delay = SCRAPER_DELAY
        
    def scrape_employer(self, company_name: str) -> Dict:
        """Scrape employer information. Override in subclasses."""
        raise NotImplementedError
        
    def save_employer(self, employer_data: Dict):
        """Save employer to database."""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            name = employer_data.get('name')
            
            # Check if employer exists
            cursor.execute('SELECT id FROM employers WHERE name = ?', (name,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing employer
                update_fields = []
                update_values = []
                
                for key, value in employer_data.items():
                    if key != 'name' and value is not None:
                        update_fields.append(f"{key} = ?")
                        update_values.append(value)
                
                if update_fields:
                    update_values.append(name)
                    update_fields.append("updated_at = CURRENT_TIMESTAMP")
                    cursor.execute(f'''
                        UPDATE employers 
                        SET {', '.join(update_fields)}
                        WHERE name = ?
                    ''', update_values)
                    conn.commit()
                    print(f"Updated employer: {name}")
                    
                cursor.execute('SELECT * FROM employers WHERE name = ?', (name,))
                return dict(cursor.fetchone())
            else:
                # Create new employer
                cursor.execute('''
                    INSERT INTO employers (
                        name, website, industry, size, headquarters, description,
                        glassdoor_url, overall_rating, culture_rating, compensation_rating,
                        work_life_balance_rating, review_count, interview_tips,
                        interview_difficulty, interview_experience,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ''', (
                    name,
                    employer_data.get('website'),
                    employer_data.get('industry'),
                    employer_data.get('size'),
                    employer_data.get('headquarters'),
                    employer_data.get('description'),
                    employer_data.get('glassdoor_url'),
                    employer_data.get('overall_rating'),
                    employer_data.get('culture_rating'),
                    employer_data.get('compensation_rating'),
                    employer_data.get('work_life_balance_rating'),
                    employer_data.get('review_count', 0),
                    employer_data.get('interview_tips'),
                    employer_data.get('interview_difficulty'),
                    employer_data.get('interview_experience')
                ))
                
                employer_id = cursor.lastrowid
                conn.commit()
                print(f"Saved employer: {name}")
                
                cursor.execute('SELECT * FROM employers WHERE id = ?', (employer_id,))
                return dict(cursor.fetchone())
                
        except Exception as e:
            conn.rollback()
            print(f"Error saving employer: {e}")
            return None


class GlassdoorScraper(EmployerScraper):
    """Glassdoor employer scraper."""
    
    def __init__(self):
        super().__init__()
        self.base_url = GLASSDOOR_URL
        self.driver = None
        
    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument(f'user-agent={USER_AGENT}')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
    def _parse_rating(self, text: str) -> Optional[float]:
        """Parse rating from text."""
        if not text:
            return None
        try:
            # Extract number from text like "4.5", "4,5", "4/5", etc.
            match = re.search(r'(\d+[.,]?\d*)', text.replace(',', '.'))
            if match:
                return float(match.group(1))
        except:
            pass
        return None
        
    def scrape_employer(self, company_name: str) -> Dict:
        """Scrape employer information from Glassdoor."""
        if not self.driver:
            self._setup_driver()
            
        employer_data = {
            'name': company_name,
            'glassdoor_url': None,
            'overall_rating': None,
            'culture_rating': None,
            'compensation_rating': None,
            'work_life_balance_rating': None,
            'review_count': 0,
            'interview_tips': None,
            'interview_difficulty': None,
            'interview_experience': None,
            'description': None,
            'industry': None,
            'size': None,
            'headquarters': None,
            'website': None
        }
        
        try:
            # Search for company on Glassdoor
            search_url = f"{self.base_url}/Reviews/company-reviews.htm"
            params = {'sc.keyword': company_name}
            
            self.driver.get(search_url)
            time.sleep(3)
            
            # Try to find company in search results or navigate to company page
            try:
                # Look for first result link
                company_link = self.driver.find_element(
                    By.CSS_SELECTOR, 
                    "a[data-test='cell-Reviews-url'], a[href*='/Reviews/']"
                )
                company_url = company_link.get_attribute('href')
                
                if company_url and not company_url.startswith('http'):
                    company_url = self.base_url + company_url
                    
                employer_data['glassdoor_url'] = company_url
                
                # Navigate to company page
                self.driver.get(company_url)
                time.sleep(3)
                
                # Parse company page
                page_source = self.driver.page_source
                soup = BeautifulSoup(page_source, 'html.parser')
                
                # Extract overall rating
                rating_elem = soup.find(['span', 'div'], class_=re.compile(r'rating|score', re.I))
                if rating_elem:
                    employer_data['overall_rating'] = self._parse_rating(rating_elem.get_text())
                
                # Extract sub-ratings
                rating_sections = soup.find_all(['div', 'span'], class_=re.compile(r'rating', re.I))
                for section in rating_sections:
                    text = section.get_text().lower()
                    rating_value = self._parse_rating(section.get_text())
                    
                    if 'culture' in text and not employer_data['culture_rating']:
                        employer_data['culture_rating'] = rating_value
                    elif 'compensation' in text or 'comp' in text and not employer_data['compensation_rating']:
                        employer_data['compensation_rating'] = rating_value
                    elif 'work' in text and 'life' in text and not employer_data['work_life_balance_rating']:
                        employer_data['work_life_balance_rating'] = rating_value
                
                # Extract review count
                review_count_elem = soup.find(['span', 'div'], class_=re.compile(r'review.*count|count.*review', re.I))
                if review_count_elem:
                    review_text = review_count_elem.get_text()
                    match = re.search(r'(\d+(?:,\d+)?)', review_text.replace(',', ''))
                    if match:
                        employer_data['review_count'] = int(match.group(1))
                
                # Extract company description
                desc_elem = soup.find(['div', 'p'], class_=re.compile(r'description|about', re.I))
                if desc_elem:
                    employer_data['description'] = desc_elem.get_text(strip=True)[:1000]  # Limit length
                
                # Extract company info (industry, size, headquarters)
                info_section = soup.find(['div', 'section'], class_=re.compile(r'info|details|overview', re.I))
                if info_section:
                    info_text = info_section.get_text()
                    
                    # Extract industry
                    industry_match = re.search(r'Industry[:\s]+([^\n]+)', info_text, re.I)
                    if industry_match:
                        employer_data['industry'] = industry_match.group(1).strip()
                    
                    # Extract size
                    size_match = re.search(r'Size[:\s]+([^\n]+)', info_text, re.I)
                    if size_match:
                        employer_data['size'] = size_match.group(1).strip()
                    
                    # Extract headquarters
                    hq_match = re.search(r'Headquarters[:\s]+([^\n]+)', info_text, re.I)
                    if hq_match:
                        employer_data['headquarters'] = hq_match.group(1).strip()
                
                # Extract website
                website_elem = soup.find('a', href=re.compile(r'^https?://', re.I))
                if website_elem and 'glassdoor' not in website_elem['href'].lower():
                    employer_data['website'] = website_elem['href']
                
                # Navigate to interviews section for interview tips
                try:
                    interview_link = self.driver.find_element(
                        By.XPATH,
                        "//a[contains(@href, 'Interviews') or contains(text(), 'Interview')]"
                    )
                    interview_url = interview_link.get_attribute('href')
                    
                    if interview_url:
                        if not interview_url.startswith('http'):
                            interview_url = self.base_url + interview_url
                            
                        self.driver.get(interview_url)
                        time.sleep(3)
                        
                        interview_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                        
                        # Extract interview difficulty
                        difficulty_elem = interview_soup.find(['div', 'span'], class_=re.compile(r'difficulty', re.I))
                        if difficulty_elem:
                            difficulty_text = difficulty_elem.get_text().lower()
                            if 'easy' in difficulty_text:
                                employer_data['interview_difficulty'] = 'Easy'
                            elif 'medium' in difficulty_text:
                                employer_data['interview_difficulty'] = 'Medium'
                            elif 'hard' in difficulty_text:
                                employer_data['interview_difficulty'] = 'Hard'
                        
                        # Extract interview tips/experiences
                        tips_section = interview_soup.find(['div', 'section'], class_=re.compile(r'tip|experience|question', re.I))
                        if tips_section:
                            tips = []
                            tip_items = tips_section.find_all(['div', 'li', 'p'], limit=5)
                            for tip in tip_items:
                                tip_text = tip.get_text(strip=True)
                                if tip_text and len(tip_text) > 20:
                                    tips.append(tip_text)
                            if tips:
                                employer_data['interview_tips'] = '\n\n'.join(tips)
                                
                except Exception as e:
                    print(f"Could not extract interview information: {e}")
                
            except Exception as e:
                print(f"Could not find company on Glassdoor: {e}")
                print(f"Note: Glassdoor has anti-scraping measures. This is a basic implementation.")
                
        except Exception as e:
            print(f"Error scraping Glassdoor: {e}")
            print(f"Note: Glassdoor may require authentication or have rate limiting.")
        finally:
            if self.driver:
                self.driver.quit()
                
        return employer_data
    
    def scrape_employers_from_jobs(self, max_companies: int = 50):
        """Scrape employer data for companies with open jobs."""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            # Get unique companies from jobs
            cursor.execute('''
                SELECT DISTINCT company_name 
                FROM jobs 
                WHERE company_name IS NOT NULL 
                LIMIT ?
            ''', (max_companies,))
            
            companies = [row['company_name'] for row in cursor.fetchall()]
            
            print(f"Found {len(companies)} unique companies to scrape...")
            
            for i, company_name in enumerate(companies, 1):
                print(f"\n[{i}/{len(companies)}] Scraping {company_name}...")
                
                # Check if already exists with Glassdoor data
                cursor.execute('SELECT glassdoor_url FROM employers WHERE name = ?', (company_name,))
                existing = cursor.fetchone()
                if existing and existing['glassdoor_url']:
                    print(f"  Already has Glassdoor data, skipping...")
                    continue
                
                employer_data = self.scrape_employer(company_name)
                if employer_data:
                    self.save_employer(employer_data)
                    
                time.sleep(RATE_LIMIT_DELAY)  # Be respectful with rate limiting
                
        except Exception as e:
            print(f"Error scraping employers from jobs: {e}")
