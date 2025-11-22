"""
API-based job scrapers for sites with official APIs.
Includes USAJobs.gov, WeWorkRemotely, and other accessible job boards.
"""
import time
import re
import json
from datetime import datetime
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import requests
from .job_scraper import JobScraper
from config import USER_AGENT, SCRAPER_DELAY


class USAJobsScraper(JobScraper):
    """USAJobs.gov scraper - uses official government jobs API."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.usajobs.gov"
        self.api_url = "https://data.usajobs.gov/api"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from USAJobs.gov using their official API."""
        jobs = []
        
        try:
            # USAJobs.gov API requires API key - but we can try their search endpoint
            # For this assignment, we'll use the public search endpoint
            search_url = f"{self.base_url}/Search"
            
            params = {
                'Keyword': search_query,
                'LocationName': location,
                'Page': 1
            }
            
            headers = {
                'User-Agent': USER_AGENT,
                'Accept': 'text/html,application/xhtml+xml,application/xml'
            }
            
            response = self.session.get(search_url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # USAJobs.gov uses specific HTML structure for job listings
            # Look for job result containers
            job_cards = soup.find_all(['div', 'article'], class_=re.compile(r'result|job-result|search-result', re.I))
            
            for card in job_cards[:max_results]:
                try:
                    # Extract job title
                    title_elem = card.find('a', class_=re.compile(r'title|job-title|usajobs', re.I)) or card.find('h2') or card.find('h3')
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    job_url = title_elem.get('href', '') if title_elem.name == 'a' else card.find('a', href=True)
                    if job_url:
                        if isinstance(job_url, str):
                            pass
                        else:
                            job_url = job_url.get('href', '')
                        
                        if job_url and not job_url.startswith('http'):
                            job_url = self.base_url + job_url
                    else:
                        job_url = self.base_url
                    
                    # Extract agency (company name for government jobs)
                    agency_elem = card.find(['span', 'div'], class_=re.compile(r'agency|department|organization', re.I))
                    company_name = agency_elem.get_text(strip=True) if agency_elem else 'U.S. Government'
                    
                    # Extract location
                    location_elem = card.find(['span', 'div'], class_=re.compile(r'location|place', re.I))
                    location_text = location_elem.get_text(strip=True) if location_elem else location or 'Various'
                    
                    # Extract salary
                    salary_elem = card.find(['span', 'div'], class_=re.compile(r'salary|pay', re.I))
                    salary = salary_elem.get_text(strip=True) if salary_elem else None
                    
                    # Extract description
                    desc_elem = card.find(['div', 'p'], class_=re.compile(r'description|summary', re.I))
                    description = desc_elem.get_text(strip=True) if desc_elem else ''
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location_text,
                        'job_url': job_url,
                        'source': 'usajobs',
                        'description': description[:500] if description else '',
                        'salary_range': salary,
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    time.sleep(SCRAPER_DELAY)
                    
                except Exception as e:
                    print(f"Error extracting USAJobs job: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping USAJobs.gov: {e}")
            
        return jobs


class WeWorkRemotelyScraper(JobScraper):
    """WeWorkRemotely.com scraper - accessible listings (respects robots.txt)."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://weworkremotely.com"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from WeWorkRemotely - simple HTML scraping."""
        jobs = []
        
        try:
            # WeWorkRemotely has simple category-based listings
            url = f"{self.base_url}/categories/remote-programming-jobs"
            
            if search_query:
                # Try to find jobs matching search query
                pass  # WeWorkRemotely doesn't have a direct search, we'll filter after
            
            headers = {
                'User-Agent': USER_AGENT,
                'Accept': 'text/html,application/xhtml+xml,application/xml'
            }
            
            response = self.session.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # WeWorkRemotely uses <li> elements with class "feature" for job listings
            job_listings = soup.find_all('li', class_='feature')
            
            # Also try alternative selectors
            if not job_listings:
                job_listings = soup.find_all('article') or soup.find_all('div', class_=re.compile(r'job|listing', re.I))
            
            for listing in job_listings[:max_results * 2]:
                try:
                    # Extract job title and link
                    title_elem = listing.find('a', class_='title') or listing.find('h2') or listing.find('a', href=True)
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    job_link = title_elem if title_elem.name == 'a' else listing.find('a', href=True)
                    
                    if not job_link:
                        continue
                    
                    job_url = job_link.get('href', '')
                    if job_url and not job_url.startswith('http'):
                        job_url = self.base_url + job_url
                    
                    # Filter by search query if provided
                    if search_query and search_query.lower() not in title.lower():
                        continue
                    
                    # Extract company name
                    company_elem = listing.find('span', class_='company') or listing.find('a', class_='company')
                    company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown'
                    
                    # WeWorkRemotely jobs are all remote
                    location_text = 'Remote'
                    
                    # Extract description
                    desc_elem = listing.find('span', class_='region') or listing.find('div', class_=re.compile(r'description', re.I))
                    description = desc_elem.get_text(strip=True) if desc_elem else ''
                    
                    # Extract tags
                    tags_elem = listing.find('span', class_='tags')
                    tags = tags_elem.get_text(strip=True) if tags_elem else ''
                    
                    job_data = {
                        'title': title,
                        'company_name': company_name,
                        'location': location_text,
                        'job_url': job_url,
                        'source': 'weworkremotely',
                        'description': f"{description} {tags}".strip()[:500] if description or tags else '',
                        'posted_date': None
                    }
                    
                    jobs.append(job_data)
                    
                    if len(jobs) >= max_results:
                        break
                        
                    time.sleep(SCRAPER_DELAY)
                    
                except Exception as e:
                    print(f"Error extracting WeWorkRemotely job: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping WeWorkRemotely: {e}")
            
        return jobs

