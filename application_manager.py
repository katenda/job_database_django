"""
Application tracking and history management module.
"""
from datetime import datetime, date
from typing import List, Optional, Dict
import argparse

from database import get_connection
from models import ApplicationStatus


class ApplicationManager:
    """Manager for application database operations."""
    
    def __init__(self):
        self.conn = get_connection()
    
    def add_application(self, job_id: int, cv_id: int, status: str = 'draft',
                       application_date: date = None, notes: str = None,
                       follow_up_date: date = None) -> Optional[Dict]:
        """Add a new application."""
        cursor = self.conn.cursor()
        
        try:
            # Validate job exists
            cursor.execute('SELECT id FROM jobs WHERE id = ?', (job_id,))
            if not cursor.fetchone():
                print(f"Job with ID {job_id} not found.")
                return None
            
            # Validate CV exists
            cursor.execute('SELECT id FROM cvs WHERE id = ?', (cv_id,))
            if not cursor.fetchone():
                print(f"CV with ID {cv_id} not found.")
                return None
            
            # Parse status
            try:
                app_status = ApplicationStatus[status.upper()].value
            except KeyError:
                app_status = ApplicationStatus.DRAFT.value
            
            # Prepare dates
            app_date_str = None
            if application_date:
                app_date_str = application_date.isoformat() if hasattr(application_date, 'isoformat') else str(application_date)
            else:
                app_date_str = datetime.now().date().isoformat()
            
            follow_up_str = None
            if follow_up_date:
                follow_up_str = follow_up_date.isoformat() if hasattr(follow_up_date, 'isoformat') else str(follow_up_date)
            
            # Insert application
            cursor.execute('''
                INSERT INTO applications (
                    job_id, cv_id, status, application_date, notes, follow_up_date,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (job_id, cv_id, app_status, app_date_str, notes, follow_up_str))
            
            app_id = cursor.lastrowid
            self.conn.commit()
            
            print(f"Added application: Job #{job_id} with CV #{cv_id} ({app_status})")
            
            cursor.execute('SELECT * FROM applications WHERE id = ?', (app_id,))
            return dict(cursor.fetchone())
            
        except Exception as e:
            self.conn.rollback()
            print(f"Error adding application: {e}")
            return None
    
    def update_application_status(self, application_id: int, status: str, notes: str = None) -> Optional[Dict]:
        """Update application status."""
        cursor = self.conn.cursor()
        
        try:
            # Check if application exists
            cursor.execute('SELECT * FROM applications WHERE id = ?', (application_id,))
            application = cursor.fetchone()
            
            if not application:
                print(f"Application with ID {application_id} not found.")
                return None
            
            try:
                app_status = ApplicationStatus[status.upper()].value
            except KeyError:
                valid_statuses = [s.name.lower() for s in ApplicationStatus]
                print(f"Invalid status: {status}. Valid statuses: {valid_statuses}")
                return None
            
            # Update status
            cursor.execute('''
                UPDATE applications 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (app_status, application_id))
            
            # Update notes if provided
            if notes:
                existing_notes = application['notes'] or ""
                new_note = f"{existing_notes}\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}: {notes}".strip()
                cursor.execute('''
                    UPDATE applications 
                    SET notes = ? 
                    WHERE id = ?
                ''', (new_note, application_id))
            
            self.conn.commit()
            print(f"Updated application #{application_id} status to: {app_status}")
            
            cursor.execute('SELECT * FROM applications WHERE id = ?', (application_id,))
            return dict(cursor.fetchone())
            
        except Exception as e:
            self.conn.rollback()
            print(f"Error updating application: {e}")
            return None
    
    def list_applications(self, status: str = None, job_id: int = None, cv_id: int = None) -> List[Dict]:
        """List applications with optional filters."""
        cursor = self.conn.cursor()
        
        try:
            query = 'SELECT * FROM applications WHERE 1=1'
            params = []
            
            if status:
                try:
                    app_status = ApplicationStatus[status.upper()].value
                    query += ' AND status = ?'
                    params.append(app_status)
                except KeyError:
                    print(f"Invalid status: {status}")
                    return []
            
            if job_id:
                query += ' AND job_id = ?'
                params.append(job_id)
            
            if cv_id:
                query += ' AND cv_id = ?'
                params.append(cv_id)
            
            query += ' ORDER BY created_at DESC'
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
            
        except Exception as e:
            print(f"Error listing applications: {e}")
            return []
    
    def get_application(self, application_id: int) -> Optional[Dict]:
        """Get a specific application by ID."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('SELECT * FROM applications WHERE id = ?', (application_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error getting application: {e}")
            return None
    
    def get_application_statistics(self) -> dict:
        """Get application statistics."""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('SELECT COUNT(*) as total FROM applications')
            total = cursor.fetchone()['total']
            
            stats = {
                'total': total,
                'by_status': {}
            }
            
            for status in ApplicationStatus:
                cursor.execute('SELECT COUNT(*) as count FROM applications WHERE status = ?', (status.value,))
                count = cursor.fetchone()['count']
                stats['by_status'][status.value] = count
            
            return stats
            
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {}
    
    def get_statistics(self) -> dict:
        """Alias for get_application_statistics() for API compatibility."""
        return self.get_application_statistics()
    
    def close(self):
        """Close database connection."""
        pass  # Connection is managed globally


def main():
    """CLI for application management."""
    parser = argparse.ArgumentParser(description='Application Tracking Manager')
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Add application command
    add_parser = subparsers.add_parser('add', help='Add a new application')
    add_parser.add_argument('--job-id', type=int, required=True, help='Job ID')
    add_parser.add_argument('--cv-id', type=int, required=True, help='CV ID')
    add_parser.add_argument('--status', default='draft', 
                           choices=[s.name.lower() for s in ApplicationStatus],
                           help='Application status')
    add_parser.add_argument('--date', type=str, help='Application date (YYYY-MM-DD)')
    add_parser.add_argument('--notes', help='Application notes')
    add_parser.add_argument('--follow-up', type=str, help='Follow-up date (YYYY-MM-DD)')
    
    # Update command
    update_parser = subparsers.add_parser('update', help='Update application status')
    update_parser.add_argument('--id', type=int, required=True, help='Application ID')
    update_parser.add_argument('--status', required=True,
                              choices=[s.name.lower() for s in ApplicationStatus],
                              help='New status')
    update_parser.add_argument('--notes', help='Notes about the update')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List applications')
    list_parser.add_argument('--status', help='Filter by status')
    list_parser.add_argument('--job-id', type=int, help='Filter by job ID')
    list_parser.add_argument('--cv-id', type=int, help='Filter by CV ID')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show application statistics')
    
    args = parser.parse_args()
    
    manager = ApplicationManager()
    
    try:
        if args.command == 'add':
            app_date = None
            if args.date:
                app_date = datetime.strptime(args.date, '%Y-%m-%d').date()
            
            follow_up = None
            if args.follow_up:
                follow_up = datetime.strptime(args.follow_up, '%Y-%m-%d').date()
            
            manager.add_application(
                job_id=args.job_id,
                cv_id=args.cv_id,
                status=args.status,
                application_date=app_date,
                notes=args.notes,
                follow_up_date=follow_up
            )
            
        elif args.command == 'update':
            manager.update_application_status(
                application_id=args.id,
                status=args.status,
                notes=args.notes
            )
            
        elif args.command == 'list':
            applications = manager.list_applications(
                status=args.status,
                job_id=args.job_id,
                cv_id=args.cv_id
            )
            
            print(f"\nFound {len(applications)} applications:")
            print("-" * 100)
            
            for app in applications:
                # Get job and CV details
                cursor = manager.conn.cursor()
                cursor.execute('SELECT * FROM jobs WHERE id = ?', (app['job_id'],))
                job = dict(cursor.fetchone())
                
                cursor.execute('SELECT * FROM cvs WHERE id = ?', (app['cv_id'],))
                cv = dict(cursor.fetchone())
                
                print(f"\nApplication ID: {app['id']}")
                print(f"  Job: {job['title']} at {job['company_name']} (ID: {job['id']})")
                print(f"  CV: {cv['title']} v{cv['version']} (ID: {cv['id']})")
                print(f"  Status: {app['status']}")
                print(f"  Applied: {app['application_date']}")
                if app['follow_up_date']:
                    print(f"  Follow-up: {app['follow_up_date']}")
                if app['notes']:
                    notes_preview = app['notes'][:100] + '...' if len(app['notes']) > 100 else app['notes']
                    print(f"  Notes: {notes_preview}")
                print(f"  Created: {app['created_at']}")
                
        elif args.command == 'stats':
            stats = manager.get_application_statistics()
            print("\nApplication Statistics:")
            print("-" * 50)
            print(f"Total Applications: {stats['total']}")
            print("\nBy Status:")
            for status, count in stats['by_status'].items():
                print(f"  {status}: {count}")
                
        else:
            parser.print_help()
            
    finally:
        manager.close()


if __name__ == '__main__':
    main()
