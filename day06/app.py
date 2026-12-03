"""Student Performance Analytics — Main Streamlit Application."""

from __future__ import annotations

import datetime
from pathlib import Path

import streamlit as st

from modules.data_cleaning import clean_student_dataframe
from modules.data_loader import load_sample_students
from modules.pages import (
    render_academic_support_page,
    render_dashboard_page,
    render_data_management_page,
    render_performance_analysis_page,
    render_student_details_page,
)

APP_DIR = Path(__file__).resolve().parent
CSS_PATH = APP_DIR / "assets" / "style.css"


def _inject_dark_override(dark_mode: bool) -> None:
    """Apply optional soft slate dark theme override with accessible high-contrast text."""
    if dark_mode:
        st.markdown(
            """
            <style>
            .stApp { background-color: #141625; color: #F1F3FA; }
            section[data-testid="stSidebar"] {
                background-color: #1B1E32 !important;
                border-right-color: #2B2F4A !important;
            }
            section[data-testid="stSidebar"] h1,
            section[data-testid="stSidebar"] h2,
            section[data-testid="stSidebar"] h3,
            section[data-testid="stSidebar"] p,
            section[data-testid="stSidebar"] span,
            section[data-testid="stSidebar"] label,
            section[data-testid="stSidebar"] div[data-testid="stCaptionContainer"] {
                color: #F1F3FA !important;
            }
            .stApp [data-testid="stWidgetLabel"] p,
            .stApp [data-testid="stMarkdownContainer"] p,
            .stApp [data-testid="stMarkdownContainer"] li,
            .stApp [data-testid="stMarkdownContainer"] h1,
            .stApp [data-testid="stMarkdownContainer"] h2,
            .stApp [data-testid="stMarkdownContainer"] h3,
            .stApp [data-testid="stCaptionContainer"] p,
            .stApp [data-testid="stMetricLabel"] p,
            .stApp [data-testid="stMetricValue"] {
                color: #F1F3FA !important;
            }
            .top-header-card, .kpi-card, div[data-testid="stVerticalBlockBorderWrapper"],
            div[data-testid="stMetric"] {
                background-color: #1E2136 !important;
                border-color: #2D3250 !important;
                color: #F1F3FA !important;
            }
            .brand-icon {
                background: #2C244D !important;
                border-color: #463A7A !important;
                color: #C7B2FF !important;
            }
            .brand-title, .card-title, .kpi-value, .student-name, .dist-label {
                color: #F1F3FA !important;
            }
            .brand-subtitle, .card-subtitle, .kpi-label, .kpi-foot, .student-meta {
                color: #A2A7C4 !important;
            }
            .dist-row { border-bottom-color: #2D3250 !important; }
            .student-row-card { background-color: #252942 !important; border-color: #323759 !important; }
            .meta-pill { background-color: #252942 !important; border-color: #323759 !important; color: #F1F3FA !important; }
            .meta-pill.accent { background-color: #2C244D !important; border-color: #463A7A !important; color: #D4C4FF !important; }
            .stApp [data-baseweb="select"] > div,
            .stApp input[type="text"],
            .stApp button[kind="secondary"] {
                background-color: #252942 !important;
                border-color: #383E63 !important;
                color: #F1F3FA !important;
            }
            .stApp button[data-baseweb="tab"] p {
                color: #CBD2EB !important;
            }
            .stApp button[data-baseweb="tab"][aria-selected="true"] p {
                color: #C7B2FF !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )


def _init_session_state() -> None:
    """Load and clean the default sample dataset on initial startup."""
    if "student_df" not in st.session_state:
        raw_df, meta = load_sample_students()
        cleaned_df, notes = clean_student_dataframe(raw_df)
        st.session_state["student_df"] = cleaned_df
        st.session_state["data_meta"] = meta
        st.session_state["cleaning_notes"] = notes
        st.session_state["last_updated"] = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")


def _render_top_header(df) -> bool:
    """Render compact SaaS top navigation bar with academic year, timestamp, refresh & theme."""
    years = sorted(df["Academic_Year"].dropna().astype(str).unique().tolist())
    current_ay = years[-1] if years else "2025-26"
    last_updated = st.session_state.get("last_updated", datetime.datetime.now().strftime("%d %b %Y, %I:%M %p"))

    h_left, h_ctrl1, h_ctrl2 = st.columns([3.7, 0.9, 0.9], vertical_alignment="center")
    with h_left:
        st.markdown(
            f"""
            <div class="top-header-card" style="margin-bottom:0;">
                <div class="brand-group">
                    <div class="brand-icon">🎓</div>
                    <div>
                        <p class="brand-title">Student Performance Analytics</p>
                        <p class="brand-subtitle">Academic Insights Dashboard</p>
                    </div>
                </div>
                <div class="header-meta-group">
                    <span class="meta-pill accent">AY {current_ay}</span>
                    <span class="meta-pill">Updated: {last_updated}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h_ctrl1:
        if st.button("🔄 Refresh", width="stretch"):
            st.session_state["last_updated"] = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
            st.rerun()
    with h_ctrl2:
        dark_mode = st.toggle("Dark UI", value=False, key="theme_toggle")

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    return dark_mode


def main() -> None:
    """Application entrypoint: configure page, render navigation, and dispatch views."""
    st.set_page_config(
        page_title="Student Performance Analytics | Academic Insights",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_session_state()
    if CSS_PATH.is_file():
        st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

    # Sidebar Navigation (strictly the 5 focused pages)
    st.sidebar.markdown("### 🎓 Navigation")
    pages = [
        "Dashboard",
        "Student Details",
        "Performance Analysis",
        "Academic Support",
        "Data Management",
    ]
    selected_page = st.sidebar.radio("Go to", pages, label_visibility="collapsed", key="nav_page")

    st.sidebar.divider()
    st.sidebar.markdown("### ⚙️ Academic Criteria")
    pass_threshold = float(st.sidebar.slider("Pass Mark (%)", min_value=30, max_value=60, value=40, step=5))
    attendance_threshold = float(st.sidebar.slider("Min Attendance (%)", min_value=60, max_value=90, value=75, step=5))

    df = st.session_state["student_df"]
    st.sidebar.divider()
    st.sidebar.caption(
        f"**Active Records:** {len(df):,}\n\n"
        f"**Students:** {df['Student_ID'].nunique():,}\n\n"
        f"**Subjects:** {df['Subject'].nunique():,}"
    )

    dark_mode = _render_top_header(df)
    _inject_dark_override(dark_mode)

    if selected_page == "Dashboard":
        render_dashboard_page(df, pass_threshold=pass_threshold, attendance_threshold=attendance_threshold)
    elif selected_page == "Student Details":
        render_student_details_page(df, pass_threshold=pass_threshold, attendance_threshold=attendance_threshold)
    elif selected_page == "Performance Analysis":
        render_performance_analysis_page(df, pass_threshold=pass_threshold, attendance_threshold=attendance_threshold)
    elif selected_page == "Academic Support":
        render_academic_support_page(df, pass_threshold=pass_threshold, attendance_threshold=attendance_threshold)
    elif selected_page == "Data Management":
        render_data_management_page(df, pass_threshold=pass_threshold)


if __name__ == "__main__":
    main()
