"""Dataset loading, delimiter detection, wide-to-long reshaping, and schema adaptation."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Iterable, Optional

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SAMPLE_CSV_PATH = DATA_DIR / "sample_students.csv"

# Column aliases so uploaded datasets with slightly different headers still work cleanly.
COLUMN_ALIASES: dict[str, list[str]] = {
    "Student_ID": ["student_id", "studentid", "id", "roll_no", "rollno", "roll_number", "reg_no"],
    "Student_Name": ["student_name", "studentname", "name", "full_name", "student"],
    "Academic_Year": ["academic_year", "academicyear", "year", "session", "term_year"],
    "Class": ["class", "grade", "std", "standard", "class_grade", "semester"],
    "Section": ["section", "sec", "division", "batch", "group"],
    "Subject": ["subject", "course", "subject_name", "module"],
    "Examination_Type": ["examination_type", "exam_type", "exam", "test_type", "assessment"],
    "Exam_Date": ["exam_date", "date", "assessment_date", "test_date"],
    "Marks_Obtained": ["marks_obtained", "marks", "score", "obtained_marks", "marks_scored"],
    "Maximum_Marks": ["maximum_marks", "max_marks", "total_marks", "out_of", "full_marks"],
    "Attendance_Percentage": ["attendance_percentage", "attendance", "attendance_pct", "att_pct"],
}


def normalize_name(text: object) -> str:
    """Convert column names into lowercase alphanumeric keys (Day04 chatgpt.py pattern)."""
    return "".join(ch.lower() for ch in str(text) if ch.isalnum())


def find_matching_column(columns: Iterable[str], aliases: Iterable[str]) -> Optional[str]:
    """Return the first matching column name from a list of aliases."""
    lookup = {normalize_name(col): col for col in columns}
    for alias in aliases:
        key = normalize_name(alias)
        if key in lookup:
            return lookup[key]
    return None


def detect_csv_delimiter(raw_bytes: bytes) -> str:
    """Sniff CSV delimiter (comma, semicolon, tab, or pipe)."""
    sample = raw_bytes[:4096].decode("utf-8", errors="ignore")
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        first_line = sample.splitlines()[0] if sample.splitlines() else ""
        return ";" if first_line.count(";") > first_line.count(",") else ","


def _read_tabular_upload(uploaded_file: Any, sheet_name: str | int = 0) -> pd.DataFrame:
    """Read an uploaded CSV or Excel file into a raw DataFrame with validation."""
    if uploaded_file is None:
        raise ValueError("No file was uploaded.")

    filename = str(getattr(uploaded_file, "name", "uploaded_file"))
    suffix = Path(filename).suffix.lower()
    raw_bytes = uploaded_file.getvalue()
    if not raw_bytes:
        raise ValueError(f"The uploaded file '{filename}' is empty.")

    if suffix == ".csv":
        delimiter = detect_csv_delimiter(raw_bytes)
        last_error: Exception | None = None
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                df = pd.read_csv(io.BytesIO(raw_bytes), sep=delimiter, encoding=encoding)
                if df.empty:
                    raise ValueError(f"'{filename}' contains no rows.")
                return df
            except Exception as exc:
                last_error = exc
        raise ValueError(f"Could not read CSV '{filename}': {last_error}")

    if suffix in (".xlsx", ".xls"):
        try:
            df = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=sheet_name)
        except Exception as exc:
            raise ValueError(f"Could not read Excel file '{filename}': {exc}") from exc
        if df.empty:
            raise ValueError(f"'{filename}' contains no rows.")
        return df

    raise ValueError(f"Unsupported format '{suffix}'. Upload a .csv, .xlsx, or .xls file.")


def get_excel_sheet_names(uploaded_file: Any) -> list[str]:
    """Return worksheet names for an uploaded Excel file."""
    filename = str(getattr(uploaded_file, "name", ""))
    if Path(filename).suffix.lower() not in (".xlsx", ".xls"):
        return []
    excel_file = pd.ExcelFile(io.BytesIO(uploaded_file.getvalue()))
    return [str(s) for s in excel_file.sheet_names]


def standardize_student_schema(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Map uploaded columns to the standard student schema, melting wide subject tables if needed."""
    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    rename_map: dict[str, str] = {}
    mapped_info: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        match = find_matching_column(df.columns, aliases)
        if match and match not in rename_map:
            rename_map[match] = canonical
            mapped_info[canonical] = match

    df = df.rename(columns=rename_map)

    # Support wide-format mark sheets (e.g., columns: Student_ID, Student_Name, Math, Science, English)
    if "Subject" not in df.columns or "Marks_Obtained" not in df.columns:
        known_non_subjects = set(COLUMN_ALIASES.keys())
        numeric_candidates = [
            col for col in df.columns
            if col not in known_non_subjects and pd.to_numeric(df[col], errors="coerce").notna().mean() >= 0.7
        ]
        if numeric_candidates:
            id_vars = [col for col in df.columns if col not in numeric_candidates]
            df = pd.melt(
                df,
                id_vars=id_vars,
                value_vars=numeric_candidates,
                var_name="Subject",
                value_name="Marks_Obtained",
            )
            mapped_info["Subject"] = "Melted from wide columns"
            mapped_info["Marks_Obtained"] = "Melted numeric scores"

    # Validate minimum required analytical columns
    if "Marks_Obtained" not in df.columns:
        raise ValueError(
            "Dataset must contain a marks/score column (e.g., 'Marks_Obtained') or numeric subject columns."
        )
    if "Student_ID" not in df.columns and "Student_Name" not in df.columns:
        raise ValueError("Dataset must contain at least 'Student_ID' or 'Student_Name'.")

    if "Student_ID" not in df.columns:
        df["Student_ID"] = [f"STU{1000 + i}" for i in range(len(df))]
    if "Student_Name" not in df.columns:
        df["Student_Name"] = df["Student_ID"].astype(str)
    if "Academic_Year" not in df.columns:
        df["Academic_Year"] = "2025-26"
    if "Class" not in df.columns:
        df["Class"] = "General"
    if "Section" not in df.columns:
        df["Section"] = "A"
    if "Subject" not in df.columns:
        df["Subject"] = "Overall"
    if "Examination_Type" not in df.columns:
        df["Examination_Type"] = "Final"
    if "Maximum_Marks" not in df.columns:
        df["Maximum_Marks"] = 100.0
    if "Attendance_Percentage" not in df.columns:
        df["Attendance_Percentage"] = pd.NA

    return df, mapped_info


