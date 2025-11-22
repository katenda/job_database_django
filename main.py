"""
Main script to run scrapers and manage the job database.
"""
import argparse
import sys
from scrapers.job_scraper import IndeedScraper, MonsterScraper, LinkedInScraper, YUCareerScraper, ZipRecruiterScraper, BrighterMondayScraper
from scrapers.rss_scraper import GitHubJobsScraper, StackOverflowJobsScraper, RemoteOKScraper, SimplyHiredScraper
from scrapers.api_scraper import USAJobsScraper, WeWorkRemotelyScraper
from scrapers.employer_scraper import GlassdoorScraper
from database import init_database


def scrape_jobs(sources: list, query: str = "", location: str = "", max_results: int = 50):
    """Scrape jobs from specified sources."""
    scrapers = []
    
    # Recommended API-based scrapers (most reliable)
    if 'remoteok' in sources or 'remote-ok' in sources or 'all' in sources:
        print("Initializing RemoteOK scraper (JSON API - recommended)...")
        scrapers.append(('remoteok', RemoteOKScraper()))
    
    if 'weworkremotely' in sources or 'wework-remotely' in sources or 'all' in sources:
        print("Initializing WeWorkRemotely scraper (accessible listings)...")
        scrapers.append(('weworkremotely', WeWorkRemotelyScraper()))
    
    if 'usajobs' in sources or 'usa-jobs' in sources or 'all' in sources:
        print("Initializing USAJobs.gov scraper (government jobs API)...")
        scrapers.append(('usajobs', USAJobsScraper()))
    
    # RSS-based scrapers (reliable)
    if 'github' in sources or 'github-jobs' in sources or 'all' in sources:
        print("Initializing GitHub Jobs scraper (RSS feed)...")
        scrapers.append(('github_jobs', GitHubJobsScraper()))
    
    if 'stackoverflow' in sources or 'stack-overflow' in sources or 'all' in sources:
        print("Initializing Stack Overflow Jobs scraper (RSS feed)...")
        scrapers.append(('stackoverflow', StackOverflowJobsScraper()))
    
    # Other scrapers (may be blocked)
    if 'simplyhired' in sources or 'simply-hired' in sources or 'all' in sources:
        print("Initializing SimplyHired scraper...")
        scrapers.append(('simplyhired', SimplyHiredScraper()))
    
    # Selenium-based scrapers (may be blocked)
    if 'indeed' in sources or 'all' in sources:
        print("Initializing Indeed scraper (may be blocked)...")
        scrapers.append(('indeed', IndeedScraper()))
    
    if 'monster' in sources or 'all' in sources:
        print("Initializing Monster scraper (may be blocked)...")
        scrapers.append(('monster', MonsterScraper()))
    
    if 'ziprecruiter' in sources or 'zip_recruiter' in sources or 'all' in sources:
        print("Initializing ZipRecruiter scraper...")
        scrapers.append(('ziprecruiter', ZipRecruiterScraper()))
    
    if 'linkedin' in sources or 'all' in sources:
        print("Initializing LinkedIn scraper...")
        print("WARNING: LinkedIn has strong anti-scraping measures and may block requests.")
        scrapers.append(('linkedin', LinkedInScraper()))
    
    if 'yu-career' in sources or 'yu_career' in sources or 'all' in sources:
        print("Initializing YU Career scraper...")
        scrapers.append(('yu_career', YUCareerScraper()))
    
    if 'brightermonday' in sources or 'brighter-monday' in sources or 'all' in sources:
        print("Initializing BrighterMonday scraper (Kenyan job board)...")
        scrapers.append(('brightermonday', BrighterMondayScraper()))
    
    if not scrapers:
        print("No valid scrapers specified.")
        print("\nRecommended sources (most reliable):")
        print("  - github, stackoverflow, remoteok, simplyhired (RSS-based, more accessible)")
        print("\nOther sources (may be blocked):")
        print("  - indeed, monster, ziprecruiter, linkedin, yu-career")
        print("\nExample: --sources github,stackoverflow,remoteok")
        return
    
    total_jobs = 0
    
    for source_name, scraper in scrapers:
        print(f"\n{'='*60}")
        print(f"Scraping jobs from {source_name}...")
        print(f"{'='*60}")
        
        try:
            # Recommended API-based scrapers
            if source_name in ['remoteok', 'weworkremotely', 'usajobs']:
                jobs = scraper.scrape_jobs(search_query=query, location=location, max_results=max_results)
            # RSS-based scrapers
            elif source_name in ['github_jobs', 'stackoverflow']:
                jobs = scraper.scrape_jobs(search_query=query, location=location, max_results=max_results)
            # Other scrapers
            elif source_name in ['linkedin', 'indeed', 'monster', 'ziprecruiter', 'simplyhired', 'brightermonday']:
                jobs = scraper.scrape_jobs(search_query=query, location=location, max_results=max_results)
            else:
                jobs = scraper.scrape_jobs(search_query=query, max_results=max_results)
            
            print(f"Found {len(jobs)} jobs from {source_name}")
            
            # Save jobs to database
            saved_count = 0
            for job_data in jobs:
                job_data['source'] = source_name
                saved_job = scraper.save_job(job_data)
                if saved_job:
                    saved_count += 1
            
            print(f"Saved {saved_count} new jobs to database")
            total_jobs += saved_count
            
        except Exception as e:
            print(f"Error scraping {source_name}: {e}")
            continue
    
    print(f"\n{'='*60}")
    print(f"Total jobs scraped and saved: {total_jobs}")
    print(f"{'='*60}")


