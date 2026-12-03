"""Core student, subject, examination, and attendance analysis calculations."""

from __future__ import annotations

from typing import Any, Optional

import numpy as np
import pandas as pd

TIER_ORDER = ["Excellent", "Good", "Average", "Needs Improvement"]


def classify_performance_tier(avg_pct: float) -> str:
    """Map average percentage marks to the four standard academic tiers."""
    if avg_pct >= 85.0:
        return "Excellent"
    if avg_pct >= 70.0:
        return "Good"
    if avg_pct >= 50.0:
        return "Average"
    return "Needs Improvement"


def filter_student_data(
    df: pd.DataFrame,
    academic_year: str = "All",
    class_name: str = "All",
    section: str = "All",
    subject: str = "All",
    exam_type: str = "All",
) -> pd.DataFrame:
    """Filter records dynamically by Academic Year, Class, Section, Subject, and Exam Type."""
    filtered = df.copy()
    if academic_year != "All" and "Academic_Year" in filtered.columns:
        filtered = filtered[filtered["Academic_Year"].astype(str) == str(academic_year)]
    if class_name != "All" and "Class" in filtered.columns:
        filtered = filtered[filtered["Class"].astype(str) == str(class_name)]
    if section != "All" and "Section" in filtered.columns:
        filtered = filtered[filtered["Section"].astype(str) == str(section)]
    if subject != "All" and "Subject" in filtered.columns:
        filtered = filtered[filtered["Subject"].astype(str) == str(subject)]
    if exam_type != "All" and "Examination_Type" in filtered.columns:
        filtered = filtered[filtered["Examination_Type"].astype(str) == str(exam_type)]
    return filtered


def compute_student_summary(
    df: pd.DataFrame,
    pass_threshold: float = 40.0,
) -> pd.DataFrame:
    """Aggregate subject/exam rows into one summary row per unique student."""
    if df.empty:
        return pd.DataFrame()

    working = df.copy()
    working["Is_Fail"] = working["Score_Percentage"] < pass_threshold

    grouped = (
        working.groupby(["Student_ID", "Student_Name"], as_index=False)
        .agg(
            Class=("Class", "first"),
            Section=("Section", "first"),
            Academic_Year=("Academic_Year", lambda s: ", ".join(sorted(s.dropna().astype(str).unique()))),
            Total_Marks=("Marks_Obtained", "sum"),
            Max_Total_Marks=("Maximum_Marks", "sum"),
            Average_Marks_Pct=("Score_Percentage", "mean"),
            Attendance_Percentage=("Attendance_Percentage", "mean"),
            Subjects_Evaluated=("Subject", "nunique"),
            Failed_Subject_Records=("Is_Fail", "sum"),
            Min_Score=("Score_Percentage", "min"),
            Max_Score=("Score_Percentage", "max"),
        )
    )

    # Calculate distinct failed subjects per student (average < pass_threshold in that subject)
    subj_means = (
        working.groupby(["Student_ID", "Subject"], as_index=False)["Score_Percentage"]
        .mean()
    )
    failed_subj_counts = (
        subj_means[subj_means["Score_Percentage"] < pass_threshold]
        .groupby("Student_ID")["Subject"]
        .count()
        .rename("Failed_Subjects")
    )
    grouped = grouped.merge(failed_subj_counts, on="Student_ID", how="left")
    grouped["Failed_Subjects"] = grouped["Failed_Subjects"].fillna(0).astype(int)

    # Compute exam progression trend (Latest Exam avg - Earliest Exam avg) if Exam_Date or multiple exams exist
    trend_map: dict[str, Optional[float]] = {}
    if "Examination_Type" in working.columns and working["Examination_Type"].nunique() > 1:
        exam_order = {"Unit Test": 1, "Midterm": 2, "Final": 3}
        working["_exam_rank"] = working["Examination_Type"].astype(str).map(exam_order).fillna(99)
        if "Exam_Date" in working.columns and working["Exam_Date"].notna().any():
            exam_avgs = (
                working.groupby(["Student_ID", "Examination_Type", "_exam_rank"], as_index=False)
                .agg(Score=("Score_Percentage", "mean"), Dt=("Exam_Date", "min"))
                .sort_values(["Student_ID", "Dt", "_exam_rank"])
            )
        else:
            exam_avgs = (
                working.groupby(["Student_ID", "Examination_Type", "_exam_rank"], as_index=False)
                .agg(Score=("Score_Percentage", "mean"))
                .sort_values(["Student_ID", "_exam_rank"])
            )
        for sid, sub_df in exam_avgs.groupby("Student_ID"):
            if len(sub_df) >= 2:
                trend_map[str(sid)] = round(float(sub_df["Score"].iloc[-1] - sub_df["Score"].iloc[0]), 2)
    grouped["Trend_Delta"] = grouped["Student_ID"].astype(str).map(trend_map)

    grouped["Average_Marks_Pct"] = grouped["Average_Marks_Pct"].round(2)
    grouped["Attendance_Percentage"] = grouped["Attendance_Percentage"].round(1)
    grouped["Performance_Category"] = grouped["Average_Marks_Pct"].apply(classify_performance_tier)
    grouped["Pass_Status"] = np.where(
        (grouped["Average_Marks_Pct"] >= pass_threshold) & (grouped["Failed_Subjects"] == 0),
        "Passed",
        "Needs Support",
    )

    return grouped.sort_values(by="Average_Marks_Pct", ascending=False).reset_index(drop=True)


