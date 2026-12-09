
import os
from models import Equipment, EquipmentCheckout, User
from models import Equipment, EquipmentCheckout
from models import TeamMembership, TeamRequest, LeagueTeam
from sqlalchemy import text
from models import League, LeagueTeam, Team
from flask import Flask, render_template, request, redirect, url_for, flash , abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from dotenv import load_dotenv
from models import (
    db, User, GymSession, Registration,
    Team, League, Equipment, EquipmentCheckout
)
from datetime import datetime

load_dotenv()

app = Flask(__name__)

# Flask configuration
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Connect database
db.init_app(app)

# Set up login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Homepage
@app.route("/")
def home():
    return render_template("index.html")

# User registration
@app.route("/register", methods=["GET", "POST"])
def register():
    from flask import render_template, request, redirect, url_for, flash
    from werkzeug.security import generate_password_hash

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            flash("Please complete all fields. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("An account with this email already exists.")
            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="customer"
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully!")
        return redirect(url_for("register"))

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("You have successfully logged in!")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")
        return redirect(url_for("login"))

    return render_template("login.html")




# User logout
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "staff":

        # Handwritten SQL - Dashboard Statistics

        total_customers = db.session.execute(
            text("SELECT COUNT(*) FROM users WHERE role = 'customer'")
        ).scalar()

        total_sessions = db.session.execute(
            text("SELECT COUNT(*) FROM gym_sessions")
        ).scalar()

        total_teams = db.session.execute(
            text("SELECT COUNT(*) FROM teams")
        ).scalar()

        pending_requests = db.session.execute(
            text("""
                SELECT COUNT(*)
                FROM equipment_checkouts
                WHERE status = 'requested'
            """)
        ).scalar()

        upcoming_sessions = GymSession.query.filter(
            GymSession.starts_at >= datetime.now()
        ).order_by(GymSession.starts_at).limit(5).all()

        sessions = []

        for session in upcoming_sessions:

            registered = db.session.execute(
    text("""
        SELECT COUNT(*)
        FROM registrations
        WHERE session_id = :session_id
                AND status = 'registered'
            """),
             {"session_id": session.id}
        ).scalar()

            sessions.append({
                "title": session.title,
                "starts_at": session.starts_at,
                "capacity": session.capacity,
                "registered": registered,
                "percentage": min(
                    round(registered / session.capacity * 100), 100
                ) if session.capacity > 0 else 0
            })

        equipment = Equipment.query.order_by(
            Equipment.name
        ).limit(5).all()

        return render_template(
            "staff_dashboard.html",
            total_customers=total_customers,
            total_sessions=total_sessions,
            total_teams=total_teams,
            pending_requests=pending_requests,
            sessions=sessions,
            equipment=equipment
        )

        # CUSTOMER DASHBOARD

    my_sessions = Registration.query.join(
        GymSession,
        Registration.session_id == GymSession.id
    ).filter(
        Registration.user_id == current_user.id,
        Registration.status == "registered",
        GymSession.starts_at >= datetime.now()
    ).count()

    my_teams = Team.query.filter(
        db.or_(
            Team.captain_id == current_user.id,
            Team.id.in_(
                db.session.query(TeamMembership.team_id)
                .filter(
                    TeamMembership.user_id == current_user.id
                )
            )
        )
    ).count()

    my_gear = EquipmentCheckout.query.filter(
        EquipmentCheckout.user_id == current_user.id,
        EquipmentCheckout.status.in_(
            ["requested", "checked_out"]
        )
    ).count()

    upcoming_sessions = GymSession.query.filter(
        GymSession.starts_at >= datetime.now()
    ).order_by(
        GymSession.starts_at.asc()
    ).all()

    sessions = []

    for session in upcoming_sessions:

        registered = Registration.query.filter_by(
            session_id=session.id,
            status="registered"
        ).count()

        already_registered = Registration.query.filter_by(
            session_id=session.id,
            user_id=current_user.id,
            status="registered"
        ).first() is not None

        sessions.append({
            "id": session.id,
            "title": session.title,
            "starts_at": session.starts_at,
            "capacity": session.capacity,
            "registered": registered,
            "available": max(session.capacity - registered, 0),
            "already_registered": already_registered
        })

    return render_template(
        "dashboard.html",
        my_sessions=my_sessions,
        my_teams=my_teams,
        my_gear=my_gear,
        sessions=sessions
    )

@app.route("/staff/gym-sessions")
@login_required
def gym_sessions():
    if current_user.role != "staff":
        abort(403)

    sessions = GymSession.query.order_by(
        GymSession.starts_at.asc()
    ).all()

    session_data = []

    for session in sessions:

        # Handwritten SQL - Count session registrations
        registered = db.session.execute(
            text("""
                SELECT COUNT(*)
                FROM registrations
                WHERE session_id = :session_id
                AND status = 'registered'
            """),
            {"session_id": session.id}
        ).scalar()

        session_data.append({
            "id": session.id,
            "title": session.title,
            "starts_at": session.starts_at,
            "capacity": session.capacity,
            "registered": registered,
            "percentage": min(
                round(registered / session.capacity * 100), 100
            ) if session.capacity > 0 else 0,
            "upcoming": session.starts_at >= datetime.now()
        })

    return render_template(
        "gym_sessions.html",
        sessions=session_data,
        total_sessions=len(session_data),
        upcoming_sessions=sum(
            1 for s in session_data if s["upcoming"]
        ),
        total_registrations=sum(
            s["registered"] for s in session_data
        )
    )
@app.route("/staff/gym-sessions/create", methods=["POST"])
@login_required
def create_gym_session():
    if current_user.role != "staff":
        abort(403)

    title = request.form.get("title", "").strip()

    try:
        starts_at = datetime.fromisoformat(
            request.form.get("starts_at", "")
        )
        capacity = int(request.form.get("capacity", ""))
    except ValueError:
        flash("Please enter a valid date and capacity.")
        return redirect(url_for("gym_sessions"))

    if not title or capacity < 1:
        flash("Please complete all fields correctly.")
        return redirect(url_for("gym_sessions"))

    session = GymSession(
        title=title,
        starts_at=starts_at,
        capacity=capacity,
        created_by=current_user.id
    )

    db.session.add(session)
    db.session.commit()

    flash("Gym session created successfully.")

    return redirect(url_for("gym_sessions"))

@app.route("/staff/gym-sessions/<int:session_id>/edit",
           methods=["POST"])
@login_required
def edit_gym_session(session_id):
    if current_user.role != "staff":
        abort(403)

    session = GymSession.query.get_or_404(session_id)

    title = request.form.get("title", "").strip()

    try:
        starts_at = datetime.fromisoformat(
            request.form.get("starts_at", "")
        )
        capacity = int(request.form.get("capacity", ""))
    except ValueError:
        flash("Invalid date or capacity.")
        return redirect(url_for("gym_sessions"))

    registered = Registration.query.filter_by(
        session_id=session.id,
        status="registered"
    ).count()

    if not title or capacity < 1 or capacity < registered:
        flash("Invalid title or session capacity.")
        return redirect(url_for("gym_sessions"))

    session.title = title
    session.starts_at = starts_at
    session.capacity = capacity

    db.session.commit()

    flash("Gym session updated successfully.")

    return redirect(url_for("gym_sessions"))

@app.route("/staff/gym-sessions/<int:session_id>/delete",
           methods=["POST"])
@login_required
def delete_gym_session(session_id):
    if current_user.role != "staff":
        abort(403)

    session = GymSession.query.get_or_404(session_id)

    if Registration.query.filter_by(
        session_id=session.id
    ).first():
        flash("Cannot delete a session with registration records.")
        return redirect(url_for("gym_sessions"))

    db.session.delete(session)
    db.session.commit()

    flash("Gym session deleted successfully.")

    return redirect(url_for("gym_sessions"))

@app.route("/staff/registrations")
@login_required
def registrations():
    if current_user.role != "staff":
        abort(403)

    records = db.session.query(
        Registration, User, GymSession
    ).join(
        User, Registration.user_id == User.id
    ).join(
        GymSession, Registration.session_id == GymSession.id
    ).order_by(
        Registration.id.desc()
    ).all()

    customers = User.query.filter_by(
        role="customer"
    ).order_by(User.name).all()

    sessions = GymSession.query.filter(
        GymSession.starts_at >= datetime.now()
    ).order_by(GymSession.starts_at).all()

    # Handwritten SQL - Registration statistics

    total_registrations = db.session.execute(
        text("SELECT COUNT(*) FROM registrations")
    ).scalar()

    active_registrations = db.session.execute(
        text("""
            SELECT COUNT(*)
            FROM registrations
            WHERE status = 'registered'
        """)
    ).scalar()

    cancelled_registrations = db.session.execute(
        text("""
            SELECT COUNT(*)
            FROM registrations
            WHERE status = 'cancelled'
        """)
    ).scalar()

    return render_template(
        "registrations.html",
        records=records,
        customers=customers,
        sessions=sessions,
        total_registrations=total_registrations,
        active_registrations=active_registrations,
        cancelled_registrations=cancelled_registrations
    )

@app.route("/staff/registrations/create", methods=["POST"])
@login_required
def create_registration():
    if current_user.role != "staff":
        abort(403)

    user_id = request.form.get("user_id", type=int)
    session_id = request.form.get("session_id", type=int)

    customer = User.query.filter_by(
        id=user_id,
        role="customer"
    ).first()

    session = db.session.get(GymSession, session_id) if session_id else None

    if not customer or not session:
        flash("Please select a valid customer and session.")
        return redirect(url_for("registrations"))

    if session.starts_at < datetime.now():
        flash("Cannot register for a past session.")
        return redirect(url_for("registrations"))

    # Handwritten SQL - Check existing registration
    existing = db.session.execute(
        text("""
            SELECT id, status
            FROM registrations
            WHERE user_id = :user_id
            AND session_id = :session_id
        """),
        {"user_id": user_id, "session_id": session_id}
    ).mappings().first()

    if existing and existing["status"] == "registered":
        flash("This customer is already registered.")
        return redirect(url_for("registrations"))

    # Handwritten SQL - Check session capacity
    registered_count = db.session.execute(
        text("""
            SELECT COUNT(*)
            FROM registrations
            WHERE session_id = :session_id
            AND status = 'registered'
        """),
        {"session_id": session_id}
    ).scalar()

    if registered_count >= session.capacity:
        flash("This gym session is full.")
        return redirect(url_for("registrations"))

    # Handwritten SQL - Insert or restore registration
    db.session.execute(
        text("""
            INSERT INTO registrations (
                user_id,
                session_id,
                status
            )
            VALUES (
                :user_id,
                :session_id,
                'registered'
            )
            ON CONFLICT(user_id, session_id)
            DO UPDATE SET status = 'registered'
        """),
        {"user_id": user_id, "session_id": session_id}
    )

    db.session.commit()

    flash("Customer registered successfully.")

    return redirect(url_for("registrations"))

@app.route("/staff/registrations/<int:registration_id>/status",
           methods=["POST"])
@login_required
def update_registration_status(registration_id):
    if current_user.role != "staff":
        abort(403)

    registration = Registration.query.get_or_404(
        registration_id
    )

    new_status = request.form.get("status")

    if new_status not in ["registered", "cancelled"]:
        flash("Invalid registration status.")
        return redirect(url_for("registrations"))

    if registration.status == new_status:
        return redirect(url_for("registrations"))

    if new_status == "registered":

        session = db.session.get(
            GymSession, registration.session_id
        )

        if not session or session.starts_at < datetime.now():
            flash("Cannot restore a registration for a past session.")
            return redirect(url_for("registrations"))

        # Handwritten SQL - Check session capacity
        registered_count = db.session.execute(
            text("""
                SELECT COUNT(*)
                FROM registrations
                WHERE session_id = :session_id
                AND status = 'registered'
            """),
            {"session_id": session.id}
        ).scalar()

        if registered_count >= session.capacity:
            flash("Cannot restore registration. Session is full.")
            return redirect(url_for("registrations"))

    # Handwritten SQL - Update registration status
    db.session.execute(
        text("""
            UPDATE registrations
            SET status = :status
            WHERE id = :registration_id
        """),
        {
            "status": new_status,
            "registration_id": registration_id
        }
    )

    db.session.commit()

    flash("Registration updated successfully.")

    return redirect(url_for("registrations"))


# ==========================================
# TEAMS MANAGEMENT
# ==========================================

@app.route("/staff/teams")
@login_required
def teams():
    if current_user.role != "staff":
        abort(403)

    all_teams = Team.query.order_by(Team.name).all()

    customers = User.query.filter_by(
        role="customer"
    ).order_by(User.name).all()

    team_data = []

    for team in all_teams:

        captain = db.session.get(User, team.captain_id)

        members = User.query.join(
            TeamMembership,
            TeamMembership.user_id == User.id
        ).filter(
            TeamMembership.team_id == team.id
        ).order_by(User.name).all()

        member_ids = {member.id for member in members}

        if captain and captain.id not in member_ids:
            members.insert(0, captain)
            member_ids.add(captain.id)

        team_data.append({
            "id": team.id,
            "name": team.name,
            "description": team.description or "",
            "captain_id": team.captain_id,
            "captain": captain.name if captain else "Unknown",
            "max_players": team.max_players,
            "recruiting": team.recruiting,
            "members": members,
            "member_count": len(members),
            "available_customers": [
                customer for customer in customers
                if customer.id not in member_ids
            ],
            "percentage": min(
                round(len(members) / team.max_players * 100), 100
            ) if team.max_players > 0 else 0
        })

    return render_template(
        "teams.html",
        teams=team_data,
        customers=customers,
        total_teams=len(team_data),
        total_players=sum(
            team["member_count"] for team in team_data
        ),
        recruiting_teams=sum(
            1 for team in team_data if team["recruiting"]
        )
    )


# CREATE TEAM
@app.route("/staff/teams/create", methods=["POST"])
@login_required
def create_team():
    if current_user.role != "staff":
        abort(403)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    captain_id = request.form.get("captain_id", type=int)
    max_players = request.form.get("max_players", type=int)
    recruiting = request.form.get("recruiting") == "on"

    captain = User.query.filter_by(
        id=captain_id,
        role="customer"
    ).first()

    if (
        not name or len(name) > 100
        or len(description) > 255
        or not captain
        or not max_players
        or max_players < 1
    ):
        flash("Please enter valid team details.")
        return redirect(url_for("teams"))

    if Team.query.filter_by(name=name).first():
        flash("A team with this name already exists.")
        return redirect(url_for("teams"))

    team = Team(
        name=name,
        description=description,
        captain_id=captain_id,
        max_players=max_players,
        recruiting=recruiting
    )

    db.session.add(team)
    db.session.flush()

    membership = TeamMembership(
        team_id=team.id,
        user_id=captain_id
    )

    db.session.add(membership)
    db.session.commit()

    flash("Team created successfully.")

    return redirect(url_for("teams"))


# EDIT TEAM
@app.route("/staff/teams/<int:team_id>/edit", methods=["POST"])
@login_required
def edit_team(team_id):
    if current_user.role != "staff":
        abort(403)

    team = Team.query.get_or_404(team_id)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    captain_id = request.form.get("captain_id", type=int)
    max_players = request.form.get("max_players", type=int)

    captain = User.query.filter_by(
        id=captain_id,
        role="customer"
    ).first()

    existing = Team.query.filter(
        Team.name == name,
        Team.id != team_id
    ).first()

    if existing:
        flash("A team with this name already exists.")
        return redirect(url_for("teams"))

    member_ids = {
        member.user_id
        for member in TeamMembership.query.filter_by(
            team_id=team_id
        ).all()
    }

    member_ids.add(team.captain_id)

    if captain:
        member_ids.add(captain.id)

    if (
        not name or len(name) > 100
        or len(description) > 255
        or not captain
        or not max_players
        or max_players < len(member_ids)
    ):
        flash("Invalid details or insufficient roster capacity.")
        return redirect(url_for("teams"))

    for user_id in member_ids:

        membership = TeamMembership.query.filter_by(
            team_id=team_id,
            user_id=user_id
        ).first()

        if not membership:
            db.session.add(TeamMembership(
                team_id=team_id,
                user_id=user_id
            ))

    team.name = name
    team.description = description
    team.captain_id = captain_id
    team.max_players = max_players
    team.recruiting = request.form.get("recruiting") == "on"

    db.session.commit()

    flash("Team updated successfully.")

    return redirect(url_for("teams"))


# ADD PLAYER
@app.route("/staff/teams/<int:team_id>/add-player",
           methods=["POST"])
@login_required
def add_team_player(team_id):
    if current_user.role != "staff":
        abort(403)

    team = Team.query.get_or_404(team_id)

    user_id = request.form.get("user_id", type=int)

    customer = User.query.filter_by(
        id=user_id,
        role="customer"
    ).first()

    if not customer:
        flash("Please select a valid customer.")
        return redirect(url_for("teams"))

    member_ids = {
        member.user_id
        for member in TeamMembership.query.filter_by(
            team_id=team_id
        ).all()
    }

    member_ids.add(team.captain_id)

    if user_id in member_ids:
        flash("This customer is already on the team.")
        return redirect(url_for("teams"))

    if len(member_ids) >= team.max_players:
        flash("This team's roster is full.")
        return redirect(url_for("teams"))

    membership = TeamMembership(
        team_id=team_id,
        user_id=user_id
    )

    db.session.add(membership)

    join_request = TeamRequest.query.filter_by(
        team_id=team_id,
        user_id=user_id
    ).first()

    if join_request:
        join_request.status = "approved"

    db.session.commit()

    flash("Player added successfully.")

    return redirect(url_for("teams"))


# REMOVE PLAYER
@app.route("/staff/teams/<int:team_id>/remove-player/<int:user_id>",
           methods=["POST"])
@login_required
def remove_team_player(team_id, user_id):
    if current_user.role != "staff":
        abort(403)

    team = Team.query.get_or_404(team_id)

    if team.captain_id == user_id:
        flash("Assign another captain before removing this player.")
        return redirect(url_for("teams"))

    membership = TeamMembership.query.filter_by(
        team_id=team_id,
        user_id=user_id
    ).first_or_404()

    db.session.delete(membership)

    join_request = TeamRequest.query.filter_by(
        team_id=team_id,
        user_id=user_id
    ).first()

    if join_request:
        join_request.status = "declined"

    db.session.commit()

    flash("Player removed successfully.")

    return redirect(url_for("teams"))


# DELETE TEAM
@app.route("/staff/teams/<int:team_id>/delete",
           methods=["POST"])
@login_required
def delete_team(team_id):
    if current_user.role != "staff":
        abort(403)

    team = Team.query.get_or_404(team_id)

    if LeagueTeam.query.filter_by(team_id=team_id).first():
        flash("Remove this team from its leagues before deleting it.")
        return redirect(url_for("teams"))

    TeamMembership.query.filter_by(
        team_id=team_id
    ).delete()

    TeamRequest.query.filter_by(
        team_id=team_id
    ).delete()

    db.session.delete(team)
    db.session.commit()

    flash("Team deleted successfully.")

    return redirect(url_for("teams"))

# LEAGUES MANAGEMENT

@app.route("/staff/leagues")
@login_required
def leagues():
    if current_user.role != "staff":
        abort(403)

    all_leagues = League.query.order_by(
        League.id.desc()
    ).all()

    all_teams = Team.query.order_by(Team.name).all()

    league_data = []
    participating_ids = set()

    for league in all_leagues:

        enrolled_teams = Team.query.join(
            LeagueTeam,
            LeagueTeam.team_id == Team.id
        ).filter(
            LeagueTeam.league_id == league.id
        ).order_by(Team.name).all()

        enrolled_ids = {
            team.id for team in enrolled_teams
        }

        participating_ids.update(enrolled_ids)

        league_data.append({
            "id": league.id,
            "name": league.name,
            "season": league.season,
            "teams": enrolled_teams,
            "team_count": len(enrolled_teams),
            "available_teams": [
                team for team in all_teams
                if team.id not in enrolled_ids
            ]
        })

    return render_template(
        "leagues.html",
        leagues=league_data,
        total_leagues=len(all_leagues),
        participating_teams=len(participating_ids),
        total_enrollments=LeagueTeam.query.count()
    )



# CREATE LEAGUE


@app.route("/staff/leagues/create", methods=["POST"])
@login_required
def create_league():
    if current_user.role != "staff":
        abort(403)

    name = request.form.get("name", "").strip()
    season = request.form.get("season", "").strip()

    if (
        not name or not season
        or len(name) > 120
        or len(season) > 80
    ):
        flash("Please enter valid league details.")
        return redirect(url_for("leagues"))

    existing = League.query.filter_by(
        name=name,
        season=season
    ).first()

    if existing:
        flash("This league already exists for that season.")
        return redirect(url_for("leagues"))

    league = League(
        name=name,
        season=season
    )

    db.session.add(league)
    db.session.commit()

    flash("League created successfully.")

    return redirect(url_for("leagues"))



# EDIT LEAGUE


@app.route("/staff/leagues/<int:league_id>/edit",
           methods=["POST"])
@login_required
def edit_league(league_id):
    if current_user.role != "staff":
        abort(403)

    league = League.query.get_or_404(league_id)

    name = request.form.get("name", "").strip()
    season = request.form.get("season", "").strip()

    if (
        not name or not season
        or len(name) > 120
        or len(season) > 80
    ):
        flash("Please enter valid league details.")
        return redirect(url_for("leagues"))

    existing = League.query.filter(
        League.name == name,
        League.season == season,
        League.id != league_id
    ).first()

    if existing:
        flash("This league already exists for that season.")
        return redirect(url_for("leagues"))

    league.name = name
    league.season = season

    db.session.commit()

    flash("League updated successfully.")

    return redirect(url_for("leagues"))


# ADD TEAM TO LEAGUE


@app.route("/staff/leagues/<int:league_id>/add-team",
           methods=["POST"])
@login_required
def add_league_team(league_id):
    if current_user.role != "staff":
        abort(403)

    league = League.query.get_or_404(league_id)

    team_id = request.form.get("team_id", type=int)

    team = db.session.get(Team, team_id) if team_id else None

    if not team:
        flash("Please select a valid team.")
        return redirect(url_for("leagues"))

    existing = LeagueTeam.query.filter_by(
        league_id=league_id,
        team_id=team_id
    ).first()

    if existing:
        flash("This team is already enrolled in the league.")
        return redirect(url_for("leagues"))

    enrollment = LeagueTeam(
        league_id=league_id,
        team_id=team_id
    )

    db.session.add(enrollment)
    db.session.commit()

    flash(f"{team.name} added to {league.name}.")

    return redirect(url_for("leagues"))



# REMOVE TEAM FROM LEAGUE


@app.route(
    "/staff/leagues/<int:league_id>/remove-team/<int:team_id>",
    methods=["POST"]
)
@login_required
def remove_league_team(league_id, team_id):
    if current_user.role != "staff":
        abort(403)

    enrollment = LeagueTeam.query.filter_by(
        league_id=league_id,
        team_id=team_id
    ).first_or_404()

    db.session.delete(enrollment)
    db.session.commit()

    flash("Team removed from league successfully.")

    return redirect(url_for("leagues"))


# DELETE LEAGUE


@app.route("/staff/leagues/<int:league_id>/delete",
           methods=["POST"])
@login_required
def delete_league(league_id):
    if current_user.role != "staff":
        abort(403)

    league = League.query.get_or_404(league_id)

    LeagueTeam.query.filter_by(
        league_id=league_id
    ).delete()

    db.session.delete(league)
    db.session.commit()

    flash("League deleted successfully.")

    return redirect(url_for("leagues"))

# ==========================================
# INVENTORY MANAGEMENT
# ==========================================

@app.route("/staff/inventory")
@login_required
def inventory():

    if current_user.role != "staff":
        abort(403)

    equipment = Equipment.query.order_by(
        Equipment.name
    ).all()

    total_items = sum(
        item.total_quantity for item in equipment
    )

    available_items = sum(
        item.available_quantity for item in equipment
    )

    damaged_items = sum(
        item.damaged_quantity for item in equipment
    )

    checked_out_items = sum(
        checkout.quantity
        for checkout in EquipmentCheckout.query.filter_by(
            status="checked_out"
        ).all()
    )

    return render_template(
        "inventory.html",
        equipment=equipment,
        total_items=total_items,
        available_items=available_items,
        damaged_items=damaged_items,
        checked_out_items=checked_out_items
    )


# CREATE EQUIPMENT

@app.route("/staff/inventory/create", methods=["POST"])
@login_required
def create_equipment():

    if current_user.role != "staff":
        abort(403)

    name = request.form.get("name", "").strip()

    quantity = request.form.get(
        "total_quantity", type=int
    )

    damaged = request.form.get(
        "damaged_quantity", default=0, type=int
    )

    if (
        not name
        or quantity is None
        or quantity < 1
        or damaged < 0
        or damaged > quantity
    ):
        flash("Please enter valid equipment details.")
        return redirect(url_for("inventory"))

    existing = Equipment.query.filter_by(
        name=name
    ).first()

    if existing:
        flash("Equipment with this name already exists.")
        return redirect(url_for("inventory"))

    item = Equipment(
        name=name,
        total_quantity=quantity,
        available_quantity=quantity - damaged,
        damaged_quantity=damaged
    )

    db.session.add(item)
    db.session.commit()

    flash("Equipment added successfully.")

    return redirect(url_for("inventory"))


# EDIT EQUIPMENT

@app.route(
    "/staff/inventory/<int:equipment_id>/edit",
    methods=["POST"]
)
@login_required
def edit_equipment(equipment_id):

    if current_user.role != "staff":
        abort(403)

    item = Equipment.query.get_or_404(equipment_id)

    name = request.form.get("name", "").strip()

    quantity = request.form.get(
        "total_quantity", type=int
    )

    damaged = request.form.get(
        "damaged_quantity", default=0, type=int
    )

    checked_out = sum(
        checkout.quantity
        for checkout in EquipmentCheckout.query.filter_by(
            equipment_id=item.id,
            status="checked_out"
        ).all()
    )

    if (
        not name
        or quantity is None
        or quantity < 1
        or damaged < 0
        or quantity < damaged + checked_out
    ):
        flash(
            "Total quantity cannot be less than "
            "damaged and checked-out equipment combined."
        )
        return redirect(url_for("inventory"))

    existing = Equipment.query.filter(
        Equipment.name == name,
        Equipment.id != item.id
    ).first()

    if existing:
        flash("Equipment with this name already exists.")
        return redirect(url_for("inventory"))

    item.name = name
    item.total_quantity = quantity
    item.damaged_quantity = damaged

    item.available_quantity = (
        quantity - damaged - checked_out
    )

    db.session.commit()

    flash("Equipment updated successfully.")

    return redirect(url_for("inventory"))


# DELETE EQUIPMENT

@app.route(
    "/staff/inventory/<int:equipment_id>/delete",
    methods=["POST"]
)
@login_required
def delete_equipment(equipment_id):

    if current_user.role != "staff":
        abort(403)

    item = Equipment.query.get_or_404(equipment_id)

    existing_checkouts = EquipmentCheckout.query.filter_by(
        equipment_id=item.id
    ).first()

    if existing_checkouts:
        flash(
            "Equipment with checkout history "
            "cannot be deleted."
        )
        return redirect(url_for("inventory"))

    db.session.delete(item)
    db.session.commit()

    flash("Equipment deleted successfully.")

    return redirect(url_for("inventory"))

# EQUIPMENT CHECKOUT MANAGEMENT

@app.route("/staff/checkouts")
@login_required
def checkouts():
    if current_user.role != "staff":
        abort(403)

    records = (
        db.session.query(EquipmentCheckout, User, Equipment)
        .join(User, EquipmentCheckout.user_id == User.id)
        .join(Equipment, EquipmentCheckout.equipment_id == Equipment.id)
        .order_by(EquipmentCheckout.id.desc())
        .all()
    )

    pending_records = [
        record for record in records
        if record[0].status == "requested"
    ]

    customers = User.query.filter_by(
        role="customer"
    ).order_by(User.name).all()

    equipment = Equipment.query.order_by(
        Equipment.name
    ).all()

    pending_count = EquipmentCheckout.query.filter_by(
        status="requested"
    ).count()

    active_count = EquipmentCheckout.query.filter_by(
        status="checked_out"
    ).count()

    returned_count = EquipmentCheckout.query.filter_by(
        status="returned"
    ).count()

    total_items = sum(
        item.total_quantity for item in equipment
    )

    available_items = sum(
        item.available_quantity for item in equipment
    )

    damaged_items = sum(
        item.damaged_quantity for item in equipment
    )

    checked_out_items = sum(
        record[0].quantity for record in records
        if record[0].status == "checked_out"
    )

    utilization = (
        round((checked_out_items / total_items) * 100)
        if total_items > 0 else 0
    )

    return render_template(
        "checkouts.html",
        records=records,
        pending_records=pending_records,
        customers=customers,
        equipment=equipment,
        pending_count=pending_count,
        active_count=active_count,
        returned_count=returned_count,
        total_items=total_items,
        available_items=available_items,
        damaged_items=damaged_items,
        checked_out_items=checked_out_items,
        utilization=utilization
    )

@app.route("/staff/checkouts/create", methods=["POST"])
@login_required
def create_checkout():
    if current_user.role != "staff":
        abort(403)

    user_id = request.form.get("user_id", type=int)
    equipment_id = request.form.get("equipment_id", type=int)
    quantity = request.form.get("quantity", type=int)

    customer = User.query.filter_by(
        id=user_id,
        role="customer"
    ).first()

    if not customer:
        flash("Please select a valid customer.")
        return redirect(url_for("checkouts"))

    item = db.session.get(Equipment, equipment_id) if equipment_id else None

    if not item:
        flash("Please select valid equipment.")
        return redirect(url_for("checkouts"))

    if quantity is None or quantity < 1:
        flash("Please enter a valid quantity.")
        return redirect(url_for("checkouts"))

    updated = Equipment.query.filter(
        Equipment.id == equipment_id,
        Equipment.available_quantity >= quantity
    ).update({
        Equipment.available_quantity:
            Equipment.available_quantity - quantity
    }, synchronize_session=False)

    if updated != 1:
        db.session.rollback()
        flash("Not enough equipment available.")
        return redirect(url_for("checkouts"))

    checkout = EquipmentCheckout(
        equipment_id=equipment_id,
        user_id=user_id,
        staff_id=current_user.id,
        quantity=quantity,
        status="checked_out"
    )

    db.session.add(checkout)
    db.session.commit()

    flash("Equipment issued successfully.")

    return redirect(url_for("checkouts"))

@app.route(
    "/staff/checkouts/<int:checkout_id>/approve",
    methods=["POST"]
)
@login_required
def approve_checkout(checkout_id):
    if current_user.role != "staff":
        abort(403)

    checkout = EquipmentCheckout.query.get_or_404(checkout_id)

    if checkout.status != "requested":
        flash("This request has already been processed.")
        return redirect(url_for("checkouts"))

    if checkout.quantity < 1:
        flash("Invalid equipment quantity.")
        return redirect(url_for("checkouts"))

    # Handwritten SQL - Approve checkout
    updated = db.session.execute(
        text("""
            UPDATE equipment_checkouts
            SET status = 'checked_out',
                staff_id = :staff_id
            WHERE id = :checkout_id
            AND status = 'requested'
        """),
        {
            "staff_id": current_user.id,
            "checkout_id": checkout_id
        }
    ).rowcount

    if updated != 1:
        db.session.rollback()
        flash("This request has already been processed.")
        return redirect(url_for("checkouts"))

    # Handwritten SQL - Update inventory
    stock_updated = db.session.execute(
        text("""
            UPDATE equipment
            SET available_quantity = available_quantity - :quantity
            WHERE id = :equipment_id
            AND available_quantity >= :quantity
        """),
        {
            "quantity": checkout.quantity,
            "equipment_id": checkout.equipment_id
        }
    ).rowcount

    if stock_updated != 1:
        db.session.rollback()
        flash("Not enough equipment available.")
        return redirect(url_for("checkouts"))

    db.session.commit()

    flash("Equipment request approved.")

    return redirect(url_for("checkouts"))

@app.route(
    "/staff/checkouts/<int:checkout_id>/cancel",
    methods=["POST"]
)
@login_required
def cancel_checkout(checkout_id):
    if current_user.role != "staff":
        abort(403)

    EquipmentCheckout.query.get_or_404(checkout_id)

    updated = EquipmentCheckout.query.filter_by(
        id=checkout_id,
        status="requested"
    ).update({
        EquipmentCheckout.status: "cancelled",
        EquipmentCheckout.staff_id: current_user.id
    }, synchronize_session=False)

    if updated != 1:
        db.session.rollback()
        flash("Only pending requests can be cancelled.")
        return redirect(url_for("checkouts"))

    db.session.commit()

    flash("Equipment request declined.")

    return redirect(url_for("checkouts"))

@app.route(
    "/staff/checkouts/<int:checkout_id>/return",
    methods=["POST"]
)
@login_required
def return_checkout(checkout_id):
    if current_user.role != "staff":
        abort(403)

    checkout = EquipmentCheckout.query.get_or_404(checkout_id)

    if checkout.status != "checked_out":
        flash("This equipment is not currently checked out.")
        return redirect(url_for("checkouts"))

    damaged_quantity = request.form.get(
        "damaged_quantity", "0"
    )

    try:
        damaged_quantity = int(damaged_quantity)
    except (ValueError, TypeError):
        flash("Invalid damaged quantity.")
        return redirect(url_for("checkouts"))

    if (
        checkout.quantity < 1
        or damaged_quantity < 0
        or damaged_quantity > checkout.quantity
    ):
        flash("Invalid return quantity.")
        return redirect(url_for("checkouts"))

    good_quantity = checkout.quantity - damaged_quantity

    # Handwritten SQL - Mark equipment as returned
    updated = db.session.execute(
        text("""
            UPDATE equipment_checkouts
            SET status = 'returned'
            WHERE id = :checkout_id
            AND status = 'checked_out'
        """),
        {"checkout_id": checkout_id}
    ).rowcount

    if updated != 1:
        db.session.rollback()
        flash("This checkout has already been processed.")
        return redirect(url_for("checkouts"))

    # Handwritten SQL - Restore inventory
    stock_updated = db.session.execute(
        text("""
            UPDATE equipment
            SET available_quantity =
                available_quantity + :good_quantity,
                damaged_quantity =
                damaged_quantity + :damaged_quantity
            WHERE id = :equipment_id
            AND available_quantity
                + damaged_quantity
                + :returned_quantity <= total_quantity
        """),
        {
            "good_quantity": good_quantity,
            "damaged_quantity": damaged_quantity,
            "equipment_id": checkout.equipment_id,
            "returned_quantity": checkout.quantity
        }
    ).rowcount

    if stock_updated != 1:
        db.session.rollback()
        flash("Inventory quantities are inconsistent. Check inventory first.")
        return redirect(url_for("checkouts"))

    db.session.commit()

    flash("Equipment returned successfully.")

    return redirect(url_for("checkouts"))
# =========================================
# CUSTOMER MANAGEMENT
# =========================================

@app.route("/staff/customers")
@login_required
def customers():
    if current_user.role != "staff":
        abort(403)

    all_customers = User.query.filter_by(
        role="customer"
    ).order_by(User.name).all()

    customer_data = []

    registered_players = 0
    team_players = 0
    active_borrowers = 0

    for customer in all_customers:

        # Gym registration history

        registrations = (
            db.session.query(Registration, GymSession)
            .join(
                GymSession,
                Registration.session_id == GymSession.id
            )
            .filter(
                Registration.user_id == customer.id
            )
            .order_by(GymSession.starts_at.desc())
            .all()
        )

        active_registrations = sum(
            1 for registration, session in registrations
            if registration.status == "registered"
        )

        # Team memberships

        teams = Team.query.filter(
            db.or_(
                Team.captain_id == customer.id,
                Team.id.in_(
                    db.session.query(TeamMembership.team_id)
                    .filter(
                        TeamMembership.user_id == customer.id
                    )
                )
            )
        ).order_by(Team.name).all()

        # Equipment checkout history

        checkouts = (
            db.session.query(EquipmentCheckout, Equipment)
            .join(
                Equipment,
                EquipmentCheckout.equipment_id == Equipment.id
            )
            .filter(
                EquipmentCheckout.user_id == customer.id
            )
            .order_by(EquipmentCheckout.id.desc())
            .all()
        )

        active_loans = sum(
            1 for checkout, item in checkouts
            if checkout.status == "checked_out"
        )

        # Community participation statistics

        if active_registrations > 0:
            registered_players += 1

        if len(teams) > 0:
            team_players += 1

        if active_loans > 0:
            active_borrowers += 1

        # Generate customer initials

        initials = "".join(
            word[0].upper()
            for word in customer.name.split()[:2]
            if word
        )

        # Customer profile

        customer_data.append({
            "id": customer.id,
            "name": customer.name,
            "email": customer.email,
            "initials": initials or "U",
            "role": customer.role,
            "registrations": registrations,
            "registration_count": len(registrations),
            "active_registrations": active_registrations,
            "teams": teams,
            "team_count": len(teams),
            "checkouts": checkouts,
            "checkout_count": len(checkouts),
            "active_loans": active_loans
        })

    total_customers = len(customer_data)

    # Participation percentages

    registration_percentage = (
        round(registered_players / total_customers * 100)
        if total_customers else 0
    )

    team_percentage = (
        round(team_players / total_customers * 100)
        if total_customers else 0
    )

    borrower_percentage = (
        round(active_borrowers / total_customers * 100)
        if total_customers else 0
    )

    return render_template(
        "customers.html",
        customers=customer_data,
        total_customers=total_customers,
        registered_players=registered_players,
        team_players=team_players,
        active_borrowers=active_borrowers,
        registration_percentage=registration_percentage,
        team_percentage=team_percentage,
        borrower_percentage=borrower_percentage
    )

@app.route(
    "/staff/customers/<int:customer_id>/edit",
    methods=["POST"]
)
@login_required
def edit_customer(customer_id):

    if current_user.role != "staff":
        abort(403)

    customer = User.query.filter_by(
        id=customer_id,
        role="customer"
    ).first_or_404()

    name = request.form.get("name", "").strip()

    email = request.form.get(
        "email", ""
    ).strip().lower()

    # Validate customer information

    if not name or not email:

        flash("Name and email are required.")

        return redirect(url_for("customers"))

    if len(name) > 100 or len(email) > 190:

        flash("Name or email is too long.")

        return redirect(url_for("customers"))

    email_parts = email.split("@")

    if (
        len(email_parts) != 2
        or not email_parts[0]
        or "." not in email_parts[1]
        or any(char.isspace() for char in email)
    ):

        flash("Please enter a valid email address.")

        return redirect(url_for("customers"))

    # Prevent duplicate email addresses

    existing_user = User.query.filter(
        db.func.lower(User.email) == email,
        User.id != customer.id
    ).first()

    if existing_user:

        flash("This email address is already in use.")

        return redirect(url_for("customers"))

    # Save changes

    customer.name = name
    customer.email = email

    try:

        db.session.commit()

    except Exception:

        db.session.rollback()

        flash("Unable to update customer information.")

        return redirect(url_for("customers"))

    flash("Customer information updated successfully.")

    return redirect(url_for("customers"))


# REPORTS & ANALYTICS

@app.route("/staff/reports")
@login_required
def reports():

    if current_user.role != "staff":
        abort(403)

    # HANDWRITTEN SQL - CUSTOMER STATISTICS

    total_customers = db.session.execute(
        text("""
            SELECT COUNT(*)
            FROM users
            WHERE role = 'customer'
        """)
    ).scalar()

    # HANDWRITTEN SQL - GYM SESSION STATISTICS

    total_sessions = db.session.execute(
        text("SELECT COUNT(*) FROM gym_sessions")
    ).scalar()

    registration_stats = db.session.execute(
        text("""
            SELECT
                COUNT(CASE WHEN status = 'registered'
                    THEN 1 END) AS active,
                COUNT(CASE WHEN status = 'cancelled'
                    THEN 1 END) AS cancelled
            FROM registrations
        """)
    ).mappings().one()

    total_registrations = registration_stats["active"]
    cancelled_registrations = registration_stats["cancelled"]

    # HANDWRITTEN SQL - TEAM AND LEAGUE STATISTICS

    total_teams = db.session.execute(
        text("SELECT COUNT(*) FROM teams")
    ).scalar()

    total_leagues = db.session.execute(
        text("SELECT COUNT(*) FROM leagues")
    ).scalar()

    # HANDWRITTEN SQL - EQUIPMENT STATISTICS

    equipment_records = Equipment.query.all()

    equipment_stats = db.session.execute(
        text("""
            SELECT
                COALESCE(SUM(total_quantity), 0) AS total,
                COALESCE(SUM(available_quantity), 0) AS available,
                COALESCE(SUM(damaged_quantity), 0) AS damaged
            FROM equipment
        """)
    ).mappings().one()

    total_equipment = equipment_stats["total"]
    available_equipment = equipment_stats["available"]
    damaged_equipment = equipment_stats["damaged"]

    # HANDWRITTEN SQL - CHECKOUT STATISTICS

    checkout_records = EquipmentCheckout.query.all()

    checkout_stats = db.session.execute(
        text("""
            SELECT
                COUNT(CASE
                    WHEN status IN ('checked_out', 'returned')
                    THEN 1 END) AS total_checkouts,

                COALESCE(SUM(CASE
                    WHEN status = 'returned'
                    THEN quantity ELSE 0 END), 0) AS returned_items,

                COALESCE(SUM(CASE
                    WHEN status = 'checked_out'
                    THEN quantity ELSE 0 END), 0) AS outstanding_items,

                COUNT(CASE
                    WHEN status = 'requested'
                    THEN 1 END) AS pending_requests

            FROM equipment_checkouts
        """)
    ).mappings().one()

    total_checkouts = checkout_stats["total_checkouts"]
    returned_items = checkout_stats["returned_items"]
    outstanding_items = checkout_stats["outstanding_items"]
    pending_requests = checkout_stats["pending_requests"]

    issued_items = returned_items + outstanding_items

    return_rate = (
        round(returned_items / issued_items * 100)
        if issued_items else 0
    )

    # CUSTOMER PARTICIPATION

    participating_ids = {
        registration.user_id
        for registration in Registration.query.filter_by(
            status="registered"
        ).all()
    }

    participating_ids.update(
        membership.user_id
        for membership in TeamMembership.query.all()
    )

    participating_ids.update(
        team.captain_id for team in Team.query.all()
    )

    participating_ids.update(
        checkout.user_id
        for checkout in checkout_records
        if checkout.status in ["checked_out", "returned"]
    )

    active_customers = User.query.filter(
        User.role == "customer",
        User.id.in_(participating_ids)
    ).count()

    participation_rate = (
        round(active_customers / total_customers * 100)
        if total_customers else 0
    )

    # MOST USED EQUIPMENT

    equipment_usage = []

    for item in equipment_records:

        count = sum(
            checkout.quantity
            for checkout in checkout_records
            if checkout.equipment_id == item.id
            and checkout.status in ["checked_out", "returned"]
        )

        if count > 0:
            equipment_usage.append((item.name, count))

    equipment_usage.sort(
        key=lambda item: item[1],
        reverse=True
    )

    equipment_usage = equipment_usage[:5]

    max_equipment_usage = max(
        (count for name, count in equipment_usage),
        default=1
    )

    # SESSION PERFORMANCE

    sessions = GymSession.query.order_by(
        GymSession.starts_at.desc()
    ).all()

    session_data = []

    day_names = [
        "Mon", "Tue", "Wed", "Thu",
        "Fri", "Sat", "Sun"
    ]

    daily_registrations = [0] * 7
    daily_sessions = [0] * 7

    for session in sessions:

        registered = Registration.query.filter_by(
            session_id=session.id,
            status="registered"
        ).count()

        percentage = (
            min(round(registered / session.capacity * 100), 100)
            if session.capacity > 0 else 0
        )

        day_index = session.starts_at.weekday()

        daily_registrations[day_index] += registered
        daily_sessions[day_index] += 1

        session_data.append({
            "name": session.title,
            "registered": registered,
            "capacity": session.capacity,
            "percentage": percentage
        })

    attendance = list(
        zip(day_names, daily_registrations)
    )

    chart_max = max(
        4,
        ((max(daily_registrations) + 3) // 4) * 4
    )

    max_daily_sessions = max(
        max(daily_sessions), 1
    )

    busiest_day = (
        day_names[daily_registrations.index(
            max(daily_registrations)
        )]
        if sum(daily_registrations) > 0 else None
    )

    return render_template(
        "reports.html",

        total_customers=total_customers,
        active_customers=active_customers,
        participation_rate=participation_rate,

        total_sessions=total_sessions,
        total_registrations=total_registrations,
        cancelled_registrations=cancelled_registrations,

        total_teams=total_teams,
        total_leagues=total_leagues,

        total_equipment=total_equipment,
        available_equipment=available_equipment,
        damaged_equipment=damaged_equipment,

        total_checkouts=total_checkouts,
        returned_items=returned_items,
        outstanding_items=outstanding_items,
        issued_items=issued_items,
        pending_requests=pending_requests,
        return_rate=return_rate,

        equipment_usage=equipment_usage,
        max_equipment_usage=max_equipment_usage,

        sessions=session_data,
        attendance=attendance,
        chart_max=chart_max,
        daily_sessions=daily_sessions,
        max_daily_sessions=max_daily_sessions,
        busiest_day=busiest_day
    )


# ==========================================
# CUSTOMER PORTAL
# ==========================================

@app.route("/customer/sessions/<int:session_id>/register",
           methods=["POST"])
@login_required
def customer_register_session(session_id):

    if current_user.role != "customer":
        abort(403)

    session = GymSession.query.get_or_404(session_id)

    if session.starts_at <= datetime.now():
        flash("This session has already started.")
        return redirect(url_for("dashboard"))

    existing = Registration.query.filter_by(
        user_id=current_user.id,
        session_id=session_id
    ).first()

    if existing and existing.status == "registered":
        flash("You are already registered.")
        return redirect(url_for("dashboard"))

    registered = Registration.query.filter_by(
        session_id=session_id,
        status="registered"
    ).count()

    if registered >= session.capacity:
        flash("This session is full.")
        return redirect(url_for("dashboard"))

    if existing:
        existing.status = "registered"

    else:
        registration = Registration(
            user_id=current_user.id,
            session_id=session_id,
            status="registered"
        )

        db.session.add(registration)

    db.session.commit()

    flash("You're in! See you on the court.")

    return redirect(url_for("dashboard"))

# ==========================================
# CUSTOMER PORTAL ROUTES
# ==========================================

def require_customer():
    if current_user.role != "customer":
        abort(403)


# CUSTOMER GYM SESSIONS

@app.route("/customer/sessions")
@login_required
def customer_sessions():
    require_customer()

    sessions = GymSession.query.filter(
        GymSession.starts_at >= datetime.now()
    ).order_by(GymSession.starts_at).all()

    records = []

    for session in sessions:
        registered = Registration.query.filter_by(
            session_id=session.id,
            status="registered"
        ).count()

        joined = Registration.query.filter_by(
            session_id=session.id,
            user_id=current_user.id,
            status="registered"
        ).first() is not None

        records.append({
            "id": session.id,
            "title": session.title,
            "starts_at": session.starts_at,
            "capacity": session.capacity,
            "registered": registered,
            "available": max(session.capacity - registered, 0),
            "already_registered": joined
        })

    return render_template(
        "customer_sessions.html",
        sessions=records
    )


# MY REGISTRATIONS

@app.route("/customer/registrations")
@login_required
def customer_registrations():
    require_customer()

    records = db.session.query(
        Registration, GymSession
    ).join(
        GymSession,
        Registration.session_id == GymSession.id
    ).filter(
        Registration.user_id == current_user.id
    ).order_by(
        GymSession.starts_at.desc()
    ).all()

    return render_template(
        "customer_registrations.html",
        records=records,
        now=datetime.now()
    )


# CANCEL REGISTRATION

@app.route(
    "/customer/registrations/<int:registration_id>/cancel",
    methods=["POST"]
)
@login_required
def customer_cancel_registration(registration_id):
    require_customer()

    registration = Registration.query.filter_by(
        id=registration_id,
        user_id=current_user.id
    ).first_or_404()

    session = db.session.get(
        GymSession, registration.session_id
    )

    if (
        registration.status != "registered"
        or not session
        or session.starts_at <= datetime.now()
    ):
        flash("This registration cannot be cancelled.")
    else:
        registration.status = "cancelled"
        db.session.commit()
        flash("Registration cancelled.")

    return redirect(url_for("customer_registrations"))


# CUSTOMER TEAMS

@app.route("/customer/teams")
@login_required
def customer_teams():
    require_customer()

    teams = Team.query.order_by(Team.name).all()
    records = []

    for team in teams:

        member_ids = {
            member.user_id
            for member in TeamMembership.query.filter_by(
                team_id=team.id
            ).all()
        }

        member_ids.add(team.captain_id)

        join_request = TeamRequest.query.filter_by(
            team_id=team.id,
            user_id=current_user.id
        ).first()

        records.append({
            "id": team.id,
            "name": team.name,
            "description": team.description,
            "recruiting": team.recruiting,
            "max_players": team.max_players,
            "member_count": len(member_ids),
            "is_member": current_user.id in member_ids,
            "is_captain": team.captain_id == current_user.id,
            "request_status": (
                join_request.status if join_request else None
            )
        })

    return render_template(
        "customer_teams.html",
        teams=records
    )


# CREATE CUSTOMER TEAM

@app.route("/customer/teams/create", methods=["POST"])
@login_required
def customer_create_team():
    require_customer()

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    max_players = request.form.get("max_players", type=int)

    if (
        not name
        or len(name) > 100
        or len(description) > 255
        or not max_players
        or max_players < 1
    ):
        flash("Please enter valid team details.")
        return redirect(url_for("customer_teams"))

    if Team.query.filter_by(name=name).first():
        flash("This team name is already taken.")
        return redirect(url_for("customer_teams"))

    team = Team(
        name=name,
        description=description,
        captain_id=current_user.id,
        max_players=max_players,
        recruiting=True
    )

    db.session.add(team)
    db.session.flush()

    db.session.add(TeamMembership(
        team_id=team.id,
        user_id=current_user.id
    ))

    db.session.commit()

    flash("Your team has been created.")

    return redirect(url_for("customer_teams"))


# REQUEST TO JOIN TEAM

@app.route(
    "/customer/teams/<int:team_id>/join",
    methods=["POST"]
)
@login_required
def customer_join_team(team_id):
    require_customer()

    team = Team.query.get_or_404(team_id)

    member_ids = {
        member.user_id
        for member in TeamMembership.query.filter_by(
            team_id=team.id
        ).all()
    }

    member_ids.add(team.captain_id)

    if current_user.id in member_ids:
        flash("You are already on this team.")

    elif not team.recruiting:
        flash("This team is not recruiting.")

    elif len(member_ids) >= team.max_players:
        flash("This team is full.")

    else:

        existing = TeamRequest.query.filter_by(
            team_id=team.id,
            user_id=current_user.id
        ).first()

        if existing and existing.status == "pending":
            flash("Your request is already pending.")

        else:
            if existing:
                existing.status = "pending"
            else:
                db.session.add(TeamRequest(
                    team_id=team.id,
                    user_id=current_user.id,
                    status="pending"
                ))

            db.session.commit()
            flash("Join request submitted.")

    return redirect(url_for("customer_teams"))


# CUSTOMER LEAGUES

@app.route("/customer/leagues")
@login_required
def customer_leagues():
    require_customer()

    leagues = League.query.order_by(
        League.id.desc()
    ).all()

    records = []

    for league in leagues:

        teams = Team.query.join(
            LeagueTeam,
            LeagueTeam.team_id == Team.id
        ).filter(
            LeagueTeam.league_id == league.id
        ).order_by(Team.name).all()

        records.append({
            "id": league.id,
            "name": league.name,
            "season": league.season,
            "teams": teams,
            "team_count": len(teams)
        })

    return render_template(
        "customer_leagues.html",
        leagues=records
    )


# CUSTOMER EQUIPMENT

@app.route("/customer/equipment")
@login_required
def customer_equipment():
    require_customer()

    equipment = Equipment.query.order_by(
        Equipment.name
    ).all()

    return render_template(
        "customer_equipment.html",
        equipment=equipment
    )


# REQUEST EQUIPMENT

@app.route(
    "/customer/equipment/<int:equipment_id>/request",
    methods=["POST"]
)
@login_required
def customer_request_equipment(equipment_id):
    require_customer()

    item = Equipment.query.get_or_404(equipment_id)
    quantity = request.form.get("quantity", type=int)

    if (
        not quantity
        or quantity < 1
        or quantity > item.available_quantity
    ):
        flash("Please select a valid quantity.")
        return redirect(url_for("customer_equipment"))

    existing = EquipmentCheckout.query.filter_by(
        equipment_id=item.id,
        user_id=current_user.id,
        status="requested"
    ).first()

    if existing:
        flash("You already have a pending request for this item.")
        return redirect(url_for("customer_equipment"))

    checkout = EquipmentCheckout(
        equipment_id=item.id,
        user_id=current_user.id,
        quantity=quantity,
        status="requested"
    )

    db.session.add(checkout)
    db.session.commit()

    flash("Equipment request submitted.")

    return redirect(url_for("customer_checkouts"))


# MY CHECKOUTS

@app.route("/customer/checkouts")
@login_required
def customer_checkouts():
    require_customer()

    records = db.session.query(
        EquipmentCheckout, Equipment
    ).join(
        Equipment,
        EquipmentCheckout.equipment_id == Equipment.id
    ).filter(
        EquipmentCheckout.user_id == current_user.id
    ).order_by(
        EquipmentCheckout.id.desc()
    ).all()

    return render_template(
        "customer_checkouts.html",
        records=records
    )


# CANCEL EQUIPMENT REQUEST

@app.route(
    "/customer/checkouts/<int:checkout_id>/cancel",
    methods=["POST"]
)
@login_required
def customer_cancel_checkout(checkout_id):
    require_customer()

    updated = EquipmentCheckout.query.filter_by(
        id=checkout_id,
        user_id=current_user.id,
        status="requested"
    ).update({
        EquipmentCheckout.status: "cancelled"
    }, synchronize_session=False)

    if updated == 1:
        db.session.commit()
        flash("Equipment request cancelled.")
    else:
        db.session.rollback()
        flash("Only pending requests can be cancelled.")

    return redirect(url_for("customer_checkouts"))

if __name__ == "__main__":
    app.run(debug=True)
