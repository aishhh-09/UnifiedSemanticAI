# Handover: Student 1 to Student 2

**Project:** Unified Semantic AI
**From:** Student 1 (frontend, profiles, accessibility interface, rooms, storage)
**To:** Student 2 (typed input processing, microphone capture, speech-to-text, transcript review)

This document describes the finished typed-chat foundation. It does not contain any Student 2 code. Everything Student 1 built is the current source of truth: please do not rename or rewrite it without asking Student 1 first.

---

## 1. Project folder structure

```
UnifiedSemanticAI/
    app.py                      Entry point (run this with Streamlit)
    requirements.txt            streamlit, pydantic
    .gitignore                  Ignores .venv/, __pycache__/, *.pyc, *.db
    HANDOVER_STUDENT2.md        This document
    unified_semantic_ai.db      Created automatically; NOT in Git
    ui/
        __init__.py
        pages.py                One function per page
        components.py           Header and footer pieces
        accessibility.py        Text size and high contrast styling
    storage/
        __init__.py
        database.py             SQLite tables and all save/load functions
        models.py               Pydantic data models
```

`.venv/` (the virtual environment) also exists on each computer but is never committed.

## 2. List of completed files

| File | What it does |
|---|---|
| `app.py` | Sets up the page, creates the database tables, applies accessibility styling, draws the sidebar menu and shows the selected page. |
| `ui/pages.py` | Welcome, Profile, Accessibility, Conversation Room and Chat pages, plus a placeholder page function (no longer used by the menu). |
| `ui/components.py` | `render_header` and `render_footer`. |
| `ui/accessibility.py` | Turns a user's saved text size and contrast setting into CSS and applies it to every page. |
| `storage/database.py` | Creates the four tables and holds every function that reads or writes SQLite. |
| `storage/models.py` | Pydantic models that describe and validate users, accessibility profiles, rooms and messages. |

## 3. Database structure

SQLite file: `unified_semantic_ai.db` in the project root. It is created by `initialize_database()` and ignored by Git, so every computer starts with its own empty database. Foreign keys are switched on. Timestamps are saved in UTC.

**users**
| Column | Notes |
|---|---|
| user_id | Integer, generated automatically |
| display_name | Text, required |
| language | Text, required |
| created_at | Saved automatically (UTC) |

**accessibility_profiles** (one row per user)
| Column | Notes |
|---|---|
| user_id | Primary key, links to users |
| preferred_input | `typing`, `speech` or `both` |
| preferred_output | `text`, `audio` or `both` |
| text_size | `normal`, `large` or `extra_large` |
| high_contrast | 0 or 1 |
| speech_rate | Number from 0.5 to 2.0 |
| speech_output_enabled | 0 or 1 |

**conversation_rooms**
| Column | Notes |
|---|---|
| room_code | Primary key, 6 characters (no 0, O, 1, I) |
| creator_user_id | The user who created the room |
| guest_user_id | Empty until a second user joins |
| created_at | Saved automatically (UTC) |

**messages**
| Column | Notes |
|---|---|
| message_id | Integer, generated automatically |
| room_code | Links to conversation_rooms |
| sender_id | Links to users |
| recipient_id | Links to users |
| message_text | Typed text, required |
| timestamp | Saved automatically (UTC) |

No raw audio is stored anywhere. There are no semantic or transcript columns: Student 3 owns the semantic schema, and any table change must be agreed by the whole team.

## 4. How to run the application

These are Windows PowerShell commands.

1. Clone the repository and switch to Student 1's branch:

```
git clone https://github.com/aishhh-09/UnifiedSemanticAI.git
cd UnifiedSemanticAI
git checkout student1-frontend
```

2. Create your own branch for your work (the name is only a suggestion):

```
git checkout -b student2-input
```

3. Create and activate a virtual environment, then install the libraries:

```
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell says scripts are disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and activate again.

4. Start the app:

```
streamlit run app.py
```

It opens at `http://localhost:8501`.

