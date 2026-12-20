"""Page content for the Unified Semantic AI application."""

import streamlit as st
from pydantic import ValidationError
from storage.database import (
    create_room,
    create_user_with_profile,
    get_messages,
    get_profile,
    get_room,
    join_room,
    list_users,
    send_message,
    update_accessibility_settings,
)
from storage.models import AccessibilityProfile, Message, User
from ui.components import render_header

# Each dictionary maps the text the person sees to the value saved in the database.
INPUT_OPTIONS = {"Typing": "typing", "Speech": "speech", "Both": "both"}
OUTPUT_OPTIONS = {"Text": "text", "Audio": "audio", "Both": "both"}
TEXT_SIZE_OPTIONS = {"Normal": "normal", "Large": "large", "Extra large": "extra_large"}
LANGUAGES = ["English", "Hindi", "Spanish", "Japanese", "Korean"]


def show_welcome_page():
    """Show the welcome screen.

    Input:  none
    Output: nothing returned; it draws on the page.
    """
    render_header(
        "Unified Semantic AI",
        "A unified framework for adaptive communication and accessibility",
    )
    st.subheader("Welcome")
    st.write(
        "This application helps two people communicate in the way that "
        "works best for each of them."
    )
    st.write("With this application you will be able to:")
    st.markdown(
        "- Create your own profile\n"
        "- Choose your accessibility preferences\n"
        "- Create or join a conversation room\n"
        "- Exchange messages with another person"
    )
    st.write("To get started, use the menu on the left side of the screen.")


def show_profile_page():
    """Show the profile form and save a new profile when it is submitted.

    Input:  none (the person fills in the form)
    Output: nothing returned; it draws on the page, saves the profile in
            SQLite, and remembers the new user ID for this browser session.
    """
    render_header(
        "Profile",
        "Tell us how you prefer to communicate. You do not need to describe any disability.",
    )
        # Option 1: continue with a profile that is already saved.
    saved_users = list_users()
    if saved_users:
        st.subheader("Continue with an existing profile")
        with st.form("continue_form"):
            labels = [
                f"{u['display_name']} (ID {u['user_id']})" for u in saved_users
            ]
            chosen = st.selectbox("Choose your profile", labels)
            continue_clicked = st.form_submit_button("Continue with this profile")

        if continue_clicked:
            chosen_user = saved_users[labels.index(chosen)]
            st.session_state["current_user_id"] = chosen_user["user_id"]
            # Restart so the saved accessibility settings are applied now.
            st.rerun()

        if st.session_state.get("current_user_id") is not None:
            active = get_profile(st.session_state["current_user_id"])
            if active is not None:
                st.success(
                    f"Success: you are using the profile of "
                    f"{active['display_name']} (ID {active['user_id']})."
                )

        st.divider()
        st.subheader("Or create a new profile")

    # A form sends all its fields together when the button is pressed.
    with st.form("profile_form"):
        display_name = st.text_input("Display name")
        preferred_input = st.selectbox(
            "Preferred input method", list(INPUT_OPTIONS.keys())
        )
        preferred_output = st.selectbox(
            "Preferred output method", list(OUTPUT_OPTIONS.keys())
        )
        language = st.selectbox("Language", LANGUAGES)
        text_size = st.selectbox("Text size", list(TEXT_SIZE_OPTIONS.keys()))
        high_contrast = st.checkbox("Use high contrast")
        speech_rate = st.slider(
            "Speech rate (1.0 is normal speed)",
            min_value=0.5,
            max_value=2.0,
            value=1.0,
            step=0.1,
        )
        speech_output_enabled = st.checkbox("Turn on speech output")
        submitted = st.form_submit_button("Save profile")

    if not submitted:
        return

    # Check the name first and explain the problem in plain words.
    if not display_name.strip():
        st.error("Error: please enter a display name. It cannot be empty.")
        return

    # Build the checked data objects (Pydantic validates them here).
    user = User(display_name=display_name, language=language)
    profile = AccessibilityProfile(
        user_id=0,  # placeholder only; the database creates the real ID
        preferred_input=INPUT_OPTIONS[preferred_input],
        preferred_output=OUTPUT_OPTIONS[preferred_output],
        text_size=TEXT_SIZE_OPTIONS[text_size],
        high_contrast=high_contrast,
        speech_rate=speech_rate,
        speech_output_enabled=speech_output_enabled,
    )

    new_user_id = create_user_with_profile(user, profile)
    # session_state remembers values for this browser tab between clicks.
    st.session_state["current_user_id"] = new_user_id

    # Read the profile back from the database to show what was really saved.
    saved = get_profile(new_user_id)
    st.success(f"Success: your profile was saved. Your User ID is {saved['user_id']}.")
    st.write(f"Display name: {saved['display_name']}")
    st.write(f"Language: {saved['language']}")
    st.write(f"Preferred input method: {saved['preferred_input']}")
    st.write(f"Preferred output method: {saved['preferred_output']}")
    st.write(f"Text size: {saved['text_size']}")
    st.write(f"High contrast: {'On' if saved['high_contrast'] else 'Off'}")
    st.write(f"Speech rate: {saved['speech_rate']}")
    st.write(
        f"Speech output: {'On' if saved['speech_output_enabled'] else 'Off'}"
    )

