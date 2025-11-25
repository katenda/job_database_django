"""
Script to fix malformed URLs in the jobs database.
Removes duplicate base URLs from job_url field.
"""
import sqlite3
import re
from database import get_connection

def fix_malformed_urls():
    """Fix URLs that have duplicate base URLs."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Find all jobs with malformed URLs (including the https://s:// pattern)
    cursor.execute('SELECT id, job_url FROM jobs WHERE job_url LIKE "%http%" AND (job_url LIKE "%http%http%" OR job_url LIKE "%s://%")')
    malformed_jobs = cursor.fetchall()
    
    print(f"Found {len(malformed_jobs)} jobs with malformed URLs")
    
    fixed_count = 0
    for job_id, job_url in malformed_jobs:
        if not job_url:
            continue
            
        original_url = job_url
        fixed_url = job_url
        
        # Fix the https://s:// pattern - extract the domain and path after "s://"
        if 's://' in job_url:
            # Pattern: https://s://remoteOK.com/...
            # Extract everything after "s://"
            match = re.search(r's://([^\s]+)', job_url, re.IGNORECASE)
            if match:
                domain_and_path = match.group(1)
                fixed_url = f"https://{domain_and_path}"
        
        # Find all positions where http:// or https:// appears
        http_positions = [m.start() for m in re.finditer(r'https?://', fixed_url, re.IGNORECASE)]
        
        if len(http_positions) > 1:
            # Take everything from the second http:// or https://
            fixed_url = fixed_url[http_positions[1]:]
        elif 'remoteok.comhttps://' in fixed_url.lower() or 'remoteok.comhttp://' in fixed_url.lower():
            # Handle case: remoteok.comhttps://remoteOK.com/...
            # Find where the second protocol starts
            match = re.search(r'remoteok\.com(https?://)', fixed_url, re.IGNORECASE)
            if match:
                # Extract from the protocol onwards
                protocol_start = match.start(1)
                fixed_url = fixed_url[protocol_start:]
        
        # Clean up any remaining issues
        fixed_url = fixed_url.replace('https://s://', 'https://')
        fixed_url = fixed_url.replace('http://s://', 'https://')
        
        # Normalize the URL (fix case issues and ensure proper format)
        if fixed_url:
            # Ensure it starts with http:// or https://
            if not fixed_url.lower().startswith(('http://', 'https://')):
                fixed_url = 'https://' + fixed_url
            
            # Only update if URL actually changed
            if fixed_url != original_url:
                # Update the database
                cursor.execute('UPDATE jobs SET job_url = ? WHERE id = ?', (fixed_url, job_id))
                print(f"Fixed job {job_id}: {original_url[:70]}... -> {fixed_url[:70]}...")
                fixed_count += 1
    
    conn.commit()
    print(f"\nFixed {fixed_count} URLs")
    return fixed_count

if __name__ == '__main__':
    fix_malformed_urls()

