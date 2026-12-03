"""Data cleaning, validation, and missing-value tidying (Day02 data_tidying.py patterns)."""

from __future__ import annotations

import pandas as pd


def get_data_quality_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return column-level non-null counts, missing counts, percentages, and data types."""
    total_rows = max(len(df), 1)
    rows = []
    for col in df.columns:
        missing = int(df[col].isnull().sum())
        rows.append({
            "Column": col,
            "Data Type": str(df[col].dtype),
            "Non-Null": int(df[col].notnull().sum()),
            "Missing": missing,
            "Missing (%)": round((missing / total_rows) * 100, 2),
            "Unique Values": int(df[col].nunique(dropna=True)),
        })
    return pd.DataFrame(rows)


def clean_student_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Clean uploaded/sample student records and compute normalized Score_Percentage."""
    cleaned = df.copy()
    notes: list[str] = []

    # 1. Strip whitespace from categorical text fields
    text_cols = ["Student_ID", "Student_Name", "Academic_Year", "Class", "Section", "Subject", "Examination_Type"]
    for col in text_cols:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].astype("string").str.strip()

    # 2. Remove exact duplicate rows
    dup_count = int(cleaned.duplicated().sum())
    if dup_count > 0:
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
        notes.append(f"Removed {dup_count} duplicate record(s).")

    # 3. Convert numeric columns safely
    cleaned["Marks_Obtained"] = pd.to_numeric(cleaned["Marks_Obtained"], errors="coerce")
    cleaned["Maximum_Marks"] = pd.to_numeric(cleaned["Maximum_Marks"], errors="coerce")
    cleaned["Attendance_Percentage"] = pd.to_numeric(cleaned["Attendance_Percentage"], errors="coerce")

    # 4. Drop rows missing essential Marks_Obtained
    missing_marks = int(cleaned["Marks_Obtained"].isnull().sum())
    if missing_marks > 0:
        cleaned = cleaned.dropna(subset=["Marks_Obtained"]).reset_index(drop=True)
        notes.append(f"Dropped {missing_marks} row(s) with missing Marks_Obtained.")

    # 5. Fill missing Maximum_Marks with mode or 100
    missing_max = int(cleaned["Maximum_Marks"].isnull().sum())
    if missing_max > 0:
        valid_max = cleaned["Maximum_Marks"].dropna()
        fill_max = float(valid_max.value_counts().idxmax()) if not valid_max.empty else 100.0
        cleaned["Maximum_Marks"] = cleaned["Maximum_Marks"].fillna(fill_max)
        notes.append(f"Filled {missing_max} missing Maximum_Marks values with {fill_max:.0f}.")

    cleaned["Maximum_Marks"] = cleaned["Maximum_Marks"].where(cleaned["Maximum_Marks"] > 0, 100.0)
    cleaned["Marks_Obtained"] = cleaned["Marks_Obtained"].clip(lower=0.0)

    # 6. Impute missing Attendance_Percentage using median (Day02 pattern)
    missing_att = int(cleaned["Attendance_Percentage"].isnull().sum())
    if missing_att > 0:
        if cleaned["Attendance_Percentage"].dropna().empty:
            cleaned["Attendance_Percentage"] = 85.0
            notes.append("Attendance column was missing; defaulted Attendance_Percentage to 85.0% for display.")
        else:
            median_att = round(float(cleaned["Attendance_Percentage"].median()), 1)
            cleaned["Attendance_Percentage"] = cleaned["Attendance_Percentage"].fillna(median_att)
            notes.append(f"Imputed {missing_att} missing Attendance_Percentage values with median ({median_att}%).")

    cleaned["Attendance_Percentage"] = cleaned["Attendance_Percentage"].clip(lower=0.0, upper=100.0)

    # 7. Fill missing categorical labels using mode (idxmax) or sensible defaults
    defaults = {
        "Academic_Year": "2025-26",
        "Class": "General",
        "Section": "A",
        "Subject": "General",
        "Examination_Type": "Final",
    }
    for col, fallback in defaults.items():
        if col in cleaned.columns and cleaned[col].isnull().any():
            counts = cleaned[col].value_counts(dropna=True)
            fill_val = str(counts.idxmax()) if not counts.empty else fallback
            nulls = int(cleaned[col].isnull().sum())
            cleaned[col] = cleaned[col].fillna(fill_val)
            notes.append(f"Filled {nulls} missing '{col}' values with '{fill_val}'.")

    # 8. Parse Exam_Date if present
    if "Exam_Date" in cleaned.columns:
        cleaned["Exam_Date"] = pd.to_datetime(cleaned["Exam_Date"], errors="coerce")

    # 9. Compute standardized percentage score (0–100)
    cleaned["Score_Percentage"] = ((cleaned["Marks_Obtained"] / cleaned["Maximum_Marks"]) * 100.0).clip(0.0, 100.0).round(2)

    if not notes:
        notes.append("Dataset passed quality checks with zero missing values or duplicates.")

    return cleaned, notes
