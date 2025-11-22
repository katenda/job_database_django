"""
Database setup and initialization using SQLite3 directly.
"""
import sqlite3
import os
import threading
from datetime import datetime
from typing import Optional, List, Dict, Any

# Try to get database path from Django settings, fallback to config.py
try:
    from django.conf import settings as django_settings
    DATABASE_PATH = django_settings.DATABASES['default']['NAME']
except:
    # Fallback for non-Django contexts
    from config import DATABASE_PATH

# Thread-local storage for database connections
# SQLite connections cannot be shared across threads
_thread_local = threading.local()

# Global connection for non-threaded contexts (CLI scripts)
_conn = None


def get_connection():
    """Get database connection (thread-local to avoid threading issues)."""
    # Always use thread-local storage to ensure thread-safety
    # This prevents SQLite connection sharing across threads (which causes errors)
    if not hasattr(_thread_local, 'conn') or _thread_local.conn is None:
        # check_same_thread=False allows the connection to be used across threads
        # but we still use thread-local storage so each thread has its own connection
        _thread_local.conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        _thread_local.conn.row_factory = sqlite3.Row
    return _thread_local.conn


def init_database():
    """Initialize the database and create all tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create employers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            website TEXT,
            industry TEXT,
            size TEXT,
            headquarters TEXT,
            description TEXT,
            glassdoor_url TEXT,
            overall_rating REAL,
            culture_rating REAL,
            compensation_rating REAL,
            work_life_balance_rating REAL,
            review_count INTEGER DEFAULT 0,
            interview_tips TEXT,
            interview_difficulty TEXT,
            interview_experience TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company_name TEXT NOT NULL,
            location TEXT,
            description TEXT,
            job_url TEXT UNIQUE,
            source TEXT,
            posted_date TEXT,
            application_deadline TEXT,
            salary_range TEXT,
            employment_type TEXT,
            employer_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employer_id) REFERENCES employers(id)
        )
    ''')
    
    # Create cvs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cvs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            version INTEGER DEFAULT 1,
            file_path TEXT,
            content TEXT,
            skills TEXT,
            education TEXT,
            experience TEXT,
            matching_score REAL DEFAULT 0.0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create applications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            cv_id INTEGER NOT NULL,
            status TEXT DEFAULT 'draft',
            application_date TEXT,
            notes TEXT,
            follow_up_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES jobs(id),
            FOREIGN KEY (cv_id) REFERENCES cvs(id)
        )
    ''')
    
    # Create indexes for better query performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company_name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_applications_job ON applications(job_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_applications_cv ON applications(cv_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status)')
    
    conn.commit()
    print("Database initialized successfully!")
    return conn


def close_connection():
    """Close database connection."""
    # Close thread-local connection if it exists
    if hasattr(_thread_local, 'conn') and _thread_local.conn:
        _thread_local.conn.close()
        _thread_local.conn = None
    
    # Close global connection if it exists
    global _conn
    if _conn:
        _conn.close()
        _conn = None


if __name__ == '__main__':
    init_database()
