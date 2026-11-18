# 🏀 Hoop House — Basketball Facility Management System

Hoop House is a web-based basketball facility management system built using **Python, Flask, and SQLite**.

The goal of Hoop House is to make it easier for basketball facilities to manage gym sessions, teams, player registrations, and equipment in one place.

The application is designed for both customers and staff, with different features based on their roles.

## Technologies Used

- **Backend:** Python, Flask
- **Frontend:** HTML, CSS, JavaScript, Jinja2
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy
- **Authentication:** Flask-Login
- **Password Security:** Werkzeug password hashing
- **Environment Variables:** python-dotenv
- **Version Control:** Git and GitHub

## Requirements

Before running Hoop House, make sure you have:

- Python 3.10 or newer
- Git
- Visual Studio Code or another code editor
- pip (Python package installer)
- A web browser

SQLite is included with Python, so you do not need to install MySQL or MySQL Workbench.

## Running Hoop House Locally

### 1. Clone the Repository

Open your terminal and run:

```bash
git clone https://github.com/xjtrail-code/hoop-house.git
cd hoop-house
```

**Note:** These Flask setup instructions apply after the updated Python project files have been pushed to GitHub.

### 2. Create a Virtual Environment

Creating a virtual environment helps keep the project's Python packages separate from other projects.

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

Install the required Python packages:

```bash
pip install Flask Flask-SQLAlchemy Flask-Login python-dotenv
```

Once a `requirements.txt` file has been added to the repository, dependencies can be installed using:

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project's root directory.

Add:

```env
SECRET_KEY=replace_with_a_random_secret_key
DATABASE_URL=sqlite:///hoophouse.db
```

Replace the secret key placeholder with a securely generated random value.

The `.env` file contains configuration information and should never be uploaded to GitHub.

### 5. Set Up the Database

Hoop House uses SQLite with Flask-SQLAlchemy.

From the project's root directory, open the Python shell:

```bash
python
```

Then run:

```python
from app import app
from models import db

with app.app_context():
    db.create_all()
```

Exit Python:

```python
exit()
```

This creates the database tables defined in `models.py`.

The SQLite database is stored in Flask's `instance` directory when using the configured relative database URL.

### 6. Start the Application

Run:

```bash
python app.py
```

Once Flask starts, open:

http://127.0.0.1:5000

The application will run locally on your computer.

## Project Structure

The Flask version uses the following structure:

```text
hoop-house/
│
├── app.py
├── models.py
├── .env
├── README.md
│
├── static/
│   ├── css/
│   │   └── styles.css
│   └── images/
│       └── hoop-house-bg.png
│
├── templates/
│   ├── login.html
│   ├── register.html
│   └── dashboard.html
│
└── instance/
    └── hoophouse.db
```

**Main files:**

- `app.py` — Flask application, routes, and authentication logic.
- `models.py` — Database models and relationships.
- `templates/` — HTML pages rendered using Jinja2.
- `static/` — CSS, JavaScript, and image assets.
- `.env` — Local application configuration.
- `instance/` — Local SQLite database storage.

## Application Features

### Customer Features

Hoop House is being developed to allow customers to:

- Create an account and sign in.
- View available gym sessions.
- Register for open gym.
- Create basketball teams.
- Request membership in existing teams.
- Participate in leagues.
- Request available basketball equipment.

### Staff Features

Staff functionality is planned to include:

- Managing gym sessions.
- Viewing customer registrations.
- Managing equipment inventory.
- Recording equipment checkouts and returns.
- Monitoring facility activity.

### Database Models

The application's SQLAlchemy models include:

1. User
2. GymSession
3. Registration
4. Team
5. TeamMembership
6. TeamRequest
7. League
8. LeagueTeam
9. Equipment
10. EquipmentCheckout

These models provide the foundation for gym scheduling, teams, leagues, equipment management, and user accounts.

## Authentication

Hoop House uses Flask-Login to manage user authentication.

The authentication system includes:

- User registration.
- User login.
- Password hashing.
- Protected pages.
- User logout.
- Customer and staff roles in the database.

### Login Page

The login page features a custom Hoop House design with:

- Navy-blue background.
- Basketball-themed image.
- Centered login card.
- Email and password fields.
- Orange Sign In button.
- Create Account button.

### Registration Page

The registration page uses the same design and includes:

- Full name.
- Email address.
- Password.
- Confirm password.
- Create Account button.
- Link to the login page.

The interface is designed to be responsive across different screen sizes.

## Current Development Progress

### Completed or Started

- Flask application setup.
- SQLite database configuration.
- SQLAlchemy database models.
- User registration and login routes.
- Flask-Login authentication setup.
- Login page redesign.
- Registration page redesign.
- Basketball-themed styling.
- Basic dashboard route and template.

### In Development

- Customer dashboard functionality.
- Gym session registration.
- Team creation and membership management.
- Equipment requests and tracking.
- Staff management pages.
- League management functionality.

## Troubleshooting

### Flask Is Not Installed

Run:

```bash
pip install Flask
```

### Missing Python Packages

Install the project dependencies:

```bash
pip install Flask Flask-SQLAlchemy Flask-Login python-dotenv
```

### Database Errors

Make sure the `DATABASE_URL` environment variable is configured and the database tables have been created.

### Images or CSS Are Not Loading

Make sure the assets are inside the `static` directory and referenced through Flask's `url_for()` function.

Example:

```html
<link rel="stylesheet" href="{{ url_for('static', filename='css/styles.css') }}">
```

### Application Will Not Start

Check that your virtual environment is activated, required packages are installed, and `.env` is configured correctly.

## Current Limitations

Hoop House is still in development and is not ready for public deployment.

Several features have database models but do not yet have completed frontend and backend functionality.

Before deployment, the project will need additional improvements, including server-side form validation, authorization checks, CSRF protection, rate limiting, secure deployment configuration, and testing.

## Future Improvements

Planned improvements include:

- Fully functional customer and staff dashboards.
- Session scheduling and registration.
- Team management and recruiting.
- League scheduling.
- Equipment checkout and return tracking.
- Improved account management.
- Better mobile responsiveness.
- Reporting and facility analytics.

## Project Status

**Status: Active Development**

Hoop House is currently being rebuilt from its original PHP/MySQL implementation using Python Flask and SQLite.

The current focus is establishing the application's foundation, authentication system, user interface, and database structure before completing the remaining facility-management features.

The application is being developed and tested locally. A publicly hosted version is not yet available.

## Repository

**GitHub:** https://github.com/xjtrail-code/hoop-house

Hoop House — Basketball Facility Management System.