
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


# USERS
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(190), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("customer", "staff"), default="customer", nullable=False)


# GYM SESSIONS
class GymSession(db.Model):
    __tablename__ = "gym_sessions"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))


# GYM REGISTRATIONS
class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey("gym_sessions.id"), nullable=False)
    status = db.Column(
        db.Enum("registered", "cancelled"),
        default="registered",
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint("user_id", "session_id"),
    )


# TEAMS
class Team(db.Model):
    __tablename__ = "teams"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    captain_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    max_players = db.Column(db.Integer, default=8, nullable=False)
    description = db.Column(db.String(255), default="")
    recruiting = db.Column(db.Boolean, default=True, nullable=False)
    image_filename = db.Column(db.String(255), nullable=True)


# TEAM MEMBERSHIPS
class TeamMembership(db.Model):
    __tablename__ = "team_memberships"

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("team_id", "user_id"),
    )


# TEAM JOIN REQUESTS
class TeamRequest(db.Model):
    __tablename__ = "team_requests"

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(
        db.Enum("pending", "approved", "declined"),
        default="pending",
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint("team_id", "user_id"),
    )


# LEAGUES
class League(db.Model):
    __tablename__ = "leagues"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    season = db.Column(db.String(80), nullable=False)


# LEAGUE TEAMS
class LeagueTeam(db.Model):
    __tablename__ = "league_teams"

    id = db.Column(db.Integer, primary_key=True)
    league_id = db.Column(db.Integer, db.ForeignKey("leagues.id"), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("league_id", "team_id"),
    )


# EQUIPMENT
class Equipment(db.Model):
    __tablename__ = "equipment"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    total_quantity = db.Column(db.Integer, nullable=False)
    available_quantity = db.Column(db.Integer, nullable=False)
    damaged_quantity = db.Column(db.Integer, default=0, nullable=False)


# EQUIPMENT CHECKOUTS
class EquipmentCheckout(db.Model):
    __tablename__ = "equipment_checkouts"

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey("equipment.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    quantity = db.Column(db.Integer, default=1, nullable=False)
    status = db.Column(
        db.Enum("requested", "checked_out", "returned", "cancelled"),
        default="requested",
        nullable=False
    )
    requested_at = db.Column(db.DateTime, server_default=db.func.current_timestamp())