5. To try the chat you need two sessions: one normal browser window and one private/incognito window, each with a different profile. Your database starts empty, so create two profiles first.

Python 3.11 is required. Run `python storage\database.py` to create the tables and print their names (it should list four tables).

## 5. How user profiles work

- The **Profile** page has a form with display name, preferred input method, preferred output method, language, text size, high contrast, speech rate and speech output on/off. There is no disability label.
- Saving calls `create_user_with_profile()`, which writes the user and the accessibility profile together. If anything fails, neither is saved.
- The new user's ID is stored in `st.session_state["current_user_id"]`. Streamlit keeps this per browser tab, which is how two browsers act as two different users.
- Refreshing (F5) or closing the tab forgets the current user. On the Profile page, "Continue with an existing profile" lets a person pick their saved profile again from a dropdown.
- There is no password or login.
- The **Accessibility** page lets the current user change text size, high contrast and output preference. `apply_accessibility_settings()` runs on every page and restyles the app.
- Speech rate and speech output on/off are saved at profile creation but cannot be edited afterwards.
- The saved preferences are plain data. Nothing in the app assumes what a person needs from a disability. Use `get_profile(user_id)` to read them.

## 6. How rooms and messages work

**Rooms**
- A user creates a room with `create_room()`, which returns a random 6-character code.
- A second user types the code and calls `join_room()`, which returns `joined`, `rejoined`, `not_found` or `full`. A room holds exactly two people.
- The room for the current browser tab is stored in `st.session_state["current_room_code"]`.
- `get_room()` returns both users' IDs and display names, so any code can work out who the sender and the other person are.
- The creator sees the guest only after pressing **Refresh room status**.

**Messages**
- On the **Chat** page, the sender is the current user and the recipient is the other person in the room.
- Sending is blocked until the second person has joined, because every message needs a recipient.
- A message is checked twice: the page rejects empty or spaces-only text, and the `Message` model rejects empty text and strips spaces at the ends.
- `send_message()` saves the message. `get_messages()` loads the whole room history, oldest first, with sender and recipient names and a local-time timestamp such as `2026-12-21 14:32`.
- New messages from the other person appear only after pressing **Refresh messages**. There is no automatic updating.
- Message text is displayed with `_escape_markdown()` so symbols are shown exactly as typed.

## 7. Names of important functions

**storage/database.py**
| Function | Input | Output |
|---|---|---|
| `get_connection()` | none | an open SQLite connection (the caller closes it) |
| `initialize_database()` | none | nothing; creates the four tables if missing |
| `create_user_with_profile(user, profile)` | a `User` and an `AccessibilityProfile` | the new user ID |
| `get_profile(user_id)` | user ID | a dictionary of the user's details and preferences, or `None` |
| `update_accessibility_settings(user_id, text_size, high_contrast, preferred_output)` | the new settings | `True` if updated, `False` if the user does not exist |
| `list_users()` | none | a list of `{"user_id", "display_name"}` |
| `create_room(creator_user_id)` | user ID | the new room code |
| `join_room(room_code, user_id)` | code and user ID | `joined`, `rejoined`, `not_found` or `full` |
| `get_room(room_code)` | room code | a dictionary with both users' IDs and names, or `None` |
| `send_message(room_code, sender_id, recipient_id, message_text)` | the message details | the new message ID |
| `get_messages(room_code)` | room code | a list of message dictionaries, oldest first |

Note: `database.py` deliberately does not import from `storage.models`, so that `python storage\database.py` keeps working.

**storage/models.py** (Pydantic): `User`, `AccessibilityProfile`, `Room`, `Message`.

**ui/pages.py**: `show_welcome_page()`, `show_profile_page()`, `show_accessibility_page()`, `show_room_page()`, `show_chat_page()`, `show_placeholder_page()`, and the helper `_escape_markdown()`.

**ui/accessibility.py**: `build_css(text_size, high_contrast)` and `apply_accessibility_settings()`.

