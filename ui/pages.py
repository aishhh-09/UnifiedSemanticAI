"""Page content for the Unified Semantic AI application."""

import streamlit as st

from ui.components import render_header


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


def show_placeholder_page(title, task_label):
    """Show a temporary page for a feature that is not built yet.

    Input:  title (text), task_label (text such as "Task 3")
    Output: nothing returned; it draws on the page.
    """
    render_header(title)
    st.info(f"Notice: this page is not available yet. It will be built in {task_label}.")