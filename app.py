"""Main entry point for the Unified Semantic AI application."""

import streamlit as st

from storage.database import initialize_database
from ui.components import render_footer
from ui.pages import show_welcome_page, show_profile_page, show_placeholder_page

# This must be the first Streamlit command. It sets the browser tab text.
st.set_page_config(page_title="Unified Semantic AI", page_icon="💬", layout="centered")

MENU_ITEMS = ["Welcome", "Profile", "Accessibility", "Conversation Room", "Chat"]


def main():
    """Draw the navigation menu and show the page the user selected."""
    initialize_database()  # makes sure the tables exist (safe to repeat)
    st.sidebar.title("Unified Semantic AI")
    choice = st.sidebar.radio("Go to page", MENU_ITEMS)

    if choice == "Welcome":
        show_welcome_page()
    elif choice == "Profile":
        show_profile_page()
    elif choice == "Accessibility":
        show_placeholder_page("Accessibility", "Task 4")
    elif choice == "Conversation Room":
        show_placeholder_page("Conversation Room", "Task 5")
    elif choice == "Chat":
        show_placeholder_page("Chat", "Task 6")

    render_footer()


main()