def load_sample_students() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the built-in sample student performance dataset."""
    if not SAMPLE_CSV_PATH.is_file():
        raise FileNotFoundError(f"Sample dataset missing at {SAMPLE_CSV_PATH}")

    raw_df = pd.read_csv(SAMPLE_CSV_PATH)
    standardized, mapped = standardize_student_schema(raw_df)
    meta = {
        "source_name": "Built-in Academic Sample Dataset",
        "filename": SAMPLE_CSV_PATH.name,
        "mapped_columns": mapped,
    }
    return standardized, meta


def load_student_file(
    marks_file: Any,
    sheet_name: str | int = 0,
    attendance_file: Any = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load a student marks CSV/Excel file, optionally merging a separate attendance file."""
    raw_marks = _read_tabular_upload(marks_file, sheet_name=sheet_name)
    standardized, mapped = standardize_student_schema(raw_marks)

    if attendance_file is not None:
        raw_att = _read_tabular_upload(attendance_file)
        att_cols = {normalize_name(c): c for c in raw_att.columns}
        id_match = find_matching_column(raw_att.columns, COLUMN_ALIASES["Student_ID"])
        name_match = find_matching_column(raw_att.columns, COLUMN_ALIASES["Student_Name"])
        att_match = find_matching_column(raw_att.columns, COLUMN_ALIASES["Attendance_Percentage"])
        if not att_match:
            raise ValueError("Separate attendance file must contain an 'Attendance_Percentage' or 'Attendance' column.")

        join_col = "Student_ID" if id_match else "Student_Name"
        source_join = id_match or name_match
        if not source_join:
            raise ValueError("Attendance file must contain 'Student_ID' or 'Student_Name' to merge.")

        att_clean = raw_att[[source_join, att_match]].rename(
            columns={source_join: join_col, att_match: "Attendance_Merged"}
        )
        att_clean[join_col] = att_clean[join_col].astype(str).str.strip()
        att_clean["Attendance_Merged"] = pd.to_numeric(att_clean["Attendance_Merged"], errors="coerce")
        att_clean = att_clean.groupby(join_col, as_index=False)["Attendance_Merged"].mean()

        standardized[join_col] = standardized[join_col].astype(str).str.strip()
        standardized = standardized.merge(att_clean, on=join_col, how="left")
        standardized["Attendance_Percentage"] = standardized["Attendance_Merged"].combine_first(
            pd.to_numeric(standardized["Attendance_Percentage"], errors="coerce")
        )
        standardized = standardized.drop(columns=["Attendance_Merged"])
        mapped["Attendance_Percentage"] = f"Merged from {getattr(attendance_file, 'name', 'attendance file')}"

    meta = {
        "source_name": str(getattr(marks_file, "name", "Uploaded Dataset")),
        "filename": str(getattr(marks_file, "name", "uploaded.csv")),
        "mapped_columns": mapped,
    }
    return standardized, meta
