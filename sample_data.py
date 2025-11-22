"""
Sample data import script for demonstration purposes.
Since many job sites block scrapers, this allows you to import sample jobs
for testing and demonstration.
"""
import json
from datetime import datetime, timedelta
from database import get_connection, init_database
from scrapers.job_scraper import JobScraper


def add_sample_jobs():
    """Add sample job data to the database for testing."""
    scraper = JobScraper()
    
    # Sample job data
    sample_jobs = [
        {
            'title': 'Software Engineer',
            'company_name': 'Tech Corp',
            'location': 'New York, NY',
            'description': 'We are looking for a software engineer with Python experience. Must have 3+ years of experience with web development.',
            'job_url': 'https://example.com/jobs/1',
            'source': 'sample',
            'posted_date': (datetime.now() - timedelta(days=2)).date().isoformat(),
            'salary_range': '$90,000 - $120,000',
            'employment_type': 'Full-time'
        },
        {
            'title': 'Data Scientist',
            'company_name': 'Data Analytics Inc',
            'location': 'San Francisco, CA',
            'description': 'Looking for a data scientist with machine learning experience. Python, SQL, and TensorFlow required.',
            'job_url': 'https://example.com/jobs/2',
            'source': 'sample',
            'posted_date': (datetime.now() - timedelta(days=1)).date().isoformat(),
            'salary_range': '$110,000 - $140,000',
            'employment_type': 'Full-time'
        },
        {
            'title': 'Full Stack Developer',
            'company_name': 'Web Solutions LLC',
            'location': 'Remote',
            'description': 'Remote full stack developer position. React, Node.js, and PostgreSQL experience required.',
            'job_url': 'https://example.com/jobs/3',
            'source': 'sample',
            'posted_date': datetime.now().date().isoformat(),
            'salary_range': '$85,000 - $110,000',
            'employment_type': 'Full-time'
        },
        {
            'title': 'DevOps Engineer',
            'company_name': 'Cloud Services Co',
            'location': 'Austin, TX',
            'description': 'DevOps engineer needed. Docker, Kubernetes, and AWS experience required.',
            'job_url': 'https://example.com/jobs/4',
            'source': 'sample',
            'posted_date': (datetime.now() - timedelta(days=3)).date().isoformat(),
            'salary_range': '$100,000 - $130,000',
            'employment_type': 'Full-time'
        },
        {
            'title': 'Backend Developer',
            'company_name': 'API Technologies',
            'location': 'Boston, MA',
            'description': 'Backend developer with Python/Django experience. REST API development required.',
            'job_url': 'https://example.com/jobs/5',
            'source': 'sample',
            'posted_date': (datetime.now() - timedelta(days=1)).date().isoformat(),
            'salary_range': '$95,000 - $125,000',
            'employment_type': 'Full-time'
        }
    ]
    
    print(f"Adding {len(sample_jobs)} sample jobs to database...")
    
    saved_count = 0
    for job_data in sample_jobs:
        result = scraper.save_job(job_data)
        if result:
            saved_count += 1
    
    print(f"Successfully added {saved_count} sample jobs!")
    return saved_count


def add_sample_employers():
    """Add sample employer data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    sample_employers = [
        {
            'name': 'Tech Corp',
            'industry': 'Technology',
            'size': '201-500',
            'headquarters': 'New York, NY',
            'description': 'Leading technology company specializing in software development.',
            'overall_rating': 4.2,
            'review_count': 150
        },
        {
            'name': 'Data Analytics Inc',
            'industry': 'Data Analytics',
            'size': '51-200',
            'headquarters': 'San Francisco, CA',
            'description': 'Data analytics and machine learning company.',
            'overall_rating': 4.5,
            'review_count': 89
        },
        {
            'name': 'Web Solutions LLC',
            'industry': 'Web Development',
            'size': '11-50',
            'headquarters': 'Remote',
            'description': 'Remote-first web development agency.',
            'overall_rating': 4.0,
            'review_count': 45
        }
    ]
    
    print(f"Adding {len(sample_employers)} sample employers...")
    
    saved_count = 0
    for emp_data in sample_employers:
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO employers 
                (name, industry, size, headquarters, description, overall_rating, review_count,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (
                emp_data['name'],
                emp_data['industry'],
                emp_data['size'],
                emp_data['headquarters'],
                emp_data['description'],
                emp_data['overall_rating'],
                emp_data['review_count']
            ))
            if cursor.rowcount > 0:
                saved_count += 1
        except Exception as e:
            print(f"Error adding employer {emp_data['name']}: {e}")
    
    conn.commit()
    print(f"Successfully added {saved_count} sample employers!")
    return saved_count


if __name__ == '__main__':
    print("Initializing database...")
    init_database()
    
    print("\n" + "="*60)
    print("Adding sample data for demonstration...")
    print("="*60 + "\n")
    
    jobs_count = add_sample_jobs()
    employers_count = add_sample_employers()
    
    print(f"\n{'='*60}")
    print(f"Sample data added successfully!")
    print(f"  - {jobs_count} jobs")
    print(f"  - {employers_count} employers")
    print(f"{'='*60}")
    print("\nYou can now test the CV matching and application tracking features!")

