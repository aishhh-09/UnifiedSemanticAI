"""SQLite database setup for the Unified Semantic AI application."""

import sqlite3
from pathlib import Path

# The database file is saved in the project root folder.
DATABASE_PATH = Path(__file__).resolve().parent.parent / "unified_semantic_ai.db"


def get_connection():
    """Open a connection to the database.

    Input:  none
    Output: a sqlite3 connection. The caller must close it with .close().
    """
    connection = sqlite3.connect(DATABASE_PATH)
    # Lets us read columns by name, for example row["display_name"].
    connection.row_factory = sqlite3.Row
    # SQLite ignores links between tables unless this is switched on.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create the four tables if they do not exist yet.

    Safe to run many times: existing tables and data are left unchanged.
    Input:  none
    Output: nothing returned.
    """
    connection = get_connection()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                display_name TEXT NOT NULL,
                language     TEXT NOT NULL,
                created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS accessibility_profiles (
                user_id               INTEGER PRIMARY KEY,
                preferred_input       TEXT NOT NULL,
                preferred_output      TEXT NOT NULL,
                text_size             TEXT NOT NULL,
                high_contrast         INTEGER NOT NULL DEFAULT 0,
                speech_rate           REAL NOT NULL DEFAULT 1.0,
                speech_output_enabled INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            );

            CREATE TABLE IF NOT EXISTS conversation_rooms (
                room_code       TEXT PRIMARY KEY,
                creator_user_id INTEGER NOT NULL,
                guest_user_id   INTEGER,
                created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_user_id) REFERENCES users (user_id),
                FOREIGN KEY (guest_user_id) REFERENCES users (user_id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                message_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                room_code    TEXT NOT NULL,
                sender_id    INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                message_text TEXT NOT NULL,
                timestamp    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (room_code) REFERENCES conversation_rooms (room_code),
                FOREIGN KEY (sender_id) REFERENCES users (user_id),
                FOREIGN KEY (recipient_id) REFERENCES users (user_id)
            );
            """
        )
        connection.commit()
    finally:
        connection.close()

def create_user_with_profile(user, profile):
    """Save a new user and their accessibility profile together.

    Input:  user    - a User object (from storage/models.py)
            profile - an AccessibilityProfile object. Its user_id is ignored,
                      because the database generates the real ID here.
    Output: the new user's ID (a whole number).
    If anything fails, nothing is saved (no half-finished profiles).
    """
    connection = get_connection()
    try:
        cursor = connection.execute(
            "INSERT INTO users (display_name, language) VALUES (?, ?)",
            (user.display_name, user.language),
        )
        new_user_id = cursor.lastrowid  # the ID the database just generated

        connection.execute(
            """
            INSERT INTO accessibility_profiles
                (user_id, preferred_input, preferred_output, text_size,
                 high_contrast, speech_rate, speech_output_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_user_id,
                profile.preferred_input,
                profile.preferred_output,
                profile.text_size,
                int(profile.high_contrast),         # True/False -> 1/0
                profile.speech_rate,
                int(profile.speech_output_enabled),  # True/False -> 1/0
            ),
        )
        connection.commit()  # both inserts are saved at this moment
        return new_user_id
    finally:
        connection.close()


def get_profile(user_id):
    """Load one user's details and preferences.

    Input:  user_id - the user's ID (a whole number)
    Output: a dictionary such as {"user_id": 1, "display_name": "Asha", ...},
            or None if no user has that ID.
    """
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT u.user_id, u.display_name, u.language,
                   p.preferred_input, p.preferred_output, p.text_size,
                   p.high_contrast, p.speech_rate, p.speech_output_enabled
            FROM users AS u
            JOIN accessibility_profiles AS p ON p.user_id = u.user_id
            WHERE u.user_id = ?
            """,
            (user_id,),
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        return None

    profile = dict(row)
    # SQLite stores True/False as 1/0, so we convert them back.
    profile["high_contrast"] = bool(profile["high_contrast"])
    profile["speech_output_enabled"] = bool(profile["speech_output_enabled"])
    return profile

def update_accessibility_settings(user_id, text_size, high_contrast, preferred_output):
    """Change three saved preferences for one user.

    Input:  user_id          - the user's ID (a whole number)
            text_size        - "normal", "large" or "extra_large"
            high_contrast    - True or False
            preferred_output - "text", "audio" or "both"
    Output: True if the profile was updated, False if no user has that ID.
    """
    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            UPDATE accessibility_profiles
            SET text_size = ?, high_contrast = ?, preferred_output = ?
            WHERE user_id = ?
            """,
            (text_size, int(high_contrast), preferred_output, user_id),
        )
        connection.commit()
        return cursor.rowcount == 1  # rowcount = how many rows were changed
    finally:
        connection.close()

def list_users():
    """List every saved user, oldest first.

    Input:  none
    Output: a list of dictionaries such as
            [{"user_id": 1, "display_name": "Asha"}, ...].
            The list is empty if nobody has created a profile yet.
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT user_id, display_name FROM users ORDER BY user_id"
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]

# This block runs only when you start this file directly (see "How to test").
if __name__ == "__main__":
    initialize_database()
    check = get_connection()
    names = [
        row["name"]
        for row in check.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%'"
        )
    ]
    check.close()
    print("Database ready. Tables:", names)