# PLACIFY – Your Student Career Launchpad

> **Tagline:** *Build Skills. Discover Opportunities. Get Placement Ready.*

Placify turns placement preparation into a practical, measurable plan. Students build skills, prepare for aptitude and interviews, discover internships, create a resume, and get a personalized Placement Readiness Index. The product's signature idea is a single career dashboard that shows students what to do next, while giving placement teams a secure review workflow.

Placement coordinators and college administrators receive a dedicated control panel to post internships, inspect candidate profiles, and manage applications with working **ACCEPT**, **REJECT**, and **SHORTLIST** controls integrated with automated Gmail SMTP notification dispatches.

---

## 1. Key Platform Features

- **Personal Email Verification via Gmail SMTP**: Real 6-digit OTP verification ensures every student account is bound to a verified personal email address before access is granted.
- **Two-Step Admin Sign-In**: Administrators verify their password with a one-time code sent to their registered email. In simulation mode, the demo code appears on the verification page.
- **Dynamic Placement Readiness Index (PRI)**: Mathematical competency score (out of 100%) calculated strictly from live database records:
  - Technical Skills Portfolio: **30%**
  - Aptitude Assessment Accuracy: **30%**
  - HR STAR Behavioral Preparation: **20%**
  - Resume Profile Completeness: **10%**
  - Internship Engagement: **10%**
- **ReportLab PDF Resume Engine**: Instant generation of ATS-friendly, clean executive PDF resumes that can be downloaded by students and reviewed by placement admins.
- **Administrative Application Review Desk**: Full candidate evaluation desk with applicant profile, academic CGPA, verified skills, and resume preview. Working buttons for **ACCEPT**, **SHORTLIST**, and **REJECT** update database states and trigger automated candidate notification emails.
- **Interactive Aptitude Engine**: Timed tests with question palettes across Quantitative Aptitude, Logical Reasoning, and Verbal Ability with post-test solution breakdowns and explanations.
- **HR Behavioral Preparation**: Model interview questions with high-scoring answers and tips following the STAR (Situation, Task, Action, Result) method. Students can record and save customized practice notes.
- **Modern SaaS Aesthetics**: Deep navy sidebar (`#0f172a`), clean slate background (`#f8fafc`), vibrant blue and purple accents, subtle elevation shadows, and Chart.js analytics.

---

## 2. Project Folder Structure

