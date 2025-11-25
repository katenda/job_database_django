# Job Database - Backend API

Django REST API backend for the Job Database System. Provides endpoints for job scraping, CV management, job matching, and application tracking.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Database Setup](#database-setup)
- [Running the Server](#running-the-server)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Development](#development)
- [Testing](#testing)
- [Common Commands](#common-commands)

---

## Prerequisites

- **Python**: 3.13.4 or higher
- **pip**: Python package manager
- **Virtual Environment**: venv (included with Python)
- **Chrome Browser**: For Selenium-based scrapers (optional)
- **ChromeDriver**: Automatically managed by `webdriver-manager` (optional)

---

## Installation

### 1. Navigate to the Backend Directory

```bash
cd backend
```

### 2. Create and Activate Virtual Environment

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install ChromeDriver (Optional)

If you plan to use Selenium-based scrapers (Indeed, Monster, BrighterMonday), ChromeDriver will be automatically downloaded by `webdriver-manager`. Ensure Chrome browser is installed on your system.

---

## Configuration

### Environment Variables (Optional)

Create a `.env` file in the `backend/` directory (optional, defaults are provided):

```env
# Database Configuration
DATABASE_PATH=./job_database.db

# Scraping Configuration
SCRAPER_DELAY=2
RATE_LIMIT_DELAY=5

# LinkedIn Credentials (if needed)
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password

# External URLs
YU_CAREER_URL=https://www.yu.edu/career
GLASSDOOR_URL=https://www.glassdoor.com
```

### Django Settings

The main configuration is in `jobapi/settings.py`:

- **Database**: SQLite (`job_database.db` in `backend/` directory)
- **CORS**: Allowed origins: `http://localhost:3000`, `http://127.0.0.1:3000`
- **Pagination**: 20 items per page
- **Debug Mode**: Enabled by default (set `DEBUG = False` for production)

---

## Database Setup

### Initialize Database

The database is automatically created when you run migrations:

```bash
python manage.py migrate
```

This will create the SQLite database file (`job_database.db`) if it doesn't exist.

### Initialize Tables Manually (Alternative)

If you prefer to initialize the database using the custom database module:

```bash
python -c "from database import init_database; init_database()"
```

### Add Sample Data (Optional)

To populate the database with sample jobs and employers:

```bash
python sample_data.py
```

This will add:
- Sample employers (tech companies)
- Sample jobs (various roles)
- Useful for testing the API

---

## Running the Server

### Development Server

```bash
python manage.py runserver
```

The API will be available at:
- **Base URL**: `http://localhost:8000`
- **API Root**: `http://localhost:8000/api/`
- **Admin Panel**: `http://localhost:8000/admin/` (requires superuser)

### Run on Specific Port

```bash
python manage.py runserver 8000
```

### Run with Custom Settings

```bash
python manage.py runserver --settings=jobapi.settings
```

### Access the API

Once running, you can test the API endpoints:

```bash
# Test API root
curl http://localhost:8000/api/

# Get jobs
curl http://localhost:8000/api/jobs/

# Get dashboard statistics
curl http://localhost:8000/api/dashboard/
```

---

## API Endpoints

### Jobs

- `GET /api/jobs/` - List all jobs (with search/filter)
- `GET /api/jobs/{id}/` - Get job details
- `POST /api/jobs/` - Create new job
- `PATCH /api/jobs/{id}/` - Update job
- `DELETE /api/jobs/{id}/` - Delete job
- `GET /api/jobs/statistics/` - Get job statistics

**Query Parameters (for list endpoint):**
- `search` - Search in title, company, description
- `source` - Filter by source (e.g., `github`, `stackoverflow`)
- `page` - Page number (pagination)
- `page_size` - Items per page (default: 20)

### Employers

- `GET /api/employers/` - List all employers
- `GET /api/employers/{id}/` - Get employer details
- `POST /api/employers/` - Create new employer
- `PATCH /api/employers/{id}/` - Update employer
- `DELETE /api/employers/{id}/` - Delete employer

### CVs

- `GET /api/cvs/` - List all CVs
- `POST /api/cvs/` - Create new CV
- `GET /api/cvs/{id}/` - Get CV details
- `PATCH /api/cvs/{id}/` - Update CV
- `DELETE /api/cvs/{id}/` - Delete CV
- `POST /api/cvs/{id}/match_jobs/` - Match CV to jobs

**Match Jobs Request Body:**
```json
{
  "limit": 10
}
```

**CV-to-Job Matching Algorithm:**

The matching algorithm uses a sophisticated scoring system to match CVs with job postings:

1. **Title Matching (34 points)**: Compares meaningful words from the CV title with the job title
   - Extracts whole words only (3+ characters)
   - Filters out common stop words (e.g., "the", "and", "with", "from")
   - Calculates percentage of matching words

2. **Description Matching (33 points)**: Compares meaningful words from CV content with job description
   - Extracts whole words only (3+ characters)
   - Filters out stop words
   - Calculates percentage of matching words

3. **Skill Matching (33 points)**: Matches CV skills with job requirements
   - Uses whole-word matching to prevent false positives
   - Example: "Java" will NOT match "JavaScript"
   - Example: "React" will NOT match "Reactive"
   - Calculates percentage of CV skills found in job description

**Key Features:**
- **Whole-word matching**: Prevents partial matches (e.g., "Java" won't match "JavaScript")
- **Stop word filtering**: Ignores common words like "the", "and", "with", "from", etc.
- **Balanced scoring**: Equal weight given to title, description, and skills
- **Detailed breakdown**: Returns score breakdown for transparency

**Response Format:**
```json
{
  "cv_id": 1,
  "cv_title": "Software Engineer CV",
  "matches": [
    {
      "job_id": 5,
      "job_title": "Senior Python Developer",
      "company_name": "Tech Corp",
      "location": "Remote",
      "match_score": 78.5,
      "matched_skills": ["python", "django", "react"],
      "score_breakdown": {
        "title_keywords": 25.5,
        "description_keywords": 28.0,
        "skill_matches": 25.0
      }
    }
  ],
  "total_matches": 10
}
```

### Applications

- `GET /api/applications/` - List all applications
- `POST /api/applications/` - Create new application
- `GET /api/applications/{id}/` - Get application details
- `PATCH /api/applications/{id}/update_status/` - Update application status
- `GET /api/applications/statistics/` - Get application statistics

**Create Application Request Body:**
```json
{
  "job_id": 1,
  "cv_id": 1,
  "status": "draft",
  "notes": "Optional notes"
}
```

### Scraping

- `POST /api/scrape/jobs/` - Trigger job scraping
- `POST /api/scrape/employers/` - Trigger employer scraping

**Scrape Jobs Request Body:**
```json
{
  "sources": ["github", "stackoverflow", "remoteok"],
  "query": "python developer",
  "max_results": 50
}
```

**Available Sources:**
- `github` - GitHub Jobs (RSS)
- `stackoverflow` - Stack Overflow Jobs (RSS)
- `remoteok` - RemoteOK (API)
- `usajobs` - USAJobs.gov (API)
- `weworkremotely` - WeWorkRemotely (API)
- `indeed` - Indeed (Selenium - may require anti-bot evasion)
- `monster` - Monster (Selenium - may require anti-bot evasion)
- `brightermonday` - BrighterMonday (Selenium)

### Dashboard

- `GET /api/dashboard/` - Get dashboard statistics

**Response:**
```json
{
  "total_jobs": 150,
  "total_employers": 45,
  "total_cvs": 3,
  "total_applications": 12,
  "recent_jobs": [...],
  "application_statistics": {
    "total": 12,
    "by_status": {
      "draft": 5,
      "submitted": 4,
      "interview": 2,
      "rejected": 1
    }
  }
}
```

---

## Project Structure

```
backend/
├── api/                          # Django REST API app
│   ├── models.py                 # Django models (read-only, managed=False)
│   ├── serializers.py            # DRF serializers
│   ├── views.py                  # API ViewSets and APIViews
│   ├── urls.py                   # URL routing
│   └── admin.py                  # Django admin configuration
│
├── jobapi/                       # Django project settings
│   ├── settings.py               # Django configuration
│   ├── urls.py                   # Main URL routing
│   ├── wsgi.py                   # WSGI configuration
│   └── asgi.py                   # ASGI configuration
│
├── scrapers/                     # Web scraping modules
│   ├── job_scraper.py            # Job scraping base class
│   ├── rss_scraper.py            # RSS feed scrapers
│   ├── api_scraper.py            # API-based scrapers
│   └── employer_scraper.py       # Employer data scraping
│
├── database.py                   # Database connection and initialization
├── cv_manager.py                 # CV management and matching logic
├── application_manager.py        # Application tracking
├── config.py                     # Configuration management
├── main.py                       # CLI entry point, scraper orchestration
├── manage.py                     # Django management script
├── requirements.txt              # Python dependencies
├── sample_data.py                # Sample data generator
└── job_database.db               # SQLite database file
```

---

## Development

### Creating a Superuser

To access the Django admin panel:

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin user.

### Database Migrations

Although the project uses raw SQL for database operations, Django migrations are still available:

```bash
# Create migrations (if needed)
python manage.py makemigrations

# Apply migrations
python manage.py migrate
```

### Running Scrapers via CLI

You can also run scrapers directly via the CLI:

```bash
# Run all scrapers
python main.py scrape all

# Run specific scrapers
python main.py scrape github stackoverflow remoteok

# Run with query
python main.py scrape github --query "python developer" --max-results 50
```

### Using the Database Module Directly

```python
from database import get_connection, init_database

# Initialize database
init_database()

# Get connection
conn = get_connection()
cursor = conn.cursor()
cursor.execute("SELECT * FROM jobs LIMIT 10")
jobs = cursor.fetchall()
```

### Thread-Local Database Connections

The database module uses thread-local connections to handle SQLite's threading limitations in Django's multi-threaded development server. Each thread gets its own connection automatically.

---

## Testing

### Run Django Tests

```bash
python manage.py test
```

### Run API Tests (if available)

```bash
python manage.py test api
```

### Manual API Testing

Use `curl` or tools like Postman:

```bash
# Get jobs
curl http://localhost:8000/api/jobs/

# Create a CV
curl -X POST http://localhost:8000/api/cvs/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Software Engineer CV",
    "skills": "Python, Django, React",
    "experience": "5 years",
    "content": "Full CV content here"
  }'

# Match jobs to CV
curl -X POST http://localhost:8000/api/cvs/1/match_jobs/ \
  -H "Content-Type: application/json" \
  -d '{"limit": 10}'
```

---

## Common Commands

### Server Management

```bash
# Start development server
python manage.py runserver

# Start on specific port
python manage.py runserver 8000

# Run with auto-reload disabled
python manage.py runserver --noreload
```

### Database Management

```bash
# Initialize database tables
python -c "from database import init_database; init_database()"

# Add sample data
python sample_data.py

# Access Django shell
python manage.py shell
```

### Scraping

```bash
# Run all scrapers
python main.py scrape all

# Run specific sources
python main.py scrape github stackoverflow

# Run with parameters
python main.py scrape github --query "python" --max-results 20
```

### Maintenance

```bash
# Collect static files (if needed)
python manage.py collectstatic

# Show Django version
python manage.py version

# Show all available commands
python manage.py help
```

---

## Troubleshooting

### Port Already in Use

If port 8000 is already in use:

```bash
python manage.py runserver 8001
```

### Database Locked Error

If you encounter "database is locked" errors:

1. Ensure no other processes are accessing the database
2. Close any open database connections
3. Restart the Django server

### ChromeDriver Issues

If Selenium scrapers fail:

1. Ensure Chrome browser is installed
2. `webdriver-manager` will automatically download ChromeDriver
3. Check ChromeDriver executable permissions

### CORS Errors

If you see CORS errors from the frontend:

1. Verify `CORS_ALLOWED_ORIGINS` in `jobapi/settings.py` includes your frontend URL
2. Ensure `corsheaders` middleware is in `MIDDLEWARE` list
3. Restart the Django server after changes

### Module Not Found Errors

If you encounter import errors:

1. Ensure virtual environment is activated
2. Reinstall dependencies: `pip install -r requirements.txt`
3. Check Python path: `python -c "import sys; print(sys.path)"`

---

## Production Deployment

For production deployment:

1. **Set `DEBUG = False`** in `jobapi/settings.py`
2. **Set `SECRET_KEY`** to a secure value
3. **Configure `ALLOWED_HOSTS`** with your domain
4. **Use a production database** (PostgreSQL recommended)
5. **Set up static file serving** (WhiteNoise or nginx)
6. **Use a production WSGI server** (Gunicorn, uWSGI)
7. **Set up HTTPS** for secure connections
8. **Configure environment variables** securely
9. **Set up logging** for error tracking
10. **Use a reverse proxy** (nginx) for better performance

---

## Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework Documentation](https://www.django-rest-framework.org/)
- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [Project Architecture](../ARCHITECTURE.md)

---

## License

This project is part of the Job Database System. See the main project repository for license information.

