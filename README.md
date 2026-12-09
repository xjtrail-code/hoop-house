# Hoop House

## CSC 335 – Database Systems Final Project

### Project Overview

Hoop House is a web-based basketball facility management system designed to manage gym sessions, customer registrations, basketball teams, leagues, equipment inventory, and equipment checkouts.

The application provides two separate portals for staff and customers, allowing users to access features based on their assigned roles.

## Features

### Staff Portal

- Dashboard with real-time database statistics
- Create, edit, and delete gym sessions
- Manage customer registrations
- Manage basketball teams and team memberships
- Create leagues and manage team enrollments
- Manage equipment inventory
- Approve and decline equipment requests
- Process equipment returns and damaged equipment
- Manage customer information
- View reports and analytics

### Customer Portal

- Create an account and log in
- View available gym sessions
- Register for and cancel gym sessions
- Create basketball teams
- Request to join existing teams
- Request equipment
- View personal activity

## Technologies Used

- Python
- Flask
- SQLite
- SQLAlchemy
- Flask-Login
- Werkzeug
- HTML
- CSS
- JavaScript
- Jinja2

## Database Design

The relational database consists of 10 tables:

| Table | Description |
|---|---|
| users | Staff and customer accounts |
| gym_sessions | Scheduled basketball sessions |
| registrations | Customer session registrations |
| teams | Basketball team information |
| team_memberships | Team membership records |
| team_requests | Requests to join teams |
| leagues | Basketball league information |
| league_teams | Team enrollment in leagues |
| equipment | Equipment inventory |
| equipment_checkouts | Equipment requests, loans, and returns |

The database uses primary keys, foreign keys, unique constraints, and NOT NULL constraints to maintain data integrity.

The Entity Relationship Diagram is included in the database folder.

## SQL Implementation

The application combines SQLAlchemy with directly written SQL statements for major database operations.

SQL operations include:

- SELECT, INSERT, UPDATE, and DELETE statements
- INNER JOIN and LEFT JOIN
- Aggregate functions, including COUNT and SUM
- GROUP BY and ORDER BY
- Subqueries
- CASE expressions
- Parameterized queries
- INSERT with ON CONFLICT
- Transaction commits and rollbacks

Direct SQL statements are integrated into dashboard statistics, gym session statistics, registration management, equipment checkout approvals, equipment returns, and reports.

Additional SQL statements are documented in `database/queries.sql`.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/xjtrail-code/hoop-house.git
cd hoop-house
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

For macOS or Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the main project directory.

```env
SECRET_KEY=replace-with-your-own-secret-key
DATABASE_URL=sqlite:///hoophouse.db
```

SQLite does not require a separate database server.

### 5. Initialize and seed the database

```bash
python seed.py
```

The seed script creates the database tables if they do not already exist and populates them with demonstration records.

Existing database records are preserved. Seeding is skipped if the demo staff account already exists.

### 6. Run the application

```bash
python app.py
```

Open the application in a web browser:

http://127.0.0.1:5000

## Demonstration Accounts

| Role | Email | Password |
|---|---|---|
| Staff | staff@hoophouse.demo | HoopHouse123! |
| Customer | jordan@hoophouse.demo | HoopHouse123! |
| Customer | alex@hoophouse.demo | HoopHouse123! |
| Customer | taylor@hoophouse.demo | HoopHouse123! |

These accounts are intended for local demonstration and testing only.

## Project Structure

```text
hoop-house/
├── app.py
├── models.py
├── seed.py
├── requirements.txt
├── README.md
├── database/
│   ├── schema.sql
│   ├── queries.sql
│   └── Hoop_House_ERD.png
├── instance/
│   └── hoophouse.db
├── static/
└── templates/
```

## Database Integrity and Validation

The application includes validation and database protections to prevent:

- Duplicate email addresses
- Duplicate session registrations
- Duplicate team memberships
- Duplicate league enrollments
- Registrations exceeding session capacity
- Equipment checkouts exceeding available inventory
- Invalid equipment return quantities
- Unauthorized access to staff functionality

Transactions and rollback operations are used to maintain consistency during equipment checkout and return operations.

## Conclusion

Hoop House demonstrates the practical implementation of a relational database within a functional web application. The project incorporates database design, SQL queries, user authentication, role-based access, transaction management, and reporting to support basketball facility operations.

Developed for CSC 335 – Database Systems.