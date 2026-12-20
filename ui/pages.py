"""Page content for the Unified Semantic AI application."""

import streamlit as st

from storage.database import create_user_with_profile, get_profile
from storage.models import AccessibilityProfile, User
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


def show_placeholder_page(title, task_label):
    """Show a temporary page for a feature that is not built yet.

    Input:  title (text), task_label (text such as "Task 4")
    Output: nothing returned; it draws on the page.
    """
    render_header(title)
    st.info(f"Notice: this page is not available yet. It will be built in {task_label}.")