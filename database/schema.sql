PRAGMA foreign_keys = ON;

CREATE TABLE users (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(190) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(8) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE leagues (
	id INTEGER NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	season VARCHAR(80) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE equipment (
	id INTEGER NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	total_quantity INTEGER NOT NULL, 
	available_quantity INTEGER NOT NULL, 
	damaged_quantity INTEGER NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE gym_sessions (
	id INTEGER NOT NULL, 
	title VARCHAR(120) NOT NULL, 
	starts_at DATETIME NOT NULL, 
	capacity INTEGER NOT NULL, 
	created_by INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE TABLE teams (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	captain_id INTEGER NOT NULL, 
	max_players INTEGER NOT NULL, 
	description VARCHAR(255), 
	recruiting BOOLEAN NOT NULL, image_filename VARCHAR(255), 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(captain_id) REFERENCES users (id)
);

CREATE TABLE equipment_checkouts (
	id INTEGER NOT NULL, 
	equipment_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	staff_id INTEGER, 
	quantity INTEGER NOT NULL, 
	status VARCHAR(11) NOT NULL, 
	requested_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(equipment_id) REFERENCES equipment (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(staff_id) REFERENCES users (id)
);

CREATE TABLE registrations (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	session_id INTEGER NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id, session_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(session_id) REFERENCES gym_sessions (id)
);

CREATE TABLE team_memberships (
	id INTEGER NOT NULL, 
	team_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (team_id, user_id), 
	FOREIGN KEY(team_id) REFERENCES teams (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE team_requests (
	id INTEGER NOT NULL, 
	team_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	status VARCHAR(8) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (team_id, user_id), 
	FOREIGN KEY(team_id) REFERENCES teams (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE league_teams (
	id INTEGER NOT NULL, 
	league_id INTEGER NOT NULL, 
	team_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (league_id, team_id), 
	FOREIGN KEY(league_id) REFERENCES leagues (id), 
	FOREIGN KEY(team_id) REFERENCES teams (id)
);