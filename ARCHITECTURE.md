# Job Database System - Architecture Document

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture Layers](#architecture-layers)
3. [Backend Architecture](#backend-architecture)
4. [Frontend Architecture](#frontend-architecture)
5. [Database Schema](#database-schema)
6. [Key Algorithms](#key-algorithms)
7. [Data Flow](#data-flow)
8. [Technology Stack](#technology-stack)

---

## System Overview

The Job Database System is a full-stack application for job discovery, CV management, and application tracking. It consists of a React frontend, Django REST API backend, and SQLite database.

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    React Frontend (Port 3000)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │Dashboard │  │  Jobs    │  │   CVs    │  │Applications│  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│  ┌────────────────────────────────────────────────────────┐ │
│  │          React Router + Bootstrap UI                    │ │
│  └────────────────────────────────────────────────────────┘ │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTP/REST API
                            │ (CORS enabled)
┌───────────────────────────▼─────────────────────────────────┐
│              Django REST API Backend (Port 8000)            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Django REST Framework                   │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │  │
│  │  │ViewSets    │  │  Serializers│  │   Models   │    │  │
│  │  └────────────┘  └────────────┘  └────────────┘    │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Business Logic Layer                     │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │  │
│  │  │Scrapers  │  │ Managers │  │Matchers  │          │  │
│  │  └──────────┘  └──────────┘  └──────────┘          │  │
│  └──────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│              SQLite Database (job_database.db)              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │  Jobs    │  │Employers │  │   CVs    │  │Applications│ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Architecture Layers

### 1. Presentation Layer (React Frontend)
- **Purpose**: User interface and interaction
- **Components**: React components, routing, API client
- **State Management**: Component state, React hooks
- **Styling**: Bootstrap 5, React Bootstrap

### 2. API Layer (Django REST Framework)
- **Purpose**: HTTP endpoint exposure, request/response handling
- **Components**: ViewSets, APIViews, URL routing
- **Responsibilities**: Authentication, validation, serialization

### 3. Business Logic Layer
- **Purpose**: Core application logic
- **Components**: 
  - Scrapers (job data collection)
  - Managers (CV, Application management)
  - Matchers (CV-to-Job matching algorithms)

### 4. Data Access Layer
- **Purpose**: Database operations
- **Components**: SQLite3 direct queries, Django ORM models
- **Responsibilities**: CRUD operations, queries, transactions

### 5. Data Storage Layer
- **Purpose**: Persistent data storage
- **Components**: SQLite database file
- **Schema**: Jobs, Employers, CVs, Applications tables

---

## Backend Architecture

### Directory Structure

```
backend/
├── api/                          # Django REST API app
│   ├── models.py                # Django models (read-only, managed=False)
│   ├── serializers.py           # DRF serializers
│   ├── views.py                 # API ViewSets and APIViews
│   └── urls.py                  # URL routing (via main urls.py)
│
├── jobapi/                      # Django project settings
│   ├── settings.py              # Django configuration
│   ├── urls.py                  # Main URL routing
│   └── wsgi.py                  # WSGI configuration
│
├── scrapers/                    # Web scraping modules
│   ├── job_scraper.py          # Job scraping base class
│   ├── rss_scraper.py          # RSS feed scrapers
│   ├── api_scraper.py          # API-based scrapers
│   └── employer_scraper.py     # Employer data scraping
│
├── database.py                  # Database connection and initialization
├── cv_manager.py                # CV management and matching logic
├── application_manager.py       # Application tracking
├── config.py                    # Configuration management
├── main.py                      # CLI entry point, scraper orchestration
└── manage.py                    # Django management script
```

### Backend Components

#### 1. API Layer (`api/`)

**ViewSets**:
- `JobViewSet`: CRUD operations for jobs
  - List with search/filtering
  - Retrieve, create, update, delete
  - Statistics endpoint
- `EmployerViewSet`: Employer management
- `CVViewSet`: CV management with job matching
- `ApplicationViewSet`: Application tracking with status updates

**API Views**:
- `ScrapingView`: Trigger job scraping from multiple sources
- `EmployerScrapingView`: Trigger employer data collection
- `DashboardView`: Aggregate statistics for dashboard

**Serializers**:
- Convert Django models to/from JSON
- Validation, nested serialization
- List vs detail serializers for optimization

#### 2. Business Logic Layer

**Job Scrapers** (`scrapers/`):
- `JobScraper` (base class): Common scraping functionality
- RSS Scrapers: GitHub Jobs, Stack Overflow, RemoteOK
- API Scrapers: USAJobs.gov, WeWorkRemotely
- Selenium Scrapers: Indeed, Monster, BrighterMonday (anti-bot evasion)

**Managers**:
- `CVManager`: CV versioning, job matching algorithm
- `ApplicationManager`: Application lifecycle tracking, statistics

#### 3. Data Access Layer

**Database Module** (`database.py`):
- Thread-local SQLite connections (multi-threading support)
- Connection pooling
- Table initialization and migrations

**Direct SQL Queries**:
- All database operations use raw SQL (no ORM)
- SQLite3 Row factory for column access
- Prepared statements for security

---

## Frontend Architecture

### Directory Structure

```
react_frontend/
├── public/
│   └── index.html              # HTML template
│
├── src/
│   ├── api/
│   │   └── client.js           # Axios API client
│   │
│   ├── components/
│   │   ├── Dashboard.js        # Dashboard with statistics
│   │   ├── Jobs.js             # Job listing and search
│   │   ├── CVs.js              # CV management and matching
│   │   ├── Applications.js     # Application tracking
│   │   ├── Scraping.js         # Job scraping interface
│   │   └── Navigation.js       # Top navigation bar
│   │
│   ├── App.js                  # Main app component with routing
│   ├── App.css                 # Global styles
│   └── index.js                # React entry point
│
├── package.json                # Dependencies
└── package-lock.json
```

### Frontend Components

#### Component Hierarchy

```
App
├── Navigation
└── Routes
    ├── Dashboard
    │   ├── Statistics Cards
    │   └── Recent Jobs List
    │
    ├── Jobs
    │   ├── Search/Filter Bar
    │   └── Job Cards List
    │
    ├── CVs
    │   ├── CV List
    │   ├── Add CV Form
    │   └── Job Matching Interface
    │
    ├── Applications
    │   ├── Application List
    │   ├── Status Filters
    │   └── Application Details
    │
    └── Scraping
        ├── Source Selection
        ├── Query Parameters
        └── Scraping Trigger
```

#### API Client (`src/api/client.js`)

```javascript
// Axios instance with base configuration
apiClient = axios.create({
  baseURL: 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' }
})

// Organized API methods:
- jobsAPI: getAll(), getById(), getStatistics()
- employersAPI: getAll(), getById()
- cvsAPI: getAll(), create(), matchJobs()
- applicationsAPI: getAll(), create(), updateStatus()
- scrapingAPI: scrapeJobs(), scrapeEmployers()
- dashboardAPI: getStats()
```

#### State Management

- **Component State**: React `useState` hooks
- **Data Fetching**: `useEffect` hooks with API calls
- **Loading States**: Loading indicators during async operations
- **Error Handling**: Try-catch blocks, error messages

---

## Database Schema

### Entity Relationship Diagram

```
┌──────────────┐         ┌──────────────┐
│  Employers   │◄───────│    Jobs      │
│              │  1:N   │              │
│ - id (PK)    │         │ - id (PK)    │
│ - name       │         │ - title      │
│ - website    │         │ - company    │
│ - industry   │         │ - location   │
│ - ratings    │         │ - description│
└──────────────┘         │ - job_url    │
                         │ - source     │
                         │ - employer_id│
                         └──────┬───────┘
                                │
                         ┌──────▼──────────┐
                         │  Applications   │
                         │                 │
                         │ - id (PK)       │
                         │ - job_id (FK)   │
                         │ - cv_id (FK)    │
                         │ - status        │
                         │ - notes         │
                         └──────┬──────────┘
                                │
                         ┌──────▼──────┐
                         │     CVs     │
                         │             │
                         │ - id (PK)   │
                         │ - title     │
                         │ - version   │
                         │ - skills    │
                         │ - content   │
                         └─────────────┘
```

### Tables

#### 1. `employers`
```sql
CREATE TABLE employers (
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
```

#### 2. `jobs`
```sql
CREATE TABLE jobs (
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
```

#### 3. `cvs`
```sql
CREATE TABLE cvs (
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
```

#### 4. `applications`
```sql
CREATE TABLE applications (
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
```

### Indexes

```sql
CREATE INDEX idx_jobs_company ON jobs(company_name)
CREATE INDEX idx_jobs_source ON jobs(source)
CREATE INDEX idx_applications_job ON applications(job_id)
CREATE INDEX idx_applications_cv ON applications(cv_id)
CREATE INDEX idx_applications_status ON applications(status)
```

---

## Key Algorithms

### 1. Job Scraping Algorithm

#### RSS Feed Scraping
```python
Algorithm: RSS_Feed_Scraper
Input: feed_url, max_results
Output: list of job dictionaries

1. Parse RSS/Atom feed using feedparser
2. Extract entries (limit to max_results)
3. For each entry:
   a. Extract title, description, link, published date
   b. Parse company name from title or description
   c. Normalize location and employment type
   d. Check for duplicates (by job_url)
   e. Save to database
4. Return count of saved jobs
```

#### API-Based Scraping
```python
Algorithm: API_Job_Scraper
Input: api_url, params, max_results
Output: list of job dictionaries

1. Send HTTP GET request to API endpoint
2. Parse JSON response
3. Extract job listings array
4. For each job (limit to max_results):
   a. Map API fields to internal schema
   b. Transform dates to ISO format
   c. Extract structured data (salary, location)
   d. Save to database (avoid duplicates)
5. Return count of saved jobs
```

#### Selenium-Based Scraping (Anti-Bot Evasion)
```python
Algorithm: Selenium_Job_Scraper
Input: target_url, selectors, max_results
Output: list of job dictionaries

1. Initialize ChromeDriver with anti-detection options:
   - Headless mode
   - Custom user-agent
   - Disable automation flags
   - Hide navigator.webdriver property
2. Navigate to target URL
3. Wait for page load (JavaScript rendering)
4. Find job elements using CSS/XPath selectors
5. For each job element:
   a. Extract text content
   b. Parse job details (title, company, location)
   c. Follow link to get full description
   d. Save to database
6. Handle pagination if needed
7. Close browser
8. Return count of saved jobs
```

### 2. CV-to-Job Matching Algorithm

```python
Algorithm: Match_CV_To_Jobs (Improved Version)
Input: cv_id, limit
Output: sorted list of job matches with scores and breakdown

1. Define stop words set (common words to filter):
   STOP_WORDS = {'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 
                 'from', 'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 
                 'that', 'the', 'to', 'was', 'will', 'with', 'have', 
                 'this', 'these', 'they', 'them', 'their', ...}

2. Helper function: extract_meaningful_words(text):
   - Extract whole words only using regex: \b[a-z]{3,}\b
   - Filter out stop words
   - Return set of unique meaningful words (min 3 chars)

3. Helper function: whole_word_match(term, text):
   - Use word boundaries (\b) to ensure whole word match
   - Prevents partial matches (e.g., "Java" won't match "JavaScript")
   - Returns True if term appears as complete word in text

4. Load CV data:
   - title, content, skills, education, experience
   - Extract cv_title_words = extract_meaningful_words(cv_title)
   - Extract cv_desc_words = extract_meaningful_words(cv_content)
   - Parse skills (comma-separated) into cv_skills set
   - Filter skills: min 2 chars, not in STOP_WORDS

5. Load all jobs from database

6. For each job:
   a. Initialize score = 0.0, score_breakdown = {}
   b. Extract job_title, job_description
   c. Combine into job_text for skill matching
   
   d. Title Match Score (34 points):
      - job_title_words = extract_meaningful_words(job_title)
      - matching_title_words = job_title_words ∩ cv_title_words
      - title_score = (len(matching_title_words) / len(job_title_words)) × 34
      - score += title_score
      - score_breakdown['title_keywords'] = title_score
   
   e. Description Match Score (33 points):
      - job_desc_words = extract_meaningful_words(job_description)
      - matching_desc_words = job_desc_words ∩ cv_desc_words
      - desc_score = (len(matching_desc_words) / len(job_desc_words)) × 33
      - score += desc_score
      - score_breakdown['description_keywords'] = desc_score
   
   f. Skill Match Score (33 points):
      - For each skill in cv_skills:
          if whole_word_match(skill, job_text):
              matched_skills.append(skill)
      - skill_score = (len(matched_skills) / len(cv_skills)) × 33
      - score += skill_score
      - score_breakdown['skill_matches'] = skill_score
   
   g. If score > 0:
      - Append {job, score, matched_skills, score_breakdown} to matches

7. Sort matches by score (descending)

8. Update CV matching_score with best match

9. Return top N matches (limit)

Complexity: O(n × m) where n = jobs, m = avg job text length

Key Improvements:
- Whole-word matching prevents false positives (e.g., "Java" ≠ "JavaScript")
- Stop word filtering removes noise from common words
- Balanced scoring: Title (34%), Description (33%), Skills (33%)
- Detailed score breakdown for transparency
```

### 3. Application Statistics Algorithm

```python
Algorithm: Get_Application_Statistics
Input: None (uses all applications)
Output: statistics dictionary

1. Query total count:
   SELECT COUNT(*) FROM applications

2. For each status in ApplicationStatus enum:
   SELECT COUNT(*) FROM applications WHERE status = status.value

3. Build statistics dictionary:
   {
     'total': total_count,
     'by_status': {
       'draft': count,
       'submitted': count,
       ...
     }
   }

4. Return statistics

Complexity: O(s) where s = number of statuses
```

### 4. Database Thread-Local Connection Algorithm

```python
Algorithm: Get_Thread_Local_Connection
Input: DATABASE_PATH
Output: SQLite connection object

1. Check if thread-local storage has connection:
   if hasattr(_thread_local, 'conn') and _thread_local.conn:
       return _thread_local.conn

2. Create new connection:
   conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
   conn.row_factory = sqlite3.Row

3. Store in thread-local storage:
   _thread_local.conn = conn

4. Return connection

Purpose: Prevents SQLite threading errors in Django multi-threaded environment
```

---

## Data Flow

### 1. Job Scraping Flow

```
User Request (Frontend)
    ↓
POST /api/scrape/jobs/
    ↓
ScrapingView.post()
    ↓
main.scrape_jobs()
    ↓
┌─────────────────────────────────────┐
│ Initialize Scrapers Based on Source │
│ - RSSScraper                        │
│ - APIScraper                        │
│ - SeleniumScraper                   │
└──────────┬──────────────────────────┘
           ↓
    Each Scraper.scrape_jobs()
           ↓
    ┌──────────────────────┐
    │ For each job found:  │
    │ 1. Parse data        │
    │ 2. Check duplicates  │
    │ 3. Create employer   │
    │ 4. Save job          │
    └──────┬───────────────┘
           ↓
    database.get_connection()
           ↓
    SQL INSERT INTO jobs
           ↓
    Return success response
```

### 2. CV Job Matching Flow

```
User Request (Frontend)
    ↓
POST /api/cvs/{id}/match_jobs/
    ↓
CVViewSet.match_jobs()
    ↓
CVManager.match_cv_to_jobs()
    ↓
┌────────────────────────────────────┐
│ 1. Load CV from database           │
│ 2. Extract CV text and skills      │
│ 3. Load all jobs from database     │
│ 4. For each job:                   │
│    - Calculate match score         │
│    - Track matched skills          │
│ 5. Sort by score (descending)      │
│ 6. Update CV matching_score        │
│ 7. Return top N matches            │
└──────────┬─────────────────────────┘
           ↓
    Serialize matches
           ↓
    JSON Response to Frontend
```

### 3. Application Creation Flow

```
User Request (Frontend)
    ↓
POST /api/applications/
    ↓
ApplicationViewSet.create()
    ↓
ApplicationCreateSerializer.validate()
    ↓
ApplicationManager.add_application()
    ↓
┌────────────────────────────────────┐
│ 1. Validate job_id exists          │
│ 2. Validate cv_id exists           │
│ 3. Parse status enum               │
│ 4. Set application_date            │
│ 5. INSERT INTO applications        │
│ 6. Commit transaction              │
└──────────┬─────────────────────────┘
           ↓
    Return Application object
           ↓
    ApplicationSerializer
           ↓
    JSON Response to Frontend
```

### 4. Dashboard Statistics Flow

```
User Request (Frontend)
    ↓
GET /api/dashboard/
    ↓
DashboardView.get()
    ↓
┌────────────────────────────────────┐
│ 1. Count total_jobs                │
│ 2. Count total_employers           │
│ 3. Count total_cvs                 │
│ 4. Count total_applications        │
│ 5. Get recent_jobs (TOP 5)         │
│ 6. Get application_statistics      │
└──────────┬─────────────────────────┘
           ↓
    Combine into response dict
           ↓
    JSON Response to Frontend
```

---

## Technology Stack

### Backend
- **Framework**: Django 5.2.8
- **API**: Django REST Framework 3.16.1
- **Database**: SQLite3 (with thread-local connections)
- **Web Scraping**:
  - `requests`: HTTP requests
  - `beautifulsoup4`: HTML parsing
  - `selenium`: Browser automation
  - `webdriver-manager`: ChromeDriver management
  - `feedparser`: RSS/Atom feed parsing
- **Utilities**:
  - `python-dotenv`: Environment variable management

### Frontend
- **Framework**: React 19.2.0
- **Routing**: React Router DOM 6.30.2
- **HTTP Client**: Axios 1.13.2
- **UI Framework**: Bootstrap 5.3.8, React Bootstrap 2.10.10
- **Build Tool**: Create React App / React Scripts 5.0.1

### Development Tools
- **Python**: 3.13.4
- **Node.js**: v18.20.8
- **Package Managers**: pip, npm

### Infrastructure
- **Web Server**: Django development server (development)
- **Database**: SQLite3 file-based database
- **CORS**: django-cors-headers for cross-origin requests

---

## Security Considerations

### Current Implementation
- **SQL Injection Prevention**: Parameterized queries (prepared statements)
- **CORS Configuration**: Whitelist allowed origins (localhost:3000)
- **Input Validation**: Django REST Framework serializers
- **CSRF Protection**: Enabled for session-based auth (future)

### Future Enhancements
- Authentication/Authorization (JWT tokens)
- Rate limiting for scraping endpoints
- Input sanitization for user-generated content
- HTTPS for production deployment
- Database encryption at rest

---

## Performance Considerations

### Current Optimizations
- **Database Indexes**: On frequently queried columns (company_name, source, status)
- **Pagination**: 20 items per page in API responses
- **Thread-Local Connections**: Prevents SQLite connection conflicts
- **Eager Loading**: select_related() for foreign keys

### Potential Improvements
- **Caching**: Redis for frequently accessed data
- **Database Connection Pooling**: For production SQLite alternatives
- **Asynchronous Scraping**: Celery for background job scraping
- **Full-Text Search**: SQLite FTS5 for better job search
- **CDN**: For static assets in production

---

## Scalability Considerations

### Current Limitations
- **Single SQLite Database**: File-based, not suitable for high concurrency
- **Synchronous Scraping**: Blocks API requests during scraping
- **In-Memory Matching**: Loads all jobs into memory for matching

### Future Scaling Options
1. **Database Migration**: PostgreSQL for production
2. **Background Tasks**: Celery + Redis/RabbitMQ for scraping
3. **Search Engine**: Elasticsearch for job search and matching
4. **Load Balancing**: Multiple Django instances behind nginx
5. **Caching Layer**: Redis for frequently accessed data

---

## Deployment Architecture (Future)

```
┌─────────────────────────────────────────────────────────┐
│                    Load Balancer (nginx)                │
└───────────────┬───────────────────┬─────────────────────┘
                │                   │
    ┌───────────▼────────┐  ┌──────▼──────────┐
    │  Django Instance 1 │  │ Django Instance 2│
    └───────────┬────────┘  └──────┬──────────┘
                │                   │
                └───────────┬───────┘
                            │
                ┌───────────▼───────────┐
                │   PostgreSQL DB       │
                └───────────────────────┘
                            │
                ┌───────────▼───────────┐
                │   Redis Cache         │
                └───────────────────────┘
                            │
                ┌───────────▼───────────┐
                │   Celery Workers      │
                │   (Job Scraping)      │
                └───────────────────────┘

┌─────────────────────────────────────────────────────────┐
│              React Frontend (Build)                     │
│              Served via CDN / Static Host               │
└─────────────────────────────────────────────────────────┘
```

---

## API Endpoints Summary

### Jobs
- `GET /api/jobs/` - List jobs (with search/filter)
- `GET /api/jobs/{id}/` - Get job details
- `GET /api/jobs/statistics/` - Get job statistics

### Employers
- `GET /api/employers/` - List employers
- `GET /api/employers/{id}/` - Get employer details

### CVs
- `GET /api/cvs/` - List CVs
- `POST /api/cvs/` - Create new CV
- `GET /api/cvs/{id}/` - Get CV details
- `POST /api/cvs/{id}/match_jobs/` - Match CV to jobs

### Applications
- `GET /api/applications/` - List applications
- `POST /api/applications/` - Create application
- `PATCH /api/applications/{id}/update_status/` - Update status
- `GET /api/applications/statistics/` - Get statistics

### Scraping
- `POST /api/scrape/jobs/` - Trigger job scraping
- `POST /api/scrape/employers/` - Trigger employer scraping

### Dashboard
- `GET /api/dashboard/` - Get dashboard statistics

---

## Error Handling Strategy

### Backend
- **API Errors**: HTTP status codes (400, 404, 500)
- **Validation Errors**: DRF serializer validation messages
- **Database Errors**: Try-catch blocks with rollback
- **Scraping Errors**: Log errors, continue with other sources

### Frontend
- **API Errors**: Axios interceptors, error state handling
- **User Feedback**: Bootstrap alerts, toast notifications
- **Loading States**: Spinners during async operations

---

## Testing Strategy (Future)

### Backend Tests
- Unit tests for managers and scrapers
- API endpoint integration tests
- Database query tests
- Algorithm correctness tests (matching)

### Frontend Tests
- Component rendering tests
- User interaction tests
- API integration tests
- E2E tests with Cypress

---

## Conclusion

This architecture provides a solid foundation for a job database system with:
- Clear separation of concerns
- Scalable component design
- Well-defined data flow
- Comprehensive algorithms documented
- Room for future enhancements

The system is currently optimized for development and can be extended for production deployment with the suggested improvements.

