"""
RSS feed-based job scrapers - more reliable than HTML scraping.
Also includes API-based scrapers for sites with public APIs.
"""
import time
import re
import json
from datetime import datetime
from typing import List, Dict
from bs4 import BeautifulSoup
import requests
import feedparser
from .job_scraper import JobScraper
from config import USER_AGENT, SCRAPER_DELAY


class RSSJobScraper(JobScraper):
    """Base class for RSS feed-based job scrapers."""
    
    def parse_rss_feed(self, feed_url: str) -> List[Dict]:
        """Parse an RSS feed and extract job listings."""
        jobs = []
        
        try:
            response = self.session.get(feed_url, timeout=10)
            response.raise_for_status()
            
            # Parse RSS feed
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries[:50]:  # Limit to 50 entries
                try:
                    # Extract job information from RSS entry
                    title = entry.get('title', '').strip()
                    description = entry.get('summary', entry.get('description', ''))
                    link = entry.get('link', '')
                    
                    # Try to extract company and location from title or description
                    company_name = 'Unknown'
                    location = ''
                    
                    # Common patterns in job RSS feeds
                    if ' - ' in title:
                        parts = title.split(' - ')
                        title = parts[0].strip()
                        if len(parts) > 1:
                            location = parts[-1].strip()
                    
                    # Try to extract company from description
                    desc_lower = description.lower() if description else ''
                    if 'company:' in desc_lower or 'employer:' in desc_lower:
                        company_match = re.search(r'(?:company|employer)[:\s]+([^\n]+)', description, re.I)
                        if company_match:
                            company_name = company_match.group(1).strip()
                    
                    if title:
                        job_data = {
                            'title': title,
                            'company_name': company_name,
                            'location': location,
                            'job_url': link,
                            'source': self.source_name,
                            'description': description[:1000] if description else '',
                            'posted_date': None
                        }
                        
                        # Try to parse published date
                        if entry.get('published_parsed'):
                            try:
                                job_data['posted_date'] = datetime(*entry.published_parsed[:6]).date().isoformat()
                            except:
                                pass
                        
                        jobs.append(job_data)
                        
                except Exception as e:
                    print(f"Error parsing RSS entry: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error parsing RSS feed {feed_url}: {e}")
            
        return jobs


class GitHubJobsScraper(RSSJobScraper):
    """GitHub Jobs scraper - uses RSS feeds (more reliable)."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://jobs.github.com"
        self.source_name = "github_jobs"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from GitHub Jobs RSS feed."""
        jobs = []
        
        # GitHub Jobs RSS feed URLs
        feed_urls = [
            f"{self.base_url}/positions.atom?description={search_query}" if search_query else f"{self.base_url}/positions.atom"
        ]
        
        if location:
            feed_urls[0] += f"&location={location}"
        
        for feed_url in feed_urls:
            feed_jobs = self.parse_rss_feed(feed_url)
            jobs.extend(feed_jobs)
            
            if len(jobs) >= max_results:
                break
                
            time.sleep(SCRAPER_DELAY)
        
        return jobs[:max_results]


class StackOverflowJobsScraper(JobScraper):
    """Stack Overflow Jobs scraper - uses their API (if available) or RSS."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://stackoverflow.com/jobs"
        self.api_url = "https://stackoverflow.com/jobs/feed"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from Stack Overflow Jobs RSS feed."""
        jobs = []
        
        try:
            # Stack Overflow Jobs RSS feed
            params = {}
            if search_query:
                params['q'] = search_query
            if location:
                params['l'] = location
            
            feed_url = f"{self.api_url}?" + "&".join([f"{k}={v}" for k, v in params.items()])
            
            response = self.session.get(feed_url, timeout=10)
            response.raise_for_status()
            
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries[:max_results]:
                try:
                    title = entry.get('title', '').strip()
                    description = entry.get('summary', '')
                    link = entry.get('link', '')
                    
                    # Extract company and location from title or tags
                    company_name = 'Unknown'
                    location = ''
                    
                    # Stack Overflow format: "Job Title - Company Name - Location"
                    if ' - ' in title:
                        parts = [p.strip() for p in title.split(' - ')]
                        if len(parts) >= 2:
                            title = parts[0]
                            company_name = parts[1] if len(parts) > 1 else 'Unknown'
                            location = parts[2] if len(parts) > 2 else ''
                    
                    # Check tags for location
                    if entry.get('tags'):
                        for tag in entry.tags:
                            if tag.term and ('city' in tag.term.lower() or 'location' in tag.term.lower()):
                                location = tag.term
                    
                    if title:
                        job_data = {
                            'title': title,
                            'company_name': company_name,
                            'location': location,
                            'job_url': link,
                            'source': 'stackoverflow',
                            'description': description[:1000] if description else '',
                            'posted_date': None
                        }
                        
                        if entry.get('published_parsed'):
                            try:
                                job_data['posted_date'] = datetime(*entry.published_parsed[:6]).date().isoformat()
                            except:
                                pass
                        
                        jobs.append(job_data)
                        
                except Exception as e:
                    print(f"Error parsing Stack Overflow job: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping Stack Overflow Jobs: {e}")
            
        return jobs


