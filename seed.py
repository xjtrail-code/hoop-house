from app import app
from models import db
from sqlalchemy import text
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta


def seed_database():

    with app.app_context():

        db.create_all()

        # Prevent duplicate demo data
        existing = db.session.execute(
            text("""
                SELECT id FROM users
                WHERE email = :email
            """),
            {"email": "staff@hoophouse.demo"}
        ).scalar()

        if existing is not None:
            print("Demo staff account already exists. Seeding skipped.")
            return

        try:

            # ==============================
            # USERS
            # ==============================

            password = generate_password_hash("HoopHouse123!")

            users = [
                ("Demo Staff", "staff@hoophouse.demo", "staff"),
                ("Jordan Smith", "jordan@hoophouse.demo", "customer"),
                ("Alex Johnson", "alex@hoophouse.demo", "customer"),
                ("Taylor Brown", "taylor@hoophouse.demo", "customer")
            ]

            user_ids = {}

            for name, email, role in users:

                result = db.session.execute(
                    text("""
                        INSERT INTO users
                        (name, email, password_hash, role)
                        VALUES
                        (:name, :email, :password, :role)
                    """),
                    {
                        "name": name,
                        "email": email,
                        "password": password,
                        "role": role
                    }
                )

                user_ids[email] = result.lastrowid

            staff_id = user_ids["staff@hoophouse.demo"]
            jordan_id = user_ids["jordan@hoophouse.demo"]
            alex_id = user_ids["alex@hoophouse.demo"]
            taylor_id = user_ids["taylor@hoophouse.demo"]

            # ==============================
            # GYM SESSIONS
            # ==============================

            sessions = [
                ("Demo Open Gym", 2, 20),
                ("Demo Competitive Runs", 4, 15),
                ("Demo Basketball Training", 7, 12)
            ]

            session_ids = []

            for title, days, capacity in sessions:

                starts_at = datetime.now() + timedelta(days=days)

                result = db.session.execute(
                    text("""
                        INSERT INTO gym_sessions
                        (title, starts_at, capacity, created_by)
                        VALUES
                        (:title, :starts_at, :capacity, :staff_id)
                    """),
                    {
                        "title": title,
                        "starts_at": starts_at,
                        "capacity": capacity,
                        "staff_id": staff_id
                    }
                )

                session_ids.append(result.lastrowid)

            # ==============================
            # REGISTRATIONS
            # ==============================

            registrations = [
                (jordan_id, session_ids[0], "registered"),
                (alex_id, session_ids[0], "registered"),
                (taylor_id, session_ids[1], "registered"),
                (jordan_id, session_ids[2], "cancelled")
            ]

            for user_id, session_id, status in registrations:

                db.session.execute(
                    text("""
                        INSERT INTO registrations
                        (user_id, session_id, status)
                        VALUES
                        (:user_id, :session_id, :status)
                    """),
                    {
                        "user_id": user_id,
                        "session_id": session_id,
                        "status": status
                    }
                )

            # ==============================
            # TEAMS
            # ==============================

            teams = [
                ("Demo City Ballers", jordan_id),
                ("Demo Court Kings", alex_id)
            ]

            team_ids = []

            for name, captain_id in teams:

                result = db.session.execute(
                    text("""
                        INSERT INTO teams
                        (name, captain_id, max_players,
                         description, recruiting)
                        VALUES
                        (:name, :captain_id, 8,
                         :description, 1)
                    """),
                    {
                        "name": name,
                        "captain_id": captain_id,
                        "description": "Demo basketball team"
                    }
                )

                team_ids.append(result.lastrowid)

            # ==============================
            # TEAM MEMBERSHIPS
            # ==============================

            memberships = [
                (team_ids[0], jordan_id),
                (team_ids[1], alex_id)
            ]

            for team_id, user_id in memberships:

                db.session.execute(
                    text("""
                        INSERT INTO team_memberships
                        (team_id, user_id)
                        VALUES (:team_id, :user_id)
                    """),
                    {
                        "team_id": team_id,
                        "user_id": user_id
                    }
                )

            # ==============================
            # TEAM REQUESTS
            # ==============================

            db.session.execute(
                text("""
                    INSERT INTO team_requests
                    (team_id, user_id, status)
                    VALUES
                    (:team_id, :user_id, 'pending')
                """),
                {
                    "team_id": team_ids[0],
                    "user_id": taylor_id
                }
            )

            # ==============================
            # LEAGUES
            # ==============================

            result = db.session.execute(
                text("""
                    INSERT INTO leagues (name, season)
                    VALUES (:name, :season)
                """),
                {
                    "name": "Demo Hoop House League",
                    "season": f"Winter {datetime.now().year}"
                }
            )

            league_id = result.lastrowid

            # ==============================
            # LEAGUE TEAMS
            # ==============================

            for team_id in team_ids:

                db.session.execute(
                    text("""
                        INSERT INTO league_teams
                        (league_id, team_id)
                        VALUES (:league_id, :team_id)
                    """),
                    {
                        "league_id": league_id,
                        "team_id": team_id
                    }
                )

            # ==============================
            # EQUIPMENT
            # ==============================

            equipment = [
                ("Demo Basketballs", 30, 25, 2),
                ("Demo Training Cones", 50, 48, 2),
                ("Demo Training Bibs", 20, 20, 0),
                ("Demo Jump Ropes", 15, 15, 0)
            ]

            equipment_ids = []

            for name, total, available, damaged in equipment:

                result = db.session.execute(
                    text("""
                        INSERT INTO equipment
                        (name, total_quantity,
                         available_quantity, damaged_quantity)
                        VALUES
                        (:name, :total, :available, :damaged)
                    """),
                    {
                        "name": name,
                        "total": total,
                        "available": available,
                        "damaged": damaged
                    }
                )

                equipment_ids.append(result.lastrowid)

            # ==============================
            # EQUIPMENT CHECKOUTS
            # ==============================

            checkouts = [
                (equipment_ids[0], jordan_id,
                 staff_id, 3, "checked_out"),

                (equipment_ids[1], alex_id,
                 None, 2, "requested"),

                (equipment_ids[2], taylor_id,
                 staff_id, 2, "returned")
            ]

            for equipment_id, user_id, staff, quantity, status in checkouts:

                db.session.execute(
                    text("""
                        INSERT INTO equipment_checkouts
                        (equipment_id, user_id, staff_id,
                         quantity, status)
                        VALUES
                        (:equipment_id, :user_id, :staff_id,
                         :quantity, :status)
                    """),
                    {
                        "equipment_id": equipment_id,
                        "user_id": user_id,
                        "staff_id": staff,
                        "quantity": quantity,
                        "status": status
                    }
                )

            db.session.commit()

            print("Database seeded successfully!")
            print("All 10 tables populated.")
            print("Staff: staff@hoophouse.demo")
            print("Customer: jordan@hoophouse.demo")
            print("Demo password: HoopHouse123!")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    seed_database()