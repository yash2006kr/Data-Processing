"""Page renderers for the 5 core sections of Student Performance Analytics."""

from __future__ import annotations

import html
import io
from typing import Any

import pandas as pd
import streamlit as st

from modules.data_cleaning import clean_student_dataframe, get_data_quality_summary
from modules.data_loader import (
    get_excel_sheet_names,
    load_sample_students,
    load_student_file,
)
from modules.performance_analysis import (
    compute_attendance_overview,
    compute_dashboard_kpis,
    compute_exam_results_breakdown,
    compute_performance_distribution,
    compute_student_summary,
    compute_subject_summary,
    filter_student_data,
    get_attention_students,
    get_student_detail_profile,
    get_top_students,
)
from modules.prediction import RISK_ORDER, run_academic_support_model
from modules.visualizations import (
    plot_attendance_trend,
    plot_attendance_vs_marks_seaborn,
    plot_exam_results_bar,
    plot_marks_distribution_seaborn,
    plot_performance_donut,
    plot_risk_distribution,
    plot_student_subject_bar,
    plot_subject_performance_bar,
)


def _initials(name: str) -> str:
    """Create 1-2 character avatar initials from a student's name."""
    parts = [p for p in str(name).strip().split() if p]
    if not parts:
        return "ST"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _kpi_card_html(
    label: str,
    value: str,
    subtitle: str,
    icon: str,
    icon_bg: str,
    icon_color: str,
    delta: float | int | None = None,
    delta_suffix: str = "",
) -> str:
    """Render a clean SaaS KPI card with optional real delta indicator."""
    delta_html = ""
    if delta is not None:
        cls = "delta-up" if delta >= 0 else "delta-down"
        arrow = "▲" if delta >= 0 else "▼"
        delta_html = f'<span class="{cls}">{arrow} {delta:+}{delta_suffix} vs prev year</span>'

    return f"""
    <div class="kpi-card">
        <div class="kpi-top">
            <span class="kpi-label">{html.escape(label)}</span>
            <span class="kpi-icon" style="background:{icon_bg};color:{icon_color};">{icon}</span>
        </div>
        <div class="kpi-value">{html.escape(value)}</div>
        <div class="kpi-foot">
            <span>{html.escape(subtitle)}</span>
            {delta_html}
        </div>
    </div>
    """


