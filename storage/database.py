"""SQLite database setup for the Unified Semantic AI application."""

import sqlite3
import secrets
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

# Room codes use letters and digits, without look-alike characters (0, O, 1, I).
ROOM_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_CODE_LENGTH = 6


def _generate_room_code():
    """Make one random room code such as "K7M4QX".

    Input:  none
    Output: a text code of ROOM_CODE_LENGTH characters.
    """
    return "".join(secrets.choice(ROOM_CODE_ALPHABET) for _ in range(ROOM_CODE_LENGTH))


def create_room(creator_user_id):
    """Create a new conversation room with a fresh code.

    Input:  creator_user_id - the ID of the user creating the room
    Output: the new room code (text). The room has no guest yet.
    """
    connection = get_connection()
    try:
        while True:
            room_code = _generate_room_code()
            already_used = connection.execute(
                "SELECT 1 FROM conversation_rooms WHERE room_code = ?", (room_code,)
            ).fetchone()
            if already_used is None:
                break  # this code is free, so we can use it

        connection.execute(
            "INSERT INTO conversation_rooms (room_code, creator_user_id) VALUES (?, ?)",
            (room_code, creator_user_id),
        )
        connection.commit()
        return room_code
    finally:
        connection.close()


def join_room(room_code, user_id):
    """Let a user join a room, or re-enter a room they are already in.

    Input:  room_code - the code the person typed (capitals and spaces are fixed)
            user_id   - the ID of the user who wants to join
    Output: one of these texts:
            "joined"    - the user became the guest of the room
            "rejoined"  - the user was already the creator or the guest
            "not_found" - no room has that code
            "full"      - the room already has two other people
    """
    room_code = room_code.strip().upper()
    connection = get_connection()
    try:
        room = connection.execute(
            "SELECT creator_user_id, guest_user_id FROM conversation_rooms "
            "WHERE room_code = ?",
            (room_code,),
        ).fetchone()
        if room is None:
            return "not_found"

        if user_id in (room["creator_user_id"], room["guest_user_id"]):
            return "rejoined"

        # Only fill the guest place if it is still empty.
        cursor = connection.execute(
            "UPDATE conversation_rooms SET guest_user_id = ? "
            "WHERE room_code = ? AND guest_user_id IS NULL",
            (user_id, room_code),
        )
        connection.commit()
        return "joined" if cursor.rowcount == 1 else "full"
    finally:
        connection.close()


def get_room(room_code):
    """Look up a room together with the display names of both people.

    Input:  room_code - the room code (text)
    Output: a dictionary with room_code, creator_user_id, creator_name,
            guest_user_id, guest_name and created_at. guest_user_id and
            guest_name are None until a second person joins.
            Returns None if no room has that code.
    """
    room_code = room_code.strip().upper()
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT r.room_code, r.creator_user_id, c.display_name AS creator_name,
                   r.guest_user_id, g.display_name AS guest_name, r.created_at
            FROM conversation_rooms AS r
            JOIN users AS c ON c.user_id = r.creator_user_id
            LEFT JOIN users AS g ON g.user_id = r.guest_user_id
            WHERE r.room_code = ?
            """,
            (room_code,),
        ).fetchone()
    finally:
        connection.close()

    return dict(row) if row is not None else None

def send_message(room_code, sender_id, recipient_id, message_text):
    """Save one typed message in a room.

    Input:  room_code    - the room code (text)
            sender_id    - the ID of the user sending the message
            recipient_id - the ID of the user receiving it
            message_text - the message (text, already checked to be non-empty)
    Output: the new message's ID (a whole number).
    The time is added by the database automatically (in UTC).
    """
    connection = get_connection()
    try:
        cursor = connection.execute(
            "INSERT INTO messages (room_code, sender_id, recipient_id, message_text) "
            "VALUES (?, ?, ?, ?)",
            (room_code, sender_id, recipient_id, message_text),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def get_messages(room_code):
    """Load every message in a room, oldest first.

    Input:  room_code - the room code (text)
    Output: a list of dictionaries, one per message, with the keys
            message_id, sender_id, sender_name, recipient_id, recipient_name,
            sent_at (local time such as "2026-12-20 14:32") and message_text.
            The list is empty if the room has no messages.
    """
    room_code = room_code.strip().upper()
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT m.message_id, m.sender_id, s.display_name AS sender_name,
                   m.recipient_id, r.display_name AS recipient_name,
                   strftime('%Y-%m-%d %H:%M', m.timestamp, 'localtime') AS sent_at,
                   m.message_text
            FROM messages AS m
            JOIN users AS s ON s.user_id = m.sender_id
            JOIN users AS r ON r.user_id = m.recipient_id
            WHERE m.room_code = ?
            ORDER BY m.message_id
            """,
            (room_code,),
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