"""Turns the saved accessibility settings into page styling (CSS)."""

import streamlit as st

from storage.database import get_profile

# How much bigger than normal the text should be, in percent.
TEXT_SIZE_PERCENT = {"normal": 100, "large": 125, "extra_large": 150}


def build_css(text_size, high_contrast):
    """Build the style rules for the chosen settings.

    Input:  text_size     - "normal", "large" or "extra_large"
            high_contrast - True or False
    Output: a text string of CSS rules. It is empty if nothing needs changing.
    """
    rules = []

    percent = TEXT_SIZE_PERCENT.get(text_size, 100)
    if percent != 100:
        rules.append(f"html {{ font-size: {percent}% !important; }}")
        rules.append(
            ".stApp p, .stApp li, .stApp label, .stApp input, "
            ".stApp textarea, .stApp button "
            "{ font-size: 1rem !important; }"
        )

    if high_contrast:
        rules.append(
            ".stApp, [data-testid='stSidebar'] "
            "{ background-color: #000000 !important; }"
        )
        rules.append("[data-testid='stSidebar'] { border-right: 2px solid #ffffff; }")
        rules.append(
            ".stApp, .stApp p, .stApp li, .stApp label, .stApp span, "
            ".stApp h1, .stApp h2, .stApp h3, .stApp div "
            "{ color: #ffffff !important; }"
        )
        rules.append(
            ".stApp input, .stApp textarea, .stApp div[data-baseweb='select'] > div "
            "{ background-color: #000000 !important; color: #ffffff !important; "
            "border: 2px solid #ffff00 !important; }"
        )
        rules.append(
            ".stApp button, .stApp button p "
            "{ background-color: #000000 !important; color: #ffff00 !important; }"
        )
        rules.append(".stApp button { border: 2px solid #ffff00 !important; }")
        rules.append(
            "[data-testid='stAlert'] "
            "{ background-color: #000000 !important; border: 2px solid #ffffff !important; }"
        )
        rules.append(
            "[data-baseweb='popover'], [data-baseweb='menu'] "
            "{ background-color: #000000 !important; color: #ffffff !important; }"
        )
        rules.append(
            "[data-testid='stCaptionContainer'], [data-testid='stCaptionContainer'] * "
            "{ color: #ffffff !important; opacity: 1 !important; }"
        )

    return "\n".join(rules)


def apply_accessibility_settings():
    """Apply the current user's saved settings to the whole page.

    Input:  none (reads the current user ID from st.session_state)
    Output: nothing returned. If there is no current user, the default look is used.
    """
    user_id = st.session_state.get("current_user_id")
    if user_id is None:
        return

    profile = get_profile(user_id)
    if profile is None:
        return

    css = build_css(profile["text_size"], profile["high_contrast"])
    if css:
        # unsafe_allow_html is used ONLY for our own style rules above,
        # never for text that a user typed.
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)