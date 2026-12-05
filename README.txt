LeadFlow CRM

Lead Management and Automated Commission System

Version: 1.0.0
Project Type: Web-based CRM application
Backend: Python · FastAPI
Frontend: HTML · CSS · JavaScript
Database: PostgreSQL

------------------------------------------------------------------------

1. Project Overview

LeadFlow CRM is a web-based customer relationship management system
designed to help sales teams manage leads, monitor sales activity, track
deposits, and calculate agent commissions from one central application.

The system brings important sales operations into a single workflow. It
helps administrators and managers oversee team performance while
allowing sales agents to work with their assigned leads and keep track
of their progress.

The project focuses on practical business requirements: organised lead
records, clear ownership, payment visibility, commission tracking, and
performance reporting.

2. Objectives

-   Maintain lead information in a centralised system.
-   Make lead ownership and assignment easier to manage.
-   Track lead progress through its sales status.
-   Record and monitor customer deposits.
-   Maintain commission rules and commission records.
-   Provide dashboards and reports to support business decisions.
-   Protect application features through authentication and role-based
    access.
-   Provide a straightforward interface for day-to-day sales operations.

3. Main Modules

Authentication and Access Control

-   User login using secure password verification.
-   JWT-based authentication for protected API requests.
-   Current-user profile endpoint.
-   Role-aware access to application functionality.

User and Agent Management

-   Create and manage application users.
-   Maintain user and agent information.
-   Support role-based access for administrative and sales workflows.

Lead Management

-   Create, view, search, and manage lead records.
-   Track lead status and assignment.
-   Associate leads with the responsible sales agent.
-   Monitor lead progress, including converted and lost leads.

Deposit Management

-   Record customer deposit information.
-   Track deposit status, including pending, confirmed, and rejected
    records.
-   Review deposit progress and confirmed amounts.

Commission Management

-   Maintain commission-related records and rules.
-   Track commission information associated with sales activity.
-   Support commission review and reporting.

Dashboard and Reports

-   Display key sales and lead performance information.
-   Show lead status distribution and conversion information.
-   Provide financial and deposit summaries.
-   Support agent-level performance reporting.
-   Present consolidated information to help users monitor activity.

Revenue and Performance View

-   Provide a visual view of sales and financial performance.
-   Help users understand lead outcomes, deposit progress, and
    commission-related figures.

  The exact information visible on each dashboard depends on the
  signed-in user’s role and the data returned by the API.

4. User Roles

The application is designed around role-based access.

  ---------------------------------------------------------------------
  Role                               Main responsibility
  ---------------------------------- ----------------------------------
  Admin                              Manage users and oversee
                                     system-wide operations and
                                     reports.

  Manager                            Monitor sales activity and team
                                     performance according to assigned
                                     permissions.

  Sales Agent                        Manage assigned leads and work
                                     with relevant sales and deposit
                                     records.
  ---------------------------------------------------------------------

Access to individual actions and records is controlled by the backend.
The frontend should not be treated as the security boundary.

5. Technology Stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Backend                 Python                  Application and
                                                  business logic

  API framework           FastAPI                 REST API development

  ASGI server             Uvicorn                 Run the API application

  Database                PostgreSQL              Persistent application
                                                  data

  ORM                     SQLAlchemy              Database models and
                                                  queries

  Migrations              Alembic                 Database schema
                                                  versioning

  Validation/settings     Pydantic and            Data validation and
                          pydantic-settings       configuration

  Authentication          JWT and python-jose     Token-based
                                                  authentication

  Password security       pwdlib with Argon2      Secure password hashing
                                                  and verification

  Frontend                HTML5                   Page structure

  Styling                 CSS3                    Application layout and
                                                  visual design

  Client-side logic       JavaScript              API communication and
                                                  interface behaviour

  Testing                 pytest and httpx        Automated backend and
                                                  API tests
  -----------------------------------------------------------------------

The frontend uses standard browser technologies and does not require a
Node.js build step.

6. Project Structure

The project is organised into separate frontend, backend, and test
areas.

    leadflow_crm/
    │
    ├── app/
    │   ├── core/           # Configuration, security and shared application logic
    │   ├── db/             # Database connection and session management
    │   ├── models/         # SQLAlchemy database models
    │   ├── routers/        # API route handlers
    │   ├── schemas/        # Request and response validation schemas
    │   ├── services/       # Business logic
    │   └── main.py         # FastAPI application entry point
    │
    ├── frontend/
    │   ├── index.html      # Main frontend page
    │   ├── css/
    │   │   └── style.css   # Application styling
    │   └── js/
    │       └── app.js      # Frontend logic and API integration
    │
    ├── tests/              # Automated tests
    ├── alembic/            # Database migration files (if present)
    ├── alembic.ini         # Alembic configuration (if present)
    ├── requirements.txt    # Python dependencies
    ├── .env                # Local environment configuration (not committed)
    └── README.md           # Project documentation

The structure above describes the main application areas. Individual
filenames may vary as the project evolves.

7. Requirements