def compute_dashboard_kpis(
    filtered_df: pd.DataFrame,
    full_df: pd.DataFrame,
    selected_year: str = "All",
    class_name: str = "All",
    section: str = "All",
    subject: str = "All",
    pass_threshold: float = 40.0,
) -> dict[str, Any]:
    """Compute the 4 headline KPIs and real previous-year comparison deltas when available."""
    student_df = compute_student_summary(filtered_df, pass_threshold=pass_threshold)
    total_students = int(len(student_df))
    avg_marks = round(float(filtered_df["Score_Percentage"].mean()), 1) if not filtered_df.empty else 0.0
    avg_att = round(float(student_df["Attendance_Percentage"].mean()), 1) if not student_df.empty else 0.0
    pass_pct = (
        round(float((student_df["Pass_Status"] == "Passed").mean() * 100), 1)
        if not student_df.empty
        else 0.0
    )

    deltas: dict[str, Optional[float]] = {
        "students": None,
        "marks": None,
        "attendance": None,
        "pass_pct": None,
    }

    # Compare against the previous Academic_Year only if a specific year is selected and an earlier year exists.
    if "Academic_Year" in full_df.columns and selected_year != "All":
        years = sorted(full_df["Academic_Year"].dropna().astype(str).unique().tolist())
        if selected_year in years and years.index(selected_year) > 0:
            prev_year = years[years.index(selected_year) - 1]
            prev_df = filter_student_data(
                full_df,
                academic_year=prev_year,
                class_name=class_name,
                section=section,
                subject=subject,
            )
            if not prev_df.empty:
                prev_students = compute_student_summary(prev_df, pass_threshold=pass_threshold)
                deltas["students"] = total_students - int(len(prev_students))
                deltas["marks"] = round(avg_marks - float(prev_df["Score_Percentage"].mean()), 1)
                deltas["attendance"] = round(avg_att - float(prev_students["Attendance_Percentage"].mean()), 1)
                prev_pass = float((prev_students["Pass_Status"] == "Passed").mean() * 100)
                deltas["pass_pct"] = round(pass_pct - prev_pass, 1)

    return {
        "total_students": total_students,
        "avg_marks": avg_marks,
        "avg_attendance": avg_att,
        "pass_percentage": pass_pct,
        "deltas": deltas,
    }


def compute_performance_distribution(student_df: pd.DataFrame) -> pd.DataFrame:
    """Compute counts and percentages across Excellent, Good, Average, and Needs Improvement."""
    if student_df.empty:
        return pd.DataFrame(columns=["Category", "Students", "Percentage"])

    counts = student_df["Performance_Category"].value_counts()
    total = max(len(student_df), 1)
    rows = []
    for tier in TIER_ORDER:
        cnt = int(counts.get(tier, 0))
        rows.append({
            "Category": tier,
            "Students": cnt,
            "Percentage": round((cnt / total) * 100, 1),
        })
    return pd.DataFrame(rows)


def compute_subject_summary(
    df: pd.DataFrame,
    pass_threshold: float = 40.0,
) -> pd.DataFrame:
    """Compute Average, Highest, Lowest marks and Pass % per subject."""
    if df.empty:
        return pd.DataFrame()

    working = df.copy()
    working["Passed"] = working["Score_Percentage"] >= pass_threshold

    subj_df = (
        working.groupby("Subject", as_index=False)
        .agg(
            Average_Marks=("Score_Percentage", "mean"),
            Highest_Marks=("Score_Percentage", "max"),
            Lowest_Marks=("Score_Percentage", "min"),
            Pass_Percentage=("Passed", lambda s: float(s.mean() * 100)),
            Records=("Score_Percentage", "count"),
        )
    )
    for col in ("Average_Marks", "Highest_Marks", "Lowest_Marks", "Pass_Percentage"):
        subj_df[col] = subj_df[col].round(1)
    return subj_df.sort_values(by="Average_Marks", ascending=False).reset_index(drop=True)


