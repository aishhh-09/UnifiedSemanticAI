"""Reusable interface pieces shared by all pages."""

import streamlit as st


def render_header(title, subtitle=""):
    """Show a page title and an optional subtitle.

    Input:  title (text), subtitle (text, optional)
    Output: nothing returned; it draws on the page.
    """
    st.title(title)
    if subtitle:
        st.caption(subtitle)
    st.divider()


def render_footer():
    """Show a small footer at the bottom of every page.

    Input:  none
    Output: nothing returned; it draws on the page.
    """
    st.divider()
    st.caption("Unified Semantic AI - Adaptive communication and accessibility")