def _render_dashboard_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Render the clean 4-dropdown filter bar on the Dashboard page."""
    years = ["All"] + sorted(df["Academic_Year"].dropna().astype(str).unique().tolist(), reverse=True)
    classes = ["All"] + sorted(df["Class"].dropna().astype(str).unique().tolist())
    sections = ["All"] + sorted(df["Section"].dropna().astype(str).unique().tolist())
    subjects = ["All"] + sorted(df["Subject"].dropna().astype(str).unique().tolist())

    default_year_idx = 1 if len(years) > 1 else 0

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        sel_year = f1.selectbox("Academic Year", years, index=default_year_idx, key="dash_year")
        sel_class = f2.selectbox("Class / Grade", classes, key="dash_class")
        sel_section = f3.selectbox("Section", sections, key="dash_section")
        sel_subject = f4.selectbox("Subject", subjects, key="dash_subject")

    filtered = filter_student_data(
        df,
        academic_year=sel_year,
        class_name=sel_class,
        section=sel_section,
        subject=sel_subject,
    )
    return filtered, sel_year


# ---------------------------------------------------------------------------
# PAGE 1: DASHBOARD
# ---------------------------------------------------------------------------

def render_dashboard_page(
    df: pd.DataFrame,
    pass_threshold: float,
    attendance_threshold: float,
) -> None:
    """Render the primary two-column Student Performance Analytics dashboard."""
    filtered_df, sel_year = _render_dashboard_filters(df)

    if filtered_df.empty:
        st.warning("No student records match the selected filters. Adjust your filter selection above.")
        return

    sel_class = st.session_state.get("dash_class", "All")
    sel_section = st.session_state.get("dash_section", "All")
    sel_subject = st.session_state.get("dash_subject", "All")

    kpis = compute_dashboard_kpis(
        filtered_df=filtered_df,
        full_df=df,
        selected_year=sel_year,
        class_name=sel_class,
        section=sel_section,
        subject=sel_subject,
        pass_threshold=pass_threshold,
    )
    student_df = compute_student_summary(filtered_df, pass_threshold=pass_threshold)
    deltas = kpis["deltas"]

    # 4 Prominent KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        _kpi_card_html(
            "Total Students",
            f"{kpis['total_students']:,}",
            "Active enrolled students",
            "🎓",
            "#EFE9FA",
            "#5420B8",
            delta=deltas["students"],
        ),
        unsafe_allow_html=True,
    )
    k2.markdown(
        _kpi_card_html(
            "Average Marks",
            f"{kpis['avg_marks']:.1f}%",
            "Across filtered assessments",
            "📊",
            "#EBF4FD",
            "#3998ED",
            delta=deltas["marks"],
            delta_suffix="%",
        ),
        unsafe_allow_html=True,
    )
    k3.markdown(
        _kpi_card_html(
            "Average Attendance",
            f"{kpis['avg_attendance']:.1f}%",
            f"Threshold: {attendance_threshold:.0f}%",
            "🗓️",
            "#E8F8F0",
            "#22B573",
            delta=deltas["attendance"],
            delta_suffix="%",
        ),
        unsafe_allow_html=True,
    )
    k4.markdown(
        _kpi_card_html(
            "Pass Percentage",
            f"{kpis['pass_percentage']:.1f}%",
            f"Pass criteria: ≥ {pass_threshold:.0f}%",
            "✅",
            "#FEF4E6",
            "#F4A340",
            delta=deltas["pass_pct"],
            delta_suffix="%",
        ),
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # Desktop Two-Column Dashboard Layout
    left_col, right_col = st.columns([1.45, 1.0], gap="medium")

    with left_col:
        # 1. Student Performance Distribution
        with st.container(border=True):
            st.markdown('<p class="card-title">Student Performance Distribution</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Share of students across academic performance bands</p>', unsafe_allow_html=True)
            dist_df = compute_performance_distribution(student_df)
            d_chart, d_legend = st.columns([1.35, 1.0])
            with d_chart:
                st.plotly_chart(plot_performance_donut(dist_df), width="stretch", key="dash_donut")
            with d_legend:
                pill_map = {
                    "Excellent": "pill-green",
                    "Good": "pill-blue",
                    "Average": "pill-orange",
                    "Needs Improvement": "pill-red",
                }
                st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
                for _, r in dist_df.iterrows():
                    pcls = pill_map.get(r["Category"], "pill-blue")
                    st.markdown(
                        f"<div class='dist-row'>"
                        f"<span class='dist-label'>{r['Category']}</span>"
                        f"<span class='score-pill {pcls}'>{int(r['Students'])} ({r['Percentage']}%)</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

        # 2. Subject-wise Performance
        with st.container(border=True):
            h_col, c_sort, c_view = st.columns([1.6, 1.1, 1.0])
            with h_col:
                st.markdown('<p class="card-title">Subject-wise Performance</p>', unsafe_allow_html=True)
                st.markdown('<p class="card-subtitle">Average, highest, lowest, and pass rates by subject</p>', unsafe_allow_html=True)
            sort_by = c_sort.selectbox(
                "Sort Subjects",
                ["Highest Avg First", "Lowest Avg First", "Pass %"],
                label_visibility="collapsed",
                key="dash_subj_sort",
            )
            chart_view = c_view.selectbox(
                "Chart Style",
                ["Horizontal", "Grouped"],
                label_visibility="collapsed",
                key="dash_subj_style",
            )

            subj_df = compute_subject_summary(filtered_df, pass_threshold=pass_threshold)
            if sort_by == "Lowest Avg First":
                subj_df = subj_df.sort_values("Average_Marks", ascending=True)
            elif sort_by == "Pass %":
                subj_df = subj_df.sort_values("Pass_Percentage", ascending=False)

            st.plotly_chart(
                plot_subject_performance_bar(subj_df, orientation="h" if chart_view == "Horizontal" else "v"),
                width="stretch",
                key="dash_subj_bar",
            )

        # 3. Examination Results
        with st.container(border=True):
            ex_left, ex_right = st.columns([1.8, 1.0])
            with ex_left:
                st.markdown('<p class="card-title">Examination Results</p>', unsafe_allow_html=True)
                st.markdown('<p class="card-subtitle">Passed, requiring improvement, and failed students</p>', unsafe_allow_html=True)
            exam_options = ["All"] + sorted(filtered_df["Examination_Type"].dropna().astype(str).unique().tolist())
            sel_exam = ex_right.selectbox("Exam Filter", exam_options, label_visibility="collapsed", key="dash_exam")

            exam_source = filtered_df if sel_exam == "All" else filtered_df[filtered_df["Examination_Type"].astype(str) == sel_exam]
            exam_counts = compute_exam_results_breakdown(exam_source, pass_threshold=pass_threshold)
            st.plotly_chart(plot_exam_results_bar(exam_counts), width="stretch", key="dash_exam_bar")

        # 4. Attendance Overview
        with st.container(border=True):
            st.markdown('<p class="card-title">Attendance Overview</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Overall attendance health, trends, and low-attendance alerts</p>', unsafe_allow_html=True)
            att_info = compute_attendance_overview(filtered_df, student_df, attendance_threshold=attendance_threshold)
            a1, a2, a3 = st.columns(3)
            a1.metric("Overall Attendance", f"{att_info['overall_pct']:.1f}%")
            a2.metric(f"Good (≥ {attendance_threshold:.0f}%)", f"{att_info['good_count']}")
            a3.metric(f"Low (< {attendance_threshold:.0f}%)", f"{att_info['low_count']}")

            st.plotly_chart(
                plot_attendance_trend(att_info["trend"], att_info["class_attendance"], threshold=attendance_threshold),
                width="stretch",
                key="dash_att_trend",
            )
            if att_info["low_count"] > 0:
                low_names = ", ".join(att_info["low_students"]["Student_Name"].head(5).tolist())
                more = f" (+{att_info['low_count'] - 5} more)" if att_info["low_count"] > 5 else ""
                st.warning(f"{att_info['low_count']} student(s) below {attendance_threshold:.0f}% attendance: {low_names}{more}")

    with right_col:
        # 5. Top Performing Students
        with st.container(border=True):
            st.markdown('<p class="card-title">Top Performing Students</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Top 5 students ranked by average marks</p>', unsafe_allow_html=True)
            top_students = get_top_students(student_df, n=5)
            for _, row in top_students.iterrows():
                st.markdown(
                    f"""
                    <div class="student-row-card">
                        <div class="student-left">
                            <div class="avatar-circle">{_initials(row['Student_Name'])}</div>
                            <div style="min-width:0;">
                                <p class="student-name">{html.escape(str(row['Student_Name']))}</p>
                                <p class="student-meta">{html.escape(str(row['Student_ID']))} · {html.escape(str(row['Class']))}-{html.escape(str(row['Section']))}</p>
                            </div>
                        </div>
                        <div class="student-right">
                            <span class="score-pill pill-green">{row['Average_Marks_Pct']:.1f}%</span>
                            <p class="student-meta">Att: {row['Attendance_Percentage']:.1f}%</p>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # 6. Students Requiring Attention
        with st.container(border=True):
            st.markdown('<p class="card-title">Students Requiring Attention</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Flagged by marks, failed subjects, attendance, or trend</p>', unsafe_allow_html=True)
            flagged = get_attention_students(
                student_df,
                pass_threshold=pass_threshold,
                attendance_threshold=attendance_threshold,
            )
            if flagged.empty:
                st.success("All filtered students are currently meeting academic and attendance benchmarks.")
            else:
                for _, row in flagged.head(6).iterrows():
                    pcls = "pill-red" if row["Severity"] == "High" else "pill-orange"
                    st.markdown(
                        f"""
                        <div class="student-row-card">
                            <div class="student-left">
                                <div class="avatar-circle avatar-warn">{_initials(row['Student_Name'])}</div>
                                <div style="min-width:0;">
                                    <p class="student-name">{html.escape(str(row['Student_Name']))} <span style="font-weight:400;color:#85889A;">({html.escape(str(row['Student_ID']))})</span></p>
                                    <p class="student-meta">⚠️ {html.escape(str(row['Reason']))}</p>
                                </div>
                            </div>
                            <div class="student-right">
                                <span class="score-pill {pcls}">{row['Average_Marks_Pct']:.1f}%</span>
                                <p class="student-meta">Att: {row['Attendance_Percentage']:.1f}%</p>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                if len(flagged) > 6:
                    st.caption(f"Showing top 6 of {len(flagged)} flagged students. Open **Academic Support** for the full list.")

        # 7. Subject Performance Summary Table
        with st.container(border=True):
            st.markdown('<p class="card-title">Subject Performance Summary</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Marks range and pass percentage across subjects</p>', unsafe_allow_html=True)
            st.dataframe(
                subj_df[["Subject", "Average_Marks", "Highest_Marks", "Lowest_Marks", "Pass_Percentage"]].rename(
                    columns={
                        "Average_Marks": "Avg %",
                        "Highest_Marks": "High",
                        "Lowest_Marks": "Low",
                        "Pass_Percentage": "Pass %",
                    }
                ),
                width="stretch",
                hide_index=True,
            )


# ---------------------------------------------------------------------------
# PAGE 2: STUDENT DETAILS
# ---------------------------------------------------------------------------

def render_student_details_page(
    df: pd.DataFrame,
    pass_threshold: float,
    attendance_threshold: float,
) -> None:
    """Search and inspect an individual student's complete academic profile."""
    with st.container(border=True):
        st.markdown('<p class="card-title">Find a Student</p>', unsafe_allow_html=True)
        c1, c2 = st.columns([1.0, 2.0])
        classes = ["All"] + sorted(df["Class"].dropna().astype(str).unique().tolist())
        sel_cls = c1.selectbox("Filter by Class", classes, key="sd_class")
        search_q = c2.text_input("Search by Student ID or Name", placeholder="e.g. STU1001 or Aarav", key="sd_search")

    pool = df if sel_cls == "All" else df[df["Class"].astype(str) == sel_cls]
    roster = pool[["Student_ID", "Student_Name", "Class", "Section"]].drop_duplicates().sort_values("Student_ID")

    if search_q.strip():
        q = search_q.strip()
        mask = (
            roster["Student_ID"].astype(str).str.contains(q, case=False, na=False)
            | roster["Student_Name"].astype(str).str.contains(q, case=False, na=False)
        )
        roster = roster[mask]

    if roster.empty:
        st.warning("No matching students found.")
        return

    labels = {
        f"{r['Student_ID']} — {r['Student_Name']} ({r['Class']}-{r['Section']})": str(r["Student_ID"])
        for _, r in roster.iterrows()
    }
    chosen_label = st.selectbox("Select Student", list(labels.keys()), key="sd_select")
    chosen_id = labels[chosen_label]

    profile = get_student_detail_profile(
        df,
        student_id=chosen_id,
        pass_threshold=pass_threshold,
        attendance_threshold=attendance_threshold,
    )
    if not profile:
        st.warning("Student profile unavailable.")
        return

    s = profile["summary"]
    status_pill = "pill-green" if s["Pass_Status"] == "Passed" else "pill-red"

    # Student Overview KPI row
    o1, o2, o3, o4 = st.columns(4)
    o1.markdown(
        _kpi_card_html("Student", str(s["Student_Name"]), f"{s['Student_ID']} · {s['Class']}-{s['Section']}", "🧑‍🎓", "#EFE9FA", "#5420B8"),
        unsafe_allow_html=True,
    )
    o2.markdown(
        _kpi_card_html("Total / Avg Marks", f"{s['Average_Marks_Pct']:.1f}%", f"{s['Total_Marks']:.0f} / {s['Max_Total_Marks']:.0f} total", "📝", "#EBF4FD", "#3998ED"),
        unsafe_allow_html=True,
    )
    o3.markdown(
        _kpi_card_html("Attendance", f"{s['Attendance_Percentage']:.1f}%", "Good standing" if s["Attendance_Percentage"] >= attendance_threshold else f"Below {attendance_threshold:.0f}% target", "🗓️", "#E8F8F0", "#22B573"),
        unsafe_allow_html=True,
    )
    o4.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-top">
                <span class="kpi-label">Academic Status</span>
                <span class="kpi-icon" style="background:#FEF4E6;color:#F4A340;">🏅</span>
            </div>
            <div style="margin:0.35rem 0;"><span class="score-pill {status_pill}" style="font-size:1rem;padding:0.35rem 0.85rem;">{html.escape(str(s['Pass_Status']))}</span></div>
            <div class="kpi-foot"><span>Tier: {html.escape(str(s['Performance_Category']))}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([1.35, 1.0], gap="medium")
    with c_left:
        with st.container(border=True):
            st.markdown('<p class="card-title">Individual Subject Performance</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Average percentage score compared against pass threshold</p>', unsafe_allow_html=True)
            st.plotly_chart(
                plot_student_subject_bar(profile["subject_breakdown"], pass_threshold=pass_threshold),
                width="stretch",
                key="sd_subj_bar",
            )

    with c_right:
        with st.container(border=True):
            st.markdown('<p class="card-title">Performance Analysis</p>', unsafe_allow_html=True)
            best_name, best_score = profile["best_subject"]
            worst_name, worst_score = profile["worst_subject"]
            st.write(f"**Highest-Scoring Subject:** {best_name} ({best_score:.1f}%)")
            st.write(f"**Lowest-Scoring Subject:** {worst_name} ({worst_score:.1f}%)")
            st.write(f"**Average Performance:** {s['Average_Marks_Pct']:.1f}% ({s['Performance_Category']})")
            att_status = "Healthy" if s["Attendance_Percentage"] >= attendance_threshold else "Needs Monitoring"
            st.write(f"**Attendance Status:** {s['Attendance_Percentage']:.1f}% — {att_status}")

        with st.container(border=True):
            st.markdown('<p class="card-title">Academic Support Recommendations</p>', unsafe_allow_html=True)
            st.markdown('<p class="card-subtitle">Explainable recommendations derived from marks & attendance</p>', unsafe_allow_html=True)
            for rec in profile["recommendations"]:
                st.markdown(f"- {rec}")

    with st.container(border=True):
        st.markdown('<p class="card-title">Detailed Assessment Records</p>', unsafe_allow_html=True)
        cols = ["Academic_Year", "Examination_Type", "Subject", "Marks_Obtained", "Maximum_Marks", "Score_Percentage", "Attendance_Percentage"]
        display_cols = [c for c in cols if c in profile["exam_records"].columns]
        st.dataframe(profile["exam_records"][display_cols], width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 3: PERFORMANCE ANALYSIS
# ---------------------------------------------------------------------------

def render_performance_analysis_page(
    df: pd.DataFrame,
    pass_threshold: float,
    attendance_threshold: float,
) -> None:
    """Subject-wise, class-wise, and statistical performance exploration."""
    filtered_df, _ = _render_dashboard_filters(df)
    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        return

    student_df = compute_student_summary(filtered_df, pass_threshold=pass_threshold)
    subj_df = compute_subject_summary(filtered_df, pass_threshold=pass_threshold)

    tab_subj, tab_stat, tab_roster = st.tabs(
        ["Subject & Class Breakdown", "Statistical Charts (Seaborn & Matplotlib)", "Student Marks Table"]
    )

    with tab_subj:
        c1, c2 = st.columns([1.2, 1.0], gap="medium")
        with c1:
            with st.container(border=True):
                st.markdown('<p class="card-title">Subject Grouped Comparison</p>', unsafe_allow_html=True)
                st.markdown('<p class="card-subtitle">Average, highest, and lowest percentage scores per subject</p>', unsafe_allow_html=True)
                st.plotly_chart(plot_subject_performance_bar(subj_df, orientation="v"), width="stretch", key="pa_subj_grouped")
        with c2:
            with st.container(border=True):
                st.markdown('<p class="card-title">Subject Metrics Summary</p>', unsafe_allow_html=True)
                st.dataframe(subj_df, width="stretch", hide_index=True)

        class_summary = (
            filtered_df.groupby(["Class", "Section"], as_index=False)
            .agg(
                Students=("Student_ID", "nunique"),
                Average_Marks=("Score_Percentage", "mean"),
                Average_Attendance=("Attendance_Percentage", "mean"),
            )
        )
        class_summary["Average_Marks"] = class_summary["Average_Marks"].round(1)
        class_summary["Average_Attendance"] = class_summary["Average_Attendance"].round(1)
        with st.container(border=True):
            st.markdown('<p class="card-title">Class & Section Comparison</p>', unsafe_allow_html=True)
            st.dataframe(class_summary, width="stretch", hide_index=True)

    with tab_stat:
        s1, s2 = st.columns(2, gap="medium")
        with s1:
            with st.container(border=True):
                st.markdown('<p class="card-title">Subject Score Distribution</p>', unsafe_allow_html=True)
                fig_box = plot_marks_distribution_seaborn(filtered_df)
                st.pyplot(fig_box, width="stretch", clear_figure=True)
        with s2:
            with st.container(border=True):
                st.markdown('<p class="card-title">Attendance vs Average Marks</p>', unsafe_allow_html=True)
                fig_scatter = plot_attendance_vs_marks_seaborn(student_df, attendance_threshold=attendance_threshold)
                st.pyplot(fig_scatter, width="stretch", clear_figure=True)

    with tab_roster:
        with st.container(border=True):
            st.markdown('<p class="card-title">Processed Student Performance Roster</p>', unsafe_allow_html=True)
            st.dataframe(student_df, width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 4: ACADEMIC SUPPORT
# ---------------------------------------------------------------------------

def render_academic_support_page(
    df: pd.DataFrame,
    pass_threshold: float,
    attendance_threshold: float,
) -> None:
    """Academic Support Prediction using rule-based indicators & validated Scikit-learn."""
    student_df = compute_student_summary(df, pass_threshold=pass_threshold)
    if student_df.empty:
        st.warning("No student records available.")
        return

    with st.container(border=True):
        st.markdown('<p class="card-title">Academic Support Prediction</p>', unsafe_allow_html=True)
        st.info(
            "**Decision-Support Notice:** Risk categories (*Low Risk*, *Moderate Risk*, *High Risk*) are "
            "early-warning indicators designed to assist educators with mentoring—not definitive judgments about students."
        )
        c1, c2 = st.columns([1.2, 2.0])
        algo = c1.selectbox(
            "Prediction Method",
            ["Decision Tree", "Logistic Regression", "Rule-Based Only"],
            key="as_algo",
        )
        classes = ["All"] + sorted(df["Class"].dropna().astype(str).unique().tolist())
        sel_cls = c2.selectbox("Filter Students by Class", classes, key="as_class")

    scope_df = df if sel_cls == "All" else df[df["Class"].astype(str) == sel_cls]
    scope_students = compute_student_summary(scope_df, pass_threshold=pass_threshold)

    if algo == "Rule-Based Only":
        result = run_academic_support_model(
            pd.DataFrame(),
            scope_students,
            pass_threshold=pass_threshold,
            attendance_threshold=attendance_threshold,
        )
    else:
        result = run_academic_support_model(
            df,
            scope_students,
            algorithm=algo,
            pass_threshold=pass_threshold,
            attendance_threshold=attendance_threshold,
        )

    pred_df = result["predictions"]
    counts = pred_df["Risk_Category"].value_counts()

    r1, r2, r3, r4 = st.columns(4)
    r1.markdown(
        _kpi_card_html("Low Risk", f"{int(counts.get('Low Risk', 0))}", "On track academically", "🟢", "#E8F8F0", "#22B573"),
        unsafe_allow_html=True,
    )
    r2.markdown(
        _kpi_card_html("Moderate Risk", f"{int(counts.get('Moderate Risk', 0))}", "Monitor & guide", "🟠", "#FEF4E6", "#F4A340"),
        unsafe_allow_html=True,
    )
    r3.markdown(
        _kpi_card_html("High Risk", f"{int(counts.get('High Risk', 0))}", "Priority mentoring", "🔴", "#FDECEE", "#E65A65"),
        unsafe_allow_html=True,
    )
    acc_text = f"{result['validation_accuracy']}%" if result["validation_accuracy"] is not None else "Rule-Based"
    r4.markdown(
        _kpi_card_html("Model Validation", acc_text, result["mode"], "🤖", "#EFE9FA", "#5420B8"),
        unsafe_allow_html=True,
    )

    st.caption(result["reason"])

    left_col, right_col = st.columns([1.0, 1.3], gap="medium")
    with left_col:
        with st.container(border=True):
            st.markdown('<p class="card-title">Risk Distribution</p>', unsafe_allow_html=True)
            st.plotly_chart(plot_risk_distribution(pred_df), width="stretch", key="as_risk_donut")

        if result["ml_used"] and not result["feature_importance"].empty:
            with st.container(border=True):
                st.markdown('<p class="card-title">Key Risk Drivers (Model Feature Importance)</p>', unsafe_allow_html=True)
                st.dataframe(result["feature_importance"], width="stretch", hide_index=True)

    with right_col:
        with st.container(border=True):
            st.markdown('<p class="card-title">Students Requiring Support & Contributing Factors</p>', unsafe_allow_html=True)
            risk_filter = st.multiselect("Show Risk Categories", RISK_ORDER, default=["High Risk", "Moderate Risk"], key="as_risk_filter")
            view_df = pred_df[pred_df["Risk_Category"].isin(risk_filter)] if risk_filter else pred_df
            st.dataframe(view_df, width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 5: DATA MANAGEMENT
# ---------------------------------------------------------------------------

def render_data_management_page(
    df: pd.DataFrame,
    pass_threshold: float,
) -> None:
    """Upload CSV/Excel datasets, inspect data quality, and export reports."""
    up_left, up_right = st.columns([1.2, 1.0], gap="medium")

    with up_left:
        with st.container(border=True):
            st.markdown('<p class="card-title">Upload Student Dataset (CSV or Excel)</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="card-subtitle">Supports long-format marks, wide subject columns, or separate marks & attendance files.</p>',
                unsafe_allow_html=True,
            )
            marks_file = st.file_uploader("Upload Student Marks File (.csv, .xlsx, .xls)", type=["csv", "xlsx", "xls"], key="dm_marks_up")
            att_file = st.file_uploader("Optional: Upload Separate Attendance File (.csv, .xlsx, .xls)", type=["csv", "xlsx", "xls"], key="dm_att_up")

            sheet_name: str | int = 0
            if marks_file is not None:
                try:
                    sheets = get_excel_sheet_names(marks_file)
                    if len(sheets) > 1:
                        sheet_name = st.selectbox("Select Excel Worksheet", sheets, key="dm_sheet")
                    elif len(sheets) == 1:
                        sheet_name = sheets[0]
                except Exception as exc:
                    st.error(f"Could not inspect Excel workbook: {exc}")

            b1, b2 = st.columns(2)
            if b1.button("Load & Clean Uploaded Dataset", type="primary", disabled=marks_file is None, width="stretch"):
                try:
                    with st.spinner("Validating, mapping columns, and cleaning records..."):
                        raw_df, meta = load_student_file(marks_file, sheet_name=sheet_name, attendance_file=att_file)
                        cleaned_df, notes = clean_student_dataframe(raw_df)
                    st.session_state["student_df"] = cleaned_df
                    st.session_state["data_meta"] = meta
                    st.session_state["cleaning_notes"] = notes
                    st.success(f"Loaded {len(cleaned_df):,} cleaned records from '{meta['source_name']}'.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Upload error: {exc}")

            if b2.button("Restore Built-in Sample Dataset", width="stretch"):
                raw_df, meta = load_sample_students()
                cleaned_df, notes = clean_student_dataframe(raw_df)
                st.session_state["student_df"] = cleaned_df
                st.session_state["data_meta"] = meta
                st.session_state["cleaning_notes"] = notes
                st.success("Restored built-in sample student dataset.")
                st.rerun()

    with up_right:
        with st.container(border=True):
            st.markdown('<p class="card-title">Dataset Quality Summary</p>', unsafe_allow_html=True)
            meta = st.session_state.get("data_meta", {})
            st.caption(f"Active Dataset: **{meta.get('source_name', 'Built-in Sample Dataset')}**")

            q1, q2, q3 = st.columns(3)
            q1.metric("Rows", f"{len(df):,}")
            q2.metric("Columns", f"{len(df.columns)}")
            q3.metric("Missing Cells", f"{int(df.isnull().sum().sum())}")

            st.markdown("**Data Cleaning Log:**")
            for note in st.session_state.get("cleaning_notes", []):
                st.write(f"• {note}")

    with st.container(border=True):
        st.markdown('<p class="card-title">Column Schema, Data Types & Missing Values</p>', unsafe_allow_html=True)
        st.dataframe(get_data_quality_summary(df), width="stretch", hide_index=True)

    with st.container(border=True):
        st.markdown('<p class="card-title">Dataset Preview & Downloads</p>', unsafe_allow_html=True)
        st.dataframe(df.head(50), width="stretch", hide_index=True)

        student_report = compute_student_summary(df, pass_threshold=pass_threshold)
        excel_buf = io.BytesIO()
        with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
            student_report.to_excel(writer, index=False, sheet_name="Student_Report")
            df.to_excel(writer, index=False, sheet_name="Cleaned_Records")

        d1, d2, d3 = st.columns(3)
        d1.download_button(
            "Download Cleaned Dataset (.csv)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="cleaned_student_records.csv",
            mime="text/csv",
            width="stretch",
        )
        d2.download_button(
            "Download Student Report (.csv)",
            data=student_report.to_csv(index=False).encode("utf-8"),
            file_name="student_performance_report.csv",
            mime="text/csv",
            width="stretch",
        )
        d3.download_button(
            "Download Excel Report (.xlsx)",
            data=excel_buf.getvalue(),
            file_name="student_performance_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