def show_accessibility_page():
    """Show the accessibility settings of the current user and save changes.

    Input:  none (the person changes the form)
    Output: nothing returned; it draws on the page and updates SQLite.
    """
    render_header(
        "Accessibility",
        "Choose how the application looks and responds. These are your own choices.",
    )

    user_id = st.session_state.get("current_user_id")
    if user_id is None:
        st.warning(
            "Notice: no profile is active in this browser tab. "
            "Please create a profile on the Profile page first."
        )
        return

    saved = get_profile(user_id)
    if saved is None:
        st.error("Error: your profile could not be found in the database.")
        return

    # After saving, the page restarts (see below) and shows this message once.
    if st.session_state.pop("accessibility_saved", False):
        st.success("Success: your accessibility settings were saved.")

    with st.form("accessibility_form"):
        text_size = st.selectbox(
            "Text size",
            list(TEXT_SIZE_OPTIONS.keys()),
            index=list(TEXT_SIZE_OPTIONS.values()).index(saved["text_size"]),
        )
        high_contrast = st.checkbox("Use high contrast", value=saved["high_contrast"])
        preferred_output = st.selectbox(
            "Output preference",
            list(OUTPUT_OPTIONS.keys()),
            index=list(OUTPUT_OPTIONS.values()).index(saved["preferred_output"]),
        )
        submitted = st.form_submit_button("Save accessibility settings")

    st.caption(
        "Note: the audio output preference is saved now, but audio will only "
        "work after the speech features are built."
    )

    if not submitted:
        return

    updated = update_accessibility_settings(
        user_id,
        TEXT_SIZE_OPTIONS[text_size],
        high_contrast,
        OUTPUT_OPTIONS[preferred_output],
    )
    if not updated:
        st.error("Error: your settings could not be saved. Please try again.")
        return

    # Restart the page so the new styling is applied straight away.
    st.session_state["accessibility_saved"] = True
    st.rerun()

def show_room_page():
    """Show the conversation room page: create a room, join one, see who is in it.

    Input:  none (the person uses the forms)
    Output: nothing returned; it draws on the page and updates SQLite.
    """
    render_header(
        "Conversation Room",
        "Create a room and share its code, or join a room with a code.",
    )

    user_id = st.session_state.get("current_user_id")
    if user_id is None:
        st.warning(
            "Notice: no profile is active in this browser tab. "
            "Please create or choose a profile on the Profile page first."
        )
        return

    me = get_profile(user_id)
    if me is None:
        st.error("Error: your profile could not be found in the database.")
        return

    st.write(f"You are using the profile of {me['display_name']} (ID {me['user_id']}).")

    # Message saved before a page restart (see st.rerun below), shown once.
    notice = st.session_state.pop("room_notice", None)
    if notice:
        st.success(notice)

    # Find the room this browser tab is in, if any.
    room = None
    room_code = st.session_state.get("current_room_code")
    if room_code:
        room = get_room(room_code)
        # Forget the room if it is gone or if this profile is not part of it.
        if room is None or user_id not in (room["creator_user_id"], room["guest_user_id"]):
            st.session_state.pop("current_room_code", None)
            room = None

    if room is not None:
        st.subheader(f"Room code: {room['room_code']}")
        if user_id == room["creator_user_id"]:
            other_name = room["guest_name"]
        else:
            other_name = room["creator_name"]

        st.write(f"You: {me['display_name']}")
        if other_name:
            st.write(f"Other person: {other_name}")
        else:
            st.write(
                "Other person: nobody has joined yet. Share the room code above, "
                "then press the Refresh room status button."
            )
        # Pressing any button restarts the page, which reads the room again.
        st.button("Refresh room status")
        st.divider()

    st.subheader("Create a new room")
    with st.form("create_room_form"):
        create_clicked = st.form_submit_button("Create room")

    if create_clicked:
        new_code = create_room(user_id)
        st.session_state["current_room_code"] = new_code
        st.session_state["room_notice"] = (
            f"Success: room {new_code} was created. "
            "Share this code with the other person."
        )
        st.rerun()

    st.subheader("Join a room with a code")
    with st.form("join_room_form"):
        typed_code = st.text_input("Room code")
        join_clicked = st.form_submit_button("Join room")

    if join_clicked:
        code = typed_code.strip().upper()
        if not code:
            st.error("Error: please enter a room code.")
            return

        result = join_room(code, user_id)
        if result == "not_found":
            st.error("Error: no room was found with that code. Check the code and try again.")
        elif result == "full":
            st.error("Error: that room already has two people, so you cannot join it.")
        else:
            st.session_state["current_room_code"] = code
            if result == "joined":
                st.session_state["room_notice"] = f"Success: you joined room {code}."
            else:
                st.session_state["room_notice"] = f"Success: you are back in room {code}."
            st.rerun()