def compute_exam_results_breakdown(
    df: pd.DataFrame,
    pass_threshold: float = 40.0,
    improvement_cutoff: float = 60.0,
) -> pd.DataFrame:
    """Classify exam records into Passed, Requiring Improvement, and Failed by Examination_Type."""
    if df.empty:
        return pd.DataFrame()

    working = df.copy()

    def _label_result(score: float) -> str:
        if score < pass_threshold:
            return "Failed"
        if score < improvement_cutoff:
            return "Requiring Improvement"
        return "Passed"

    working["Result_Status"] = working["Score_Percentage"].apply(_label_result)

    # Aggregate at student + exam level so counts represent students per exam
    student_exam = (
        working.groupby(["Examination_Type", "Student_ID"], as_index=False)["Score_Percentage"]
        .mean()
    )
    student_exam["Result_Status"] = student_exam["Score_Percentage"].apply(_label_result)

    counts = (
        student_exam.groupby(["Examination_Type", "Result_Status"])
        .size()
        .reset_index(name="Students")
    )
    return counts


def compute_attendance_overview(
    df: pd.DataFrame,
    student_df: pd.DataFrame,
    attendance_threshold: float = 75.0,
) -> dict[str, Any]:
    """Compute attendance KPIs, low-attendance students, class breakdown, and dated trend."""
    if df.empty or student_df.empty:
        return {
            "overall_pct": 0.0,
            "good_count": 0,
            "low_count": 0,
            "low_students": pd.DataFrame(),
            "class_attendance": pd.DataFrame(),
            "trend": pd.DataFrame(),
        }

    overall_pct = round(float(student_df["Attendance_Percentage"].mean()), 1)
    good_count = int((student_df["Attendance_Percentage"] >= attendance_threshold).sum())
    low_students = student_df[student_df["Attendance_Percentage"] < attendance_threshold].sort_values(
        by="Attendance_Percentage", ascending=True
    )

    class_att = (
        df.groupby("Class", as_index=False)["Attendance_Percentage"]
        .mean()
        .rename(columns={"Attendance_Percentage": "Average_Attendance"})
    )
    class_att["Average_Attendance"] = class_att["Average_Attendance"].round(1)

    trend_df = pd.DataFrame()
    if "Exam_Date" in df.columns and df["Exam_Date"].notna().any():
        dated = df.dropna(subset=["Exam_Date"]).copy()
        trend_df = (
            dated.groupby(["Exam_Date", "Examination_Type"], as_index=False)["Attendance_Percentage"]
            .mean()
            .sort_values("Exam_Date")
        )
        trend_df["Attendance_Percentage"] = trend_df["Attendance_Percentage"].round(1)

    return {
        "overall_pct": overall_pct,
        "good_count": good_count,
        "low_count": int(len(low_students)),
        "low_students": low_students,
        "class_attendance": class_att,
        "trend": trend_df,
    }


