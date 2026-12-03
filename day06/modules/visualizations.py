"""Plotly, Matplotlib, and Seaborn visualizations styled for the SaaS analytics palette."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import streamlit as st

PALETTE = {
    "purple": "#5420B8",
    "purple_soft": "#7953D2",
    "blue": "#3998ED",
    "green": "#22B573",
    "orange": "#F4A340",
    "red": "#E65A65",
    "text": "#25263A",
    "muted": "#85889A",
    "border": "#E5E7F0",
}

TIER_COLORS = {
    "Excellent": PALETTE["green"],
    "Good": PALETTE["blue"],
    "Average": PALETTE["orange"],
    "Needs Improvement": PALETTE["red"],
}

RESULT_COLORS = {
    "Passed": PALETTE["green"],
    "Requiring Improvement": PALETTE["orange"],
    "Failed": PALETTE["red"],
}

RISK_COLORS = {
    "Low Risk": PALETTE["green"],
    "Moderate Risk": PALETTE["orange"],
    "High Risk": PALETTE["red"],
}


def _apply_plotly_theme(fig: go.Figure, title: str = "", height: int = 340) -> go.Figure:
    """Apply clean SaaS card typography, subtle gridlines, and light/dark adaptation."""
    dark = bool(st.session_state.get("theme_toggle", False))
    text_color = "#F1F3FA" if dark else PALETTE["text"]
    muted_color = "#A2A7C4" if dark else PALETTE["muted"]
    border_color = "#2D3250" if dark else PALETTE["border"]

    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=text_color), x=0.01) if title else None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=text_color, size=12),
        height=height,
        margin=dict(t=42 if title else 20, b=36, l=36, r=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(color=text_color),
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor=border_color, tickfont=dict(color=muted_color))
    fig.update_yaxes(gridcolor=border_color, zeroline=False, tickfont=dict(color=muted_color))
    return fig


def plot_performance_donut(dist_df: pd.DataFrame) -> go.Figure:
    """Interactive donut chart for Student Performance Distribution."""
    non_empty = dist_df[dist_df["Students"] > 0]
    if non_empty.empty:
        non_empty = dist_df

    fig = px.pie(
        non_empty,
        names="Category",
        values="Students",
        color="Category",
        color_discrete_map=TIER_COLORS,
        hole=0.58,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+value",
        hovertemplate="<b>%{label}</b><br>Students: %{value}<br>Share: %{percent}<extra></extra>",
    )
    return _apply_plotly_theme(fig, height=330)


def plot_subject_performance_bar(subject_df: pd.DataFrame, orientation: str = "h") -> go.Figure:
    """Subject-wise bar chart comparing Average, Highest, and Lowest marks."""
    plot_df = subject_df.sort_values("Average_Marks", ascending=(orientation == "h"))
    if orientation == "h":
        fig = px.bar(
            plot_df,
            x="Average_Marks",
            y="Subject",
            orientation="h",
            text="Average_Marks",
            color="Average_Marks",
            color_continuous_scale=[[0, PALETTE["purple_soft"]], [1, PALETTE["purple"]]],
            hover_data=["Highest_Marks", "Lowest_Marks", "Pass_Percentage"],
            labels={"Average_Marks": "Average Marks (%)", "Subject": ""},
        )
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(range=[0, 108])
    else:
        melted = plot_df.melt(
            id_vars=["Subject"],
            value_vars=["Average_Marks", "Highest_Marks", "Lowest_Marks"],
            var_name="Metric",
            value_name="Score",
        )
        metric_labels = {
            "Average_Marks": "Average (%)",
            "Highest_Marks": "Highest (%)",
            "Lowest_Marks": "Lowest (%)",
        }
        melted["Metric"] = melted["Metric"].map(metric_labels)
        fig = px.bar(
            melted,
            x="Subject",
            y="Score",
            color="Metric",
            barmode="group",
            color_discrete_map={
                "Average (%)": PALETTE["purple"],
                "Highest (%)": PALETTE["blue"],
                "Lowest (%)": PALETTE["orange"],
            },
            labels={"Score": "Marks (%)", "Subject": ""},
        )
        fig.update_yaxes(range=[0, 108])

    return _apply_plotly_theme(fig, height=340)


def plot_exam_results_bar(exam_counts_df: pd.DataFrame) -> go.Figure:
    """Stacked bar chart for Passed, Requiring Improvement, and Failed students by exam."""
    fig = px.bar(
        exam_counts_df,
        x="Examination_Type",
        y="Students",
        color="Result_Status",
        barmode="stack",
        text_auto=True,
        color_discrete_map=RESULT_COLORS,
        category_orders={"Result_Status": ["Passed", "Requiring Improvement", "Failed"]},
        labels={"Examination_Type": "Examination", "Students": "Number of Students", "Result_Status": "Status"},
    )
    return _apply_plotly_theme(fig, height=320)


def plot_attendance_trend(
    trend_df: pd.DataFrame,
    class_att_df: pd.DataFrame,
    threshold: float = 75.0,
) -> go.Figure:
    """Render chronological attendance line chart if dated data exists, else class-wise bar."""
    if not trend_df.empty and trend_df["Exam_Date"].nunique() >= 2:
        agg_trend = trend_df.groupby("Exam_Date", as_index=False)["Attendance_Percentage"].mean()
        fig = px.line(
            agg_trend,
            x="Exam_Date",
            y="Attendance_Percentage",
            markers=True,
            labels={"Exam_Date": "Assessment Date", "Attendance_Percentage": "Attendance (%)"},
        )
        fig.update_traces(line=dict(color=PALETTE["blue"], width=3), marker=dict(size=8, color=PALETTE["purple"]))
    else:
        fig = px.bar(
            class_att_df,
            x="Class",
            y="Average_Attendance",
            text="Average_Attendance",
            labels={"Class": "Class / Grade", "Average_Attendance": "Attendance (%)"},
        )
        fig.update_traces(marker_color=PALETTE["blue"], texttemplate="%{text:.1f}%", textposition="outside")

    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color=PALETTE["red"],
        annotation_text=f"Threshold ({threshold:.0f}%)",
        annotation_position="top left",
    )
    fig.update_yaxes(range=[0, 108])
    return _apply_plotly_theme(fig, height=310)


def plot_student_subject_bar(subj_df: pd.DataFrame, pass_threshold: float = 40.0) -> go.Figure:
    """Bar chart showing an individual student's scores across every subject."""
    plot_df = subj_df.copy()
    plot_df["Tier"] = plot_df["Average_Score"].apply(
        lambda v: "Excellent" if v >= 85 else ("Good" if v >= 70 else ("Average" if v >= pass_threshold else "Needs Improvement"))
    )
    fig = px.bar(
        plot_df,
        x="Subject",
        y="Average_Score",
        color="Tier",
        color_discrete_map=TIER_COLORS,
        text="Average_Score",
        labels={"Average_Score": "Marks (%)", "Subject": ""},
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.add_hline(y=pass_threshold, line_dash="dash", line_color=PALETTE["red"], annotation_text="Pass Mark")
    fig.update_yaxes(range=[0, 108])
    return _apply_plotly_theme(fig, height=330)


def plot_risk_distribution(risk_df: pd.DataFrame) -> go.Figure:
    """Donut chart summarizing Low, Moderate, and High academic support risk counts."""
    counts = risk_df["Risk_Category"].value_counts().reindex(["Low Risk", "Moderate Risk", "High Risk"], fill_value=0).reset_index()
    counts.columns = ["Risk_Category", "Students"]
    fig = px.pie(
        counts,
        names="Risk_Category",
        values="Students",
        color="Risk_Category",
        color_discrete_map=RISK_COLORS,
        hole=0.56,
    )
    fig.update_traces(textposition="inside", textinfo="percent+value")
    return _apply_plotly_theme(fig, height=310)


def plot_marks_distribution_seaborn(df: pd.DataFrame) -> plt.Figure:
    """Matplotlib + Seaborn boxplot & strip distribution of scores across subjects."""
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    sns.boxplot(
        data=df,
        x="Subject",
        y="Score_Percentage",
        hue="Subject",
        palette="Purples",
        legend=False,
        ax=ax,
    )
    ax.set_title("Subject-wise Score Spread (Seaborn Boxplot)", fontsize=12, color=PALETTE["text"], pad=10)
    ax.set_xlabel("")
    ax.set_ylabel("Score (%)", color=PALETTE["text"])
    ax.set_ylim(0, 105)
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    return fig


def plot_attendance_vs_marks_seaborn(student_df: pd.DataFrame, attendance_threshold: float = 75.0) -> plt.Figure:
    """Matplotlib + Seaborn scatter plot linking student attendance to average marks."""
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    sns.scatterplot(
        data=student_df,
        x="Attendance_Percentage",
        y="Average_Marks_Pct",
        hue="Performance_Category",
        palette=TIER_COLORS,
        s=85,
        alpha=0.88,
        ax=ax,
    )
    ax.axvline(attendance_threshold, color=PALETTE["red"], linestyle="--", linewidth=1.3, label=f"{attendance_threshold:.0f}% Attendance")
    ax.set_title("Attendance vs Average Marks Correlation", fontsize=12, color=PALETTE["text"], pad=10)
    ax.set_xlabel("Attendance (%)", color=PALETTE["text"])
    ax.set_ylabel("Average Marks (%)", color=PALETTE["text"])
    ax.set_xlim(40, 102)
    ax.set_ylim(0, 105)
    ax.legend(loc="lower right", frameon=True, fontsize=8)
    fig.tight_layout()
    return fig
