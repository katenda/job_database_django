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
        """Match a CV with jobs based on skills and keywords with improved algorithm."""
        cv = self.get_cv(cv_id)
        if not cv:
            print(f"CV with ID {cv_id} not found.")
            return []
        
        # Common stop words to filter out
        STOP_WORDS = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'will', 'with', 'have', 'this', 'these', 'they',
            'them', 'their', 'there', 'what', 'which', 'who', 'when', 'where',
            'why', 'how', 'can', 'could', 'should', 'would', 'may', 'might',
            'must', 'shall', 'about', 'above', 'after', 'again', 'against',
            'all', 'am', 'any', 'because', 'been', 'before', 'being', 'below',
            'both', 'but', 'did', 'do', 'does', 'doing', 'during', 'each',
            'few', 'had', 'has', 'have', 'having', 'her', 'here', 'hers',
            'herself', 'him', 'himself', 'his', 'how', 'i', 'if', 'into',
            'more', 'most', 'my', 'myself', 'no', 'nor', 'not', 'now', 'only',
            'other', 'our', 'ours', 'ourselves', 'out', 'over', 'own', 'same',
            'she', 'so', 'some', 'such', 'than', 'that', 'theirs', 'then',
            'there', 'these', 'they', 'this', 'those', 'through', 'too', 'under',
            'until', 'very', 'we', 'were', 'what', 'when', 'where', 'while',
            'you', 'your', 'yours', 'yourself', 'yourselves'
        }
        
        def extract_meaningful_words(text):
            """Extract meaningful words (whole words only, no stop words, min 3 chars)."""
            if not text:
                return set()
            # Extract whole words only (word boundaries)
            words = re.findall(r'\b[a-z]{3,}\b', text.lower())
            # Filter out stop words and return unique set
            return {w for w in words if w not in STOP_WORDS and len(w) >= 3}
        
        def whole_word_match(term, text):
            """Check if term appears as a whole word in text (not as substring)."""
            if not term or not text:
                return False
            # Use word boundaries to ensure whole word match
            pattern = r'\b' + re.escape(term.lower()) + r'\b'
            return bool(re.search(pattern, text.lower()))
        
        # Extract CV content
        cv_title = (cv.get('title') or '').lower()
        cv_description = (cv.get('description') or '').lower()
        cv_content = ' '.join([
            cv.get('title') or '',
            cv.get('content') or '',
            cv.get('skills') or '',
            cv.get('education') or '',
            cv.get('experience') or ''
        ]).lower()
        
        # Extract skills (whole words only, cleaned)
        cv_skills = set()
        if cv.get('skills'):
            skills_list = [s.strip().lower() for s in cv['skills'].split(',')]
            # Filter out empty and very short skills
            cv_skills = {s for s in skills_list if len(s) >= 2 and s not in STOP_WORDS}
        
        # Extract meaningful words from CV (for title and description matching)
        cv_title_words = extract_meaningful_words(cv_title)
        cv_desc_words = extract_meaningful_words(cv_content)
        
        # Get all jobs
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM jobs')
        jobs = [dict(row) for row in cursor.fetchall()]
        
        matches = []
        for job in jobs:
            job_title = (job.get('title') or '').lower()
            job_description = (job.get('description') or '').lower()
            job_text = f"{job_title} {job_description}".lower()
            
            score = 0.0
            matched_skills = []
            score_breakdown = {
                'title_keywords': 0.0,
                'description_keywords': 0.0,
                'skill_matches': 0.0
            }
            
            # 1. Title matching (34 points)
            if job_title:
                job_title_words = extract_meaningful_words(job_title)
                if job_title_words:
                    # Count how many CV title words appear in job title
                    matching_title_words = job_title_words.intersection(cv_title_words)
                    title_score = (len(matching_title_words) / len(job_title_words)) * 34
                    score_breakdown['title_keywords'] = round(title_score, 2)
                    score += title_score
            
            # 2. Description matching (33 points)
            if job_description:
                job_desc_words = extract_meaningful_words(job_description)
                if job_desc_words:
                    # Count how many CV words appear in job description
                    matching_desc_words = job_desc_words.intersection(cv_desc_words)
                    desc_score = (len(matching_desc_words) / len(job_desc_words)) * 33
                    score_breakdown['description_keywords'] = round(desc_score, 2)
                    score += desc_score
            
            # 3. Skill matching (33 points) - whole word matching only
            if cv_skills:
                job_skills_mentioned = 0
                for skill in cv_skills:
                    # Use whole word matching to avoid partial matches
                    if whole_word_match(skill, job_text):
                        job_skills_mentioned += 1
                        matched_skills.append(skill)
                
                if cv_skills:
                    skill_score = (job_skills_mentioned / len(cv_skills)) * 33
                    score_breakdown['skill_matches'] = round(skill_score, 2)
                    score += skill_score
            
            if score > 0:
                matches.append({
                    'job': job,
                    'score': round(score, 2),
                    'matched_skills': matched_skills,
                    'score_breakdown': score_breakdown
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