def get_top_students(student_df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Return top n performing students ranked by Average_Marks_Pct."""
    if student_df.empty:
        return pd.DataFrame()
    return student_df.sort_values(
        by=["Average_Marks_Pct", "Attendance_Percentage"], ascending=[False, False]
    ).head(n).reset_index(drop=True)


def get_attention_students(
    student_df: pd.DataFrame,
    pass_threshold: float = 40.0,
    attendance_threshold: float = 75.0,
    low_marks_cutoff: float = 55.0,
) -> pd.DataFrame:
    """Flag students needing academic support with transparent, data-backed reasons."""
    if student_df.empty:
        return pd.DataFrame()

    flagged_rows: list[dict[str, Any]] = []
    for _, row in student_df.iterrows():
        reasons: list[str] = []
        avg_m = float(row["Average_Marks_Pct"])
        att = float(row["Attendance_Percentage"])
        failed_subjs = int(row["Failed_Subjects"])
        trend = row.get("Trend_Delta")

        if avg_m < pass_threshold:
            reasons.append(f"Critically low average ({avg_m:.1f}%)")
        elif avg_m < low_marks_cutoff:
            reasons.append(f"Low average marks ({avg_m:.1f}%)")

        if failed_subjs >= 2:
            reasons.append(f"Repeated failures ({failed_subjs} subjects)")
        elif failed_subjs == 1:
            reasons.append("1 subject below pass mark")

        if att < attendance_threshold:
            reasons.append(f"Low attendance ({att:.1f}%)")

        if pd.notna(trend) and float(trend) <= -8.0:
            reasons.append(f"Declining trend ({float(trend):+.1f}%)")

        if reasons:
            severity = "High" if (avg_m < pass_threshold or failed_subjs >= 2 or len(reasons) >= 2) else "Moderate"
            flagged_rows.append({
                "Student_ID": row["Student_ID"],
                "Student_Name": row["Student_Name"],
                "Class": row["Class"],
                "Section": row["Section"],
                "Average_Marks_Pct": avg_m,
                "Attendance_Percentage": att,
                "Failed_Subjects": failed_subjs,
                "Severity": severity,
                "Reason": " · ".join(reasons),
            })

    if not flagged_rows:
        return pd.DataFrame()

    flagged_df = pd.DataFrame(flagged_rows)
    return flagged_df.sort_values(by=["Average_Marks_Pct", "Attendance_Percentage"], ascending=[True, True]).reset_index(drop=True)


def get_student_detail_profile(
    df: pd.DataFrame,
    student_id: str,
    pass_threshold: float = 40.0,
    attendance_threshold: float = 75.0,
) -> dict[str, Any]:
    """Build complete individual performance summary and explainable recommendations."""
    s_df = df[df["Student_ID"].astype(str) == str(student_id)].copy()
    if s_df.empty:
        return {}

    summary = compute_student_summary(s_df, pass_threshold=pass_threshold).iloc[0]
    subj_breakdown = (
        s_df.groupby("Subject", as_index=False)
        .agg(
            Average_Score=("Score_Percentage", "mean"),
            Highest=("Score_Percentage", "max"),
            Lowest=("Score_Percentage", "min"),
        )
        .sort_values("Average_Score", ascending=False)
        .reset_index(drop=True)
    )
    subj_breakdown["Average_Score"] = subj_breakdown["Average_Score"].round(1)
    subj_breakdown["Status"] = np.where(
        subj_breakdown["Average_Score"] >= pass_threshold, "Passed", "Needs Support"
    )

    best_subj = subj_breakdown.iloc[0]
    worst_subj = subj_breakdown.iloc[-1]

    # Rule-based explainable recommendations grounded in actual scores & attendance
    recommendations: list[str] = []
    weak_subjects = subj_breakdown[subj_breakdown["Average_Score"] < 60.0]["Subject"].tolist()
    failed_subjects = subj_breakdown[subj_breakdown["Average_Score"] < pass_threshold]["Subject"].tolist()

    if failed_subjects:
        recommendations.append(
            f"Immediate remedial coaching needed in **{', '.join(failed_subjects)}** (scored below {pass_threshold:.0f}% pass mark)."
        )
    elif weak_subjects:
        recommendations.append(
            f"Recommend targeted practice & weekly revision in **{', '.join(weak_subjects)}** (below 60%)."
        )

    if float(summary["Attendance_Percentage"]) < attendance_threshold:
        recommendations.append(
            f"Recommend attendance monitoring and guardian check-in (attendance is **{summary['Attendance_Percentage']:.1f}%**, below {attendance_threshold:.0f}% threshold)."
        )

    trend_val = summary.get("Trend_Delta")
    if pd.notna(trend_val) and float(trend_val) <= -8.0:
        recommendations.append(
            f"Scores declined by **{float(trend_val):.1f}%** across exams; schedule 1-on-1 academic mentoring."
        )

    if len(failed_subjects) >= 2 or float(summary["Average_Marks_Pct"]) < 50.0:
        recommendations.append("Enroll in structured peer tutoring / faculty academic mentoring plan.")

    if not recommendations:
        recommendations.append("Maintain current study routine and consider enrichment projects in top subjects.")

    return {
        "summary": summary,
        "subject_breakdown": subj_breakdown,
        "exam_records": s_df.sort_values(by=["Academic_Year", "Examination_Type", "Subject"]),
        "best_subject": (str(best_subj["Subject"]), float(best_subj["Average_Score"])),
        "worst_subject": (str(worst_subj["Subject"]), float(worst_subj["Average_Score"])),
        "recommendations": recommendations,
    }
