"""Tiny SQLite helper: the database is one file (sports.db)."""
import os, sqlite3
from contextlib import closing

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sports.db")

SCHEMA = """
CREATE TABLE teams   (id INTEGER PRIMARY KEY, name TEXT, sport TEXT, category TEXT);
CREATE TABLE players (id INTEGER PRIMARY KEY, team_id INTEGER REFERENCES teams(id),
                      name TEXT, usn TEXT UNIQUE, position TEXT, jersey INTEGER);
CREATE TABLE events  (id INTEGER PRIMARY KEY, sport TEXT, category TEXT, tournament TEXT, venue TEXT,
                      start_time TEXT, end_time TEXT,
                      team_a INTEGER REFERENCES teams(id), team_b INTEGER REFERENCES teams(id),
                      score_a INTEGER, score_b INTEGER);
CREATE TABLE stats   (event_id INTEGER, player_id INTEGER, points INTEGER);
"""

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # rows behave like dictionaries
    return conn

def query(sql, args=(), one=False):
    with closing(connect()) as conn:
        rows = conn.execute(sql, args).fetchall()
    if one:
        return rows[0] if rows else None
    return rows