class RemoteOKScraper(JobScraper):
    """RemoteOK.com scraper - uses public JSON API (recommended approach)."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://remoteok.com"
        self.api_url = "https://remoteok.com/api"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from RemoteOK using their public JSON API."""
        jobs = []
        
        try:
            # RemoteOK has a public JSON API - much better than scraping!
            headers = {
                'User-Agent': USER_AGENT,
                'Accept': 'application/json'
            }
            
            response = self.session.get(self.api_url, headers=headers, timeout=15)
            response.raise_for_status()
            
            # The API returns a list of job objects
            api_jobs = response.json()
            
            # Filter by search query if provided
            for job_data in api_jobs:
                try:
                    # Skip if it's not a dict (sometimes API returns metadata)
                    if not isinstance(job_data, dict):
                        continue
                    
                    # Skip if job doesn't have required fields
                    if not job_data.get('position') or not job_data.get('company'):
                        continue
                    
                    # Filter by search query if provided
                    if search_query:
                        search_lower = search_query.lower()
                        position_lower = job_data.get('position', '').lower()
                        description_lower = job_data.get('description', '').lower()
                        
                        if search_lower not in position_lower and search_lower not in description_lower:
                            continue
                    
                    # Extract job information
                    title = job_data.get('position', '').strip()
                    company_name = job_data.get('company', 'Unknown').strip()
                    
                    # Construct job URL - handle both absolute and relative URLs
                    url_from_api = job_data.get('url', '')
                    if url_from_api:
                        if url_from_api.startswith('http://') or url_from_api.startswith('https://'):
                            # Already a full URL, use as-is
                            job_url = url_from_api
                        elif url_from_api.startswith('/'):
                            # Relative URL starting with /
                            job_url = f"{self.base_url}{url_from_api}"
                        else:
                            # Relative URL without leading /
                            job_url = f"{self.base_url}/{url_from_api}"
                    else:
                        # Fallback to base URL
                        job_url = self.base_url
                    
                    # RemoteOK jobs are all remote
                    location_text = 'Remote'
                    
                    # Extract salary if available
                    salary = None
                    if job_data.get('salary'):
                        salary = str(job_data.get('salary'))
                    elif job_data.get('salary_min') and job_data.get('salary_max'):
                        salary = f"${job_data.get('salary_min')}-${job_data.get('salary_max')}"
                    
                    # Extract description
                    description = job_data.get('description', '')
                    if isinstance(description, str):
                        # Clean HTML tags if present
                        soup_desc = BeautifulSoup(description, 'html.parser')
                        description = soup_desc.get_text(strip=True)
                    
                    # Extract tags/skills
                    tags = job_data.get('tags', [])
                    if tags and description:
                        description += f"\n\nTags: {', '.join(tags)}"
                    
                    # Extract posted date
                    posted_date = None
                    if job_data.get('epoch'):
                        try:
                            posted_date = datetime.fromtimestamp(job_data['epoch']).date().isoformat()
                        except:
                            pass
                    
                    job_data_dict = {
                        'title': title,
                        'company_name': company_name,
                        'location': location_text,
                        'job_url': job_url,
                        'source': 'remoteok',
                        'description': description[:1000] if description else '',
                        'salary_range': salary,
                        'employment_type': 'Remote',
                        'posted_date': posted_date
                    }
                    
                    jobs.append(job_data_dict)
                    
                    if len(jobs) >= max_results:
                        break
                        
                except Exception as e:
                    print(f"Error parsing RemoteOK job: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping RemoteOK API: {e}")
            import traceback
            traceback.print_exc()
            
        return jobs


class SimplyHiredScraper(JobScraper):
    """SimplyHired.com scraper - simpler than Indeed/Monster."""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.simplyhired.com"
        
    def scrape_jobs(self, search_query: str = "", location: str = "", max_results: int = 50) -> List[Dict]:
        """Scrape jobs from SimplyHired."""
        jobs = []
        
        try:
            params = {
                'q': search_query,
                'l': location
            }
            
            url = f"{self.base_url}/search?q={params['q']}"
            if params['l']:
                url += f"&l={params['l']}"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # SimplyHired job card selectors
            job_cards = soup.find_all(['article', 'div'], class_=re.compile(r'card|job-result', re.I))
            
            for card in job_cards[:max_results]:
                try:
                    # Extract job title
                    title_elem = card.find('a', class_=re.compile(r'title|job-title', re.I)) or card.find('h2')
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    job_url = title_elem.get('href', '')
                    
                    if job_url and not job_url.startswith('http'):
                        job_url = self.base_url + job_url
                    
                    # Extract company
                    company_elem = card.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    company_name = company_elem.get_text(strip=True) if company_elem else 'Unknown'
                    
                    # Extract location
                    location_elem = card.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    location = location_elem.get_text(strip=True) if location_elem else ''
                    
                    if title:
                        job_data = {
                            'title': title,
                            'company_name': company_name,
                            'location': location,
                            'job_url': job_url,
                            'source': 'simplyhired',
                            'description': '',
                            'posted_date': None
                        }
                        
                        jobs.append(job_data)
                        time.sleep(SCRAPER_DELAY)
                        
                except Exception as e:
                    print(f"Error extracting job from SimplyHired: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping SimplyHired: {e}")
            
        return jobs