def _escape_markdown(text):
    """Make text safe to show, so symbols such as * or _ are not turned into formatting.

    Input:  text - any text (for example a message someone typed)
    Output: the same text with a backslash in front of each special symbol.
    """
    for symbol in "\\`*_{}[]()#+-.!|<>~$&":
        text = text.replace(symbol, "\\" + symbol)
    return text


def show_chat_page():
    """Show the chat: message history, a refresh button and a send form.

    Input:  none (the person types a message)
    Output: nothing returned; it draws on the page and saves messages in SQLite.
    """
    render_header(
        "Chat",
        "Send typed messages to the other person in your room.",
    )

    user_id = st.session_state.get("current_user_id")
    if user_id is None:
        st.warning(
            "Notice: no profile is active in this browser tab. "
            "Please create or choose a profile on the Profile page first."
        )
        return

    me = get_profile(user_id)
    if me is None:
        st.error("Error: your profile could not be found in the database.")
        return

    # Find the room this browser tab is in, and check this profile belongs to it.
    room_code = st.session_state.get("current_room_code")
    room = get_room(room_code) if room_code else None
    if room is None or user_id not in (room["creator_user_id"], room["guest_user_id"]):
        st.warning(
            "Notice: no room is active in this browser tab. "
            "Please create or join a room on the Conversation Room page first."
        )
        return

    # The other person is whoever in the room is not you.
    if user_id == room["creator_user_id"]:
        other_id, other_name = room["guest_user_id"], room["guest_name"]
    else:
        other_id, other_name = room["creator_user_id"], room["creator_name"]

    st.subheader(f"Room code: {room['room_code']}")
    st.write(f"You: {me['display_name']}")
    if other_name:
        st.write(f"Other person: {other_name}")
    else:
        st.write("Other person: nobody has joined yet.")

    # Message saved before a page restart (see st.rerun below), shown once.
    notice = st.session_state.pop("chat_notice", None)
    if notice:
        st.success(notice)

    # Pressing any button restarts the page, which reads the messages again.
    st.button("Refresh messages")
    st.caption("Press Refresh messages to see new messages from the other person.")

    st.subheader("Conversation")
    messages = get_messages(room["room_code"])
    if not messages:
        st.write("No messages yet.")
    for item in messages:
        heading = (
            f"{item['sender_name']} to {item['recipient_name']}, {item['sent_at']}:"
        )
        st.markdown(
            f"**{_escape_markdown(heading)}** {_escape_markdown(item['message_text'])}"
        )

    st.divider()

    # A message needs a recipient, so sending waits until the other person joins.
    if other_id is None:
        st.warning(
            "Notice: the other person has not joined yet, so you cannot send a "
            "message. Share the room code, then press Refresh messages."
        )
        return

    with st.form("send_message_form", clear_on_submit=True):
        message_text = st.text_input("Type your message")
        send_clicked = st.form_submit_button("Send message")

    if not send_clicked:
        return

    if not message_text.strip():
        st.error("Error: please type a message before sending.")
        return

    # Pydantic checks the message again and removes spaces at the start and end.
    try:
        message = Message(
            room_code=room["room_code"],
            sender_id=user_id,
            recipient_id=other_id,
            message_text=message_text,
        )
    except ValidationError:
        st.error("Error: your message could not be accepted. Please try again.")
        return

    send_message(
        message.room_code, message.sender_id, message.recipient_id, message.message_text
    )
    st.session_state["chat_notice"] = "Success: your message was sent."
    st.rerun()

def show_placeholder_page(title, task_label):
    """Show a temporary page for a feature that is not built yet.

    Input:  title (text), task_label (text such as "Task 4")
    Output: nothing returned; it draws on the page.
    """
    render_header(title)
    st.info(f"Notice: this page is not available yet. It will be built in {task_label}.")