Before running the project, install:

-   Python 3.10 or later
-   PostgreSQL
-   Git (optional, for version control)
-   A modern web browser
-   pip (Python package installer)

8. Installation and Setup

The following instructions use Windows PowerShell.

Step 1: Open the project directory

    cd C:\leadflow_crm

Step 2: Create a virtual environment

    python -m venv venv

Step 3: Activate the virtual environment

    .\venv\Scripts\Activate.ps1

If PowerShell blocks script execution, use an approved local execution
policy or activate the environment from Command Prompt instead.

Step 4: Install dependencies

    python -m pip install --upgrade pip
    pip install -r requirements.txt

Step 5: Configure the database

1.  Start PostgreSQL.
2.  Create a database for LeadFlow CRM.
3.  Configure the database connection and application security settings
    in the local .env file.
4.  Use the exact environment variable names expected by the
    application’s settings module.
5.  Keep real passwords, secret keys, and database credentials private.
    Do not commit .env to a public repository.

Step 6: Apply database migrations

If the project contains the Alembic configuration and migration folder,
run:

    alembic upgrade head

Step 7: Start the backend

From the project root, run:

    uvicorn app.main:app --reload

The API is expected to be available at:

    http://127.0.0.1:8000

Step 8: Open API documentation

FastAPI provides interactive API documentation at:

-   Swagger UI: http://127.0.0.1:8000/docs
-   ReDoc: http://127.0.0.1:8000/redoc

Use the frontend route configured by the application to open the CRM
interface. If the frontend is served separately during development, open
frontend/index.html using the project’s configured local serving method.

9. Important API Areas

The backend groups functionality into REST API routes. The main API
areas include:

  API area       Purpose
  -------------- ---------------------------------------------
  /auth          Login and authenticated-user information
  /users         User and agent management
  /leads         Lead records and lead operations
  /deposits      Deposit records and status tracking
  /commissions   Commission records and related operations
  /reports       Dashboard summaries and performance reports
  /health        Application and database health checks

Useful authentication and health routes include:

-   POST /auth/login – authenticate a user and obtain an access token.
-   GET /auth/me – retrieve the authenticated user’s information.
-   GET /health – check application health.
-   GET /health/db – check database connectivity.

For the complete request and response definitions, use the Swagger
documentation at /docs.

10. Security

Security is handled primarily by the backend.

-   Passwords are verified using Argon2-based password hashing.
-   JWT bearer tokens are used to authenticate protected requests.
-   Protected endpoints validate the user’s authentication.
-   Role-based permissions restrict access to authorised operations.
-   Database credentials and secret keys belong in environment
    configuration, not in source code.

For production deployment, use HTTPS, strong environment secrets,
restricted database access, secure backups, and an appropriate server
configuration.

11. Testing and Validation

The backend includes automated tests using pytest and httpx.

During the recorded development validation on 4 December 2026, the test
suite completed with:

-   125 tests passed
-   0 test failures
-   Python compilation check passed.
-   Alembic schema check reported no new upgrade operations.

These results describe that development validation run; tests should be
executed again against the final submitted project version.

To run the tests:

    pytest -v

To check Python compilation:

    python -m compileall app

12. Typical Business Workflow

1.  An authorised user signs in.
2.  An administrator manages users and access.
3.  Leads are added to the CRM and assigned to the responsible sales
    agent.
4.  The sales team updates lead information and progress.
5.  Customer deposits are recorded and their status is monitored.
6.  Commission information is maintained and reviewed.
7.  Dashboards and reports help authorised users review lead outcomes
    and financial progress.

13. Current Scope and Future Enhancements

LeadFlow CRM provides a foundation for centralised sales and commission
operations. Depending on business requirements, future releases may
include:

-   More detailed activity history and audit logs.
-   Automated reminders and follow-up notifications.
-   Advanced sales forecasting and trend analysis.
-   Exportable management reports.
-   Additional dashboard filters and custom date ranges.
-   Improved deployment, monitoring, and backup automation.
-   Expanded integration with email, messaging, or external business
    systems.

These are possible future enhancements and should not be interpreted as
features already delivered in the current version.

14. Development Notes

-   Keep the backend, frontend, and database responsibilities separate.
-   Validate important business rules on the backend.
-   Do not rely only on frontend role checks to protect sensitive
    operations.
-   Use Alembic migrations for database schema changes.
-   Add or update automated tests when changing business logic.
-   Never commit passwords, JWT secrets, production credentials, or
    private customer data.

15. Project Summary

LeadFlow CRM is a full-stack CRM application built to organise lead
management, sales follow-up, deposit tracking, and commission-related
operations.

By combining a FastAPI backend, PostgreSQL database, and browser-based
frontend, the system provides a structured foundation for sales teams
and management to work with business information in one place.

The project demonstrates practical application development across API
design, database modelling, authentication, role-based access, frontend
integration, business workflows, and automated testing.

------------------------------------------------------------------------

Project: LeadFlow CRM
Version: 1.0.0
Documentation: README.md