**ui/components.py**: `render_header(title, subtitle="")` and `render_footer()`.

**Shared state (st.session_state)**: `current_user_id`, `current_room_code`. Short-lived message flags: `room_notice`, `chat_notice`, `accessibility_saved`.

## 8. Existing input interfaces

- **Typed message box** on the Chat page, inside `show_chat_page()`: a form named `send_message_form` containing `st.text_input("Type your message")` and the **Send message** button. Pressing Enter sends. The box clears after sending.
- **Profile form** on the Profile page: stores the person's preferred input method (`typing`, `speech` or `both`). It is only a saved preference. No speech feature reads it yet.
- There is no microphone input, no audio storage and no transcript handling in the application.

## 9. Instructions for adding speech-to-text

This section only points to where your work connects. It contains no speech code. Which files you add or change should be agreed with Student 1 and the team first.

- **Where typed text becomes a message:** `show_chat_page()` in `ui/pages.py`. The typed text goes through the `Message` model and then `send_message()` in `storage/database.py`.
- **The single save point:** `send_message(room_code, sender_id, recipient_id, message_text)`. Anything you build should end up calling it with plain text, so the rest of the app keeps working.
- **Knowing who prefers speech:** `get_profile(current_user_id)["preferred_input"]` returns `typing`, `speech` or `both`.
- **Ownership:** `ui/pages.py`, `storage/database.py` and `storage/models.py` belong to Student 1. If you need a change in them (for example a new control on the Chat page or an extra column), ask Student 1 and agree the change before making it. Putting your own code in new files of your own is the safer approach.
- **Suggested way to keep the review step simple:** place the transcript where the person can read and correct it before pressing **Send message**. This is a suggestion, not something already built.
- **Rules from the project instructions:** use only the approved stack (Faster-Whisper / Whisper for speech-to-text, Python 3.11, Streamlit, SQLite, Pydantic), and do not store raw audio.
- **Do not** implement intent detection, entity extraction, semantic meaning or text-to-speech. Those belong to Student 3.

## 10. Known errors and limitations

**Behaviour**
- New messages and the other person's arrival appear only after pressing **Refresh messages** or **Refresh room status**. Streamlit does not update by itself.
- Refreshing (F5) or closing the browser tab forgets the current user and room. Pick the profile again on the Profile page and join with the same room code.
- There is no password or login. Anyone can choose any saved profile, and every saved display name appears in the dropdown.
- There is no way to edit or delete profiles, rooms or messages. Old test profiles stay in the dropdown.
- Rooms never expire, and a person can create many rooms.
- The full message history is shown, so a very long chat makes a long page.
- Sending is blocked until the second person joins.
- Speech rate, speech output on/off and the preferred input method are saved but have no effect, and the audio output preference does nothing yet.
- Two profiles may have the same display name (IDs are unique, names are not).
- Timestamps use the local time of the computer running the app. If the two users ran the app on different computers, they would need a shared database, which this design does not cover.
- Display names containing symbols such as `*` are not escaped on the Profile and Room pages, so they may look odd (they are not unsafe). Chat messages are escaped.
- A profile just created on the Profile page gets its styling on the next click.

**Accessibility (from the Task 8 code review, no fixes were made)**
- Text size and high contrast apply only after a profile is chosen, so the first Profile form and every page after F5 use the default look.
- High contrast does not style the speech rate slider, radio button circles or the form border, and no custom keyboard focus outline was added.
- After a page restart (for example after sending a message), keyboard focus may return to the top of the page.
- Screen readers get no alert when new messages arrive.
- Two error messages ("your profile could not be found", "your message could not be accepted") give no next step.
- There is no friendly error handling around database failures.
- The accessibility styling uses Streamlit's internal element names, so a Streamlit update could change how it looks.

**Testing status:** Student 1 reported that all nine manual tests passed: launch, profile creation, saved preferences, room creation, joining by code, two-way messaging, message history preserved, empty messages rejected, and accessibility settings visibly changing the interface. There are no automated tests.
