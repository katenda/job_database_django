"""
Configuration settings for the job database project.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
# Database file is in the backend directory (standard Django location)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.getenv('DATABASE_PATH', os.path.join(BASE_DIR, 'job_database.db'))

# Scraping Configuration
LINKEDIN_EMAIL = os.getenv('LINKEDIN_EMAIL', '')
LINKEDIN_PASSWORD = os.getenv('LINKEDIN_PASSWORD', '')
YU_CAREER_URL = os.getenv('YU_CAREER_URL', 'https://www.yu.edu/career')
GLASSDOOR_URL = os.getenv('GLASSDOOR_URL', 'https://www.glassdoor.com')

# Scraping Delays (in seconds)
SCRAPER_DELAY = int(os.getenv('SCRAPER_DELAY', '2'))
RATE_LIMIT_DELAY = int(os.getenv('RATE_LIMIT_DELAY', '5'))

# User Agent for web scraping
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