```
PLACIFY/
│
├── app.py                      # Flask application factory and CLI commands
├── config.py                   # Centralized configuration and environment loader
├── requirements.txt            # Python dependencies
├── .env                        # Local active configuration
├── .env.example                # Sample template for environment variables
├── .gitignore                  # Git ignore rules
├── README.md                   # Complete documentation and setup manual
│
├── database/
│   ├── __init__.py             # Database package initialization
│   ├── init.py                 # Package alias
│   ├── db.py                   # PyMySQL connection pool, health check & CLI
│   ├── schema.sql              # Complete DDL for all 17 MariaDB tables
│   └── seed_data.sql           # Skills, internships, aptitude & HR question banks
│
├── modules/
│   ├── __init__.py
│   ├── init.py
│   ├── auth.py                 # Registration, OTP verification, login, password recovery
│   ├── email_service.py        # Gmail SMTP email dispatcher with HTML templates
│   ├── dashboard.py            # Student dashboard metrics and charts
│   ├── profile.py              # Academic profile, CGPA, and portfolio links
│   ├── skills.py               # Technical and soft skills CRUD and gap recommendations
│   ├── internships.py          # Internship listings, search, filters, apply
│   ├── aptitude.py             # Timed mock tests, palettes, automated scoring
│   ├── hr_preparation.py       # HR interview question bank and practice notes
│   ├── resume.py               # Resume builder and ReportLab PDF downloads
│   ├── readiness.py            # Placement Readiness Index calculation
│   └── admin.py                # Admin portal: drives, applications, accept/reject
│
├── services/
│   ├── __init__.py
│   ├── init.py
│   ├── otp_service.py          # Secure OTP generator, MariaDB hashing, and verification
│   ├── resume_service.py       # ReportLab PDF generator and completion calculator
│   ├── readiness_service.py    # Multi-factor mathematical placement readiness engine
│   └── notification_service.py # In-app notification dispatcher
│
├── templates/
│   ├── base.html               # Shared layout (Bootstrap 5, Chart.js, Sidebar)
│   ├── index.html              # Modern commercial landing page
│   ├── auth/
│   │   ├── register.html       # Student registration
│   │   ├── verify_email.html   # 6-digit OTP verification screen
│   │   ├── login.html          # Student authentication
│   │   └── forgot_password.html# OTP password recovery
│   ├── dashboard/
│   │   └── dashboard.html      # Student KPI cards and analytics charts
│   ├── profile/
│   │   └── profile.html        # Academic profile view & edit
│   ├── skills/
│   │   └── skills.html         # Skills manager and missing skill recommendations
│   ├── internships/
│   │   ├── internship_list.html# Searchable internship catalog
│   │   ├── internship_details.html # Skill-matching and role details
│   │   ├── apply.html          # Application submission
│   │   └── my_applications.html# Real-time application tracker
│   ├── aptitude/
│   │   ├── aptitude_home.html  # Category hub and test history
│   │   ├── test.html           # Interactive test with 10-min countdown
│   │   └── results.html        # Detailed score card and solutions
│   ├── hr/
│   │   ├── questions.html      # HR question bank and progress bar
│   │   └── practice.html       # STAR method tips and practice notepad
│   ├── resume/
│   │   ├── resume_form.html    # Form with dynamic row additions
│   │   └── resume_preview.html # Live preview and download
│   ├── readiness/
│   │   └── readiness.html      # 5-factor competency radar and recommendations
│   └── admin/
│       ├── admin_login.html    # Secure admin login
│       ├── admin_verify_otp.html # Administrator sign-in verification
│       ├── admin_dashboard.html# Drives, applications, and student stats
│       ├── manage_students.html# Student directory and CGPA tracker
│       ├── manage_internships.html # Internship drives list
│       ├── add_internship.html # Create / edit internship posting
│       ├── applications.html   # Full application queue with status filters
│       ├── application_details.html # Candidate review with ACCEPT/REJECT buttons
│       ├── manage_aptitude.html# Admin aptitude question editor
│       └── manage_hr_questions.html # Admin HR question editor
│
├── static/
│   ├── css/
│   │   ├── style.css           # SaaS design system and color palette
│   │   ├── auth.css            # Registration and OTP card styling
│   │   ├── dashboard.css       # Sidebar, KPI cards, and charts
│   │   ├── admin.css           # Admin badges and review button groups
│   │   └── responsive.css      # Mobile breakpoints
│   ├── js/
│   │   ├── main.js             # OTP auto-focus, mobile drawer, alerts
│   │   ├── dashboard.js        # Chart.js radar and doughnut visualizations
│   │   ├── aptitude.js         # Countdown timer and question palette
│   │   └── admin.js            # Admin analytics bar chart and action modals
│   └── images/
│       └── logo.png            # Placify brand logo
│
├── generated_resumes/          # Directory storing compiled student PDF resumes
│
└── tests/
    ├── test_auth.py            # Registration, duplicate check, OTP verification
    ├── test_skills.py          # Skill CRUD and proficiency changes
    ├── test_internships.py     # Internship application and duplicate prevention
    ├── test_admin.py           # Admin auth, accept/reject actions, audit history
    ├── test_readiness.py       # Mathematical readiness calculations
    ├── test_security.py        # CSRF and safe schema initialization checks
    └── test_email_service.py   # Notification HTML escaping
```

---

## 3. Database Architecture (MariaDB: `placify_db`)

The database consists of **17 normalized tables** with foreign key constraints, indexes, and cascades:

1. `students`: Personal records, verified email, phone, college, department, graduation year, password hash.
2. `admins`: Administrator accounts with role-based access.
3. `email_verification`: 6-digit OTP hashes, expiration timestamps, attempt tracking, and serialized pending registration payloads.
4. `password_resets`: Password recovery tokens and expiration.
5. `student_profiles`: Extended student bio, CGPA, LinkedIn, GitHub, and portfolio URLs.
6. `skills`: System catalog of Technical and Soft skills.
7. `student_skills`: Many-to-many relationship tracking student proficiency (Beginner, Intermediate, Advanced).
8. `internships`: Company postings, stipend, location type, required skills, eligibility criteria, and deadlines.
9. `applications`: Candidate applications with cover letters and attached resumes. Unique constraint prevents duplicate applications.
10. `application_reviews`: Audit history recording administrative decisions (Accepted, Shortlisted, Rejected), reviewer ID, and feedback remarks.
11. `aptitude_questions`: Multiple-choice questions categorized by Quantitative, Logical, and Verbal.
12. `aptitude_results`: Test score records with percentage and completion duration.
13. `hr_questions`: Behavioral interview questions with model answers and STAR tips.
14. `hr_practice`: Candidate customized notes and practiced flags.
15. `resumes`: Structured JSON resume datasets, achievements, and compiled PDF paths.
16. `readiness_scores`: Cached placement readiness dimensions and personalized recommendations.
17. `notifications`: In-app notification messages and read/unread flags.

---

## 4. Environment Configuration (`.env`)

Copy `.env.example` to `.env` in the project root. `run.bat` creates the copy on first launch; review the values before starting the application. Generate a unique session secret with `python -c "import secrets; print(secrets.token_hex(32))"` and put it in `SECRET_KEY`. Do not commit `.env` or share SMTP credentials.

```ini
# Placify Core Configuration
SECRET_KEY=replace-with-a-random-64-character-hex-secret
FLASK_ENV=development
FLASK_DEBUG=0

# MariaDB / MySQL Configuration
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=placify_db

# Gmail SMTP Configuration for Email OTP and Notifications
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_gmail_app_password
MAIL_DEFAULT_SENDER=Placify Placement Portal <no-reply@placify.edu>

# Set to True for local testing without active Gmail credentials.
# OTP codes appear on verification screens and are written to the server console in simulation mode.
SIMULATE_EMAIL=True
```

### Configuring Gmail SMTP for Live Emails
To send live OTP and application status emails via Google's servers:
1. Log into your Google Account and navigate to **Security** &rarr; **2-Step Verification**.
2. At the bottom, select **App Passwords**.
3. Generate a new App Password named "Placify". Copy the 16-character string.
4. In `.env`, set:
   ```ini
   MAIL_USERNAME=your_account@gmail.com
   MAIL_PASSWORD=xxxx xxxx xxxx xxxx
   SIMULATE_EMAIL=False
   ```

---

## 5. Installation & Setup Instructions

### Step 1: Install Python Dependencies
```powershell
pip install -r requirements.txt
```

### Step 2: Ensure MariaDB is Running
Ensure MariaDB (via XAMPP or native service) is running on port 3306.
Verify with:
```powershell
python app.py check-db
```

### Step 3: Initialize Database & Seed Data
Initialize all 17 tables and load initial skills, sample internships, and question banks. Schema creation preserves existing tables, and seed records are not inserted again if already loaded:
```powershell
python app.py init-db
```

### Step 4: Create the Placement Administrator Account
Create the initial administrator account securely via CLI. Use your own unique username and email; the password prompt is hidden and requires at least 12 characters:
```powershell
python app.py create-admin placify-admin coordinator@example.com "Placify Administrator"
```

### Step 5: Start the Placify Application
```powershell
python app.py
```
Open your browser and navigate to:
**http://127.0.0.1:5000**

- **Student Portal**: [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login)
- **Placement Admin Portal**: [http://127.0.0.1:5000/admin/login](http://127.0.0.1:5000/admin/login)
  - Sign in with the administrator credentials you created using the CLI, then enter the one-time code sent to the registered email.
  - With `SIMULATE_EMAIL=True`, the admin verification page displays a demo OTP instead of requiring SMTP delivery.

---

## 6. Running the Automated Test Suite

Run the full integration test suite covering authentication, skills CRUD, internships, administrative review actions, and placement readiness calculations:

```powershell
python -m unittest discover -s tests -v
```

The authentication, skills, internship, admin, and readiness integration tests require MariaDB to be running with the project schema and seed data loaded. The CSRF security tests run without a database.