def scrape_employers(max_companies: int = 50):
    """Scrape employer data from Glassdoor."""
    print(f"\n{'='*60}")
    print("Scraping employer data from Glassdoor...")
    print(f"{'='*60}")
    
    try:
        scraper = GlassdoorScraper()
        scraper.scrape_employers_from_jobs(max_companies=max_companies)
        print("\nEmployer scraping completed!")
        
    except Exception as e:
        print(f"Error scraping employers: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Job Database Scraper and Manager')
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Scrape jobs command
    jobs_parser = subparsers.add_parser('scrape-jobs', help='Scrape jobs from online sources')
    jobs_parser.add_argument('--sources', default='remoteok,weworkremotely',
                            help='Comma-separated list of sources. Recommended: remoteok,weworkremotely,usajobs,stackoverflow,github,yu-career. Others: indeed,monster,simplyhired,all')
    jobs_parser.add_argument('--query', default='',
                            help='Search query/keywords')
    jobs_parser.add_argument('--location', default='',
                            help='Location filter (for LinkedIn)')
    jobs_parser.add_argument('--max-results', type=int, default=50,
                            help='Maximum number of results per source')
    
    # Scrape employers command
    employers_parser = subparsers.add_parser('scrape-employers', help='Scrape employer data from Glassdoor')
    employers_parser.add_argument('--max-companies', type=int, default=50,
                                 help='Maximum number of companies to scrape')
    
    # Init database command
    init_parser = subparsers.add_parser('init-db', help='Initialize the database')
    
    # Sample data command
    sample_parser = subparsers.add_parser('add-sample-data', help='Add sample jobs and employers for testing')
    
    args = parser.parse_args()
    
    if args.command == 'scrape-jobs':
        sources = [s.strip() for s in args.sources.split(',')]
        scrape_jobs(
            sources=sources,
            query=args.query,
            location=args.location,
            max_results=args.max_results
        )
        
    elif args.command == 'scrape-employers':
        scrape_employers(max_companies=args.max_companies)
        
    elif args.command == 'init-db':
        print("Initializing database...")
        init_database()
        
    elif args.command == 'add-sample-data':
        from sample_data import add_sample_jobs, add_sample_employers
        init_database()
        print("\nAdding sample data...")
        add_sample_jobs()
        add_sample_employers()
        print("\nSample data added! You can now test CV matching and application tracking.")
        
    else:
        parser.print_help()


if __name__ == '__main__':
    main()

