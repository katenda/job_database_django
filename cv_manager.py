"""
CV/Resume management module with versioning and matching.
"""
import os
import re
from datetime import datetime
from typing import List, Dict, Optional
import argparse

from database import get_connection


class CVManager:
    """Manager for CV database operations."""
    
    def __init__(self):
        self.conn = get_connection()
        
    def add_cv(self, title: str, file_path: str = None, content: str = None,
               skills: str = None, education: str = None, experience: str = None) -> Optional[Dict]:
        """Add a new CV or create a new version."""
        cursor = self.conn.cursor()
        
        try:
            # Check if CV with same title exists
            cursor.execute('''
                SELECT version FROM cvs 
                WHERE title = ? 
                ORDER BY version DESC 
                LIMIT 1
            ''', (title,))
            existing_cv = cursor.fetchone()
            
            if existing_cv:
                # Create new version
                new_version = existing_cv['version'] + 1
            else:
                new_version = 1
            
            # Extract content from file if provided
            if file_path and os.path.exists(file_path):
                if content is None:
                    # Try to read text content (basic implementation)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                    except:
                        # If not plain text, store path only
                        pass
            
            # Insert CV
            cursor.execute('''
                INSERT INTO cvs (
                    title, version, file_path, content, skills, education, experience,
                    matching_score, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0.0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (title, new_version, file_path, content, skills, education, experience))
            
            cv_id = cursor.lastrowid
            self.conn.commit()
            
            print(f"Added CV: {title} (Version {new_version})")
            
            cursor.execute('SELECT * FROM cvs WHERE id = ?', (cv_id,))
            return dict(cursor.fetchone())
            
        except Exception as e:
            self.conn.rollback()
            print(f"Error adding CV: {e}")
            return None
    
    def list_cvs(self) -> List[Dict]:
        """List all CVs."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM cvs 
                ORDER BY title, version DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error listing CVs: {e}")
            return []
    
    def get_cv(self, cv_id: int) -> Optional[Dict]:
        """Get a specific CV by ID."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('SELECT * FROM cvs WHERE id = ?', (cv_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error getting CV: {e}")
            return None
    
    def get_latest_version(self, title: str) -> Optional[Dict]:
        """Get the latest version of a CV by title."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM cvs 
                WHERE title = ? 
                ORDER BY version DESC 
                LIMIT 1
            ''', (title,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error getting latest CV version: {e}")
            return None
    
    def match_jobs(self, cv_id: int, limit: int = 10) -> List[Dict]:
        """Match a CV with jobs based on skills and keywords."""
        cv = self.get_cv(cv_id)
        if not cv:
            print(f"CV with ID {cv_id} not found.")
            return []
        
        # Extract keywords from CV
        cv_text = ' '.join([
            cv.get('title') or '',
            cv.get('content') or '',
            cv.get('skills') or '',
            cv.get('education') or '',
            cv.get('experience') or ''
        ]).lower()
        
        # Extract skills (simple keyword extraction)
        cv_skills = set()
        if cv.get('skills'):
            cv_skills = set([s.strip().lower() for s in cv['skills'].split(',')])
        
        # Get all jobs
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM jobs')
        jobs = [dict(row) for row in cursor.fetchall()]
        
        matches = []
        for job in jobs:
            # Calculate matching score
            job_text = ' '.join([
                job.get('title') or '',
                job.get('description') or '',
                job.get('company_name') or ''
            ]).lower()
            
            score = 0.0
            matched_skills = []
            
            # Check for skill matches
            if cv_skills:
                job_skills_mentioned = 0
                for skill in cv_skills:
                    if skill in job_text:
                        job_skills_mentioned += 1
                        matched_skills.append(skill)
                
                if cv_skills:
                    score += (job_skills_mentioned / len(cv_skills)) * 50
            
            # Check for keyword matches in title and description
            title_words = set(re.findall(r'\b\w+\b', job.get('title', '').lower()))
            cv_words = set(re.findall(r'\b\w+\b', cv_text))
            common_words = title_words.intersection(cv_words)
            
            if title_words:
                title_score = (len(common_words) / len(title_words)) * 30
                score += title_score
            
            # Check for company or industry matches
            if job.get('company_name') and job['company_name'].lower() in cv_text:
                score += 10
            
            if job.get('description'):
                desc_words = set(re.findall(r'\b\w{4,}\b', job['description'].lower()))
                cv_desc_words = set(re.findall(r'\b\w{4,}\b', cv_text))
                common_desc_words = desc_words.intersection(cv_desc_words)
                
                if desc_words:
                    desc_score = (len(common_desc_words) / len(desc_words)) * 10
                    score += desc_score
            
            if score > 0:
                matches.append({
                    'job': job,
                    'score': round(score, 2),
                    'matched_skills': matched_skills
                })
        
        # Sort by score and return top matches
        matches.sort(key=lambda x: x['score'], reverse=True)
        
        # Update CV matching score with best match
        if matches:
            best_score = matches[0]['score']
            cursor.execute('''
                UPDATE cvs 
                SET matching_score = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            ''', (best_score, cv_id))
            self.conn.commit()
        
        return matches[:limit]
    
    def match_cv_to_jobs(self, cv_id: int, limit: int = 10) -> List[Dict]:
        """Alias for match_jobs() for API compatibility."""
        return self.match_jobs(cv_id, limit=limit)
    
    def close(self):
        """Close database connection."""
        pass  # Connection is managed globally


def main():
    """CLI for CV management."""
    parser = argparse.ArgumentParser(description='CV/Resume Database Manager')
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Add CV command
    add_parser = subparsers.add_parser('add', help='Add a new CV or version')
    add_parser.add_argument('--title', required=True, help='CV title')
    add_parser.add_argument('--file', help='Path to CV file')
    add_parser.add_argument('--content', help='CV content as text')
    add_parser.add_argument('--skills', help='Comma-separated skills')
    add_parser.add_argument('--education', help='Education information')
    add_parser.add_argument('--experience', help='Experience information')
    
    # List CVs command
    list_parser = subparsers.add_parser('list', help='List all CVs')
    
    # Match command
    match_parser = subparsers.add_parser('match', help='Match CV with jobs')
    match_parser.add_argument('--cv-id', type=int, required=True, help='CV ID')
    match_parser.add_argument('--limit', type=int, default=10, help='Number of matches to return')
    
    args = parser.parse_args()
    
    manager = CVManager()
    
    try:
        if args.command == 'add':
            manager.add_cv(
                title=args.title,
                file_path=args.file,
                content=args.content,
                skills=args.skills,
                education=args.education,
                experience=args.experience
            )
            
        elif args.command == 'list':
            cvs = manager.list_cvs()
            print("\nCVs in database:")
            print("-" * 80)
            for cv in cvs:
                print(f"ID: {cv['id']} | Title: {cv['title']} | Version: {cv['version']} | Created: {cv['created_at']}")
                
        elif args.command == 'match':
            matches = manager.match_jobs(args.cv_id, args.limit)
            print(f"\nTop {len(matches)} job matches:")
            print("-" * 80)
            for match in matches:
                job = match['job']
                print(f"\nJob ID: {job['id']}")
                print(f"Title: {job['title']}")
                print(f"Company: {job['company_name']}")
                print(f"Location: {job.get('location', 'N/A')}")
                print(f"Match Score: {match['score']}%")
                if match['matched_skills']:
                    print(f"Matched Skills: {', '.join(match['matched_skills'])}")
                    
        else:
            parser.print_help()
            
    finally:
        manager.close()


if __name__ == '__main__':
    main()
