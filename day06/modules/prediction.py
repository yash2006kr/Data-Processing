"""Academic Support Prediction: Transparent Rule-Based & Validated Scikit-learn Models."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

RISK_ORDER = ["Low Risk", "Moderate Risk", "High Risk"]


def compute_rule_based_risk(
    student_df: pd.DataFrame,
    pass_threshold: float = 40.0,
    attendance_threshold: float = 75.0,
) -> pd.DataFrame:
    """Classify each student into Low, Moderate, or High Risk with explainable factors."""
    if student_df.empty:
        return pd.DataFrame()

    rows: list[dict[str, Any]] = []
    for _, row in student_df.iterrows():
        avg_m = float(row["Average_Marks_Pct"])
        att = float(row["Attendance_Percentage"])
        failed_subj = int(row["Failed_Subjects"])
        trend = row.get("Trend_Delta")

        risk_points = 0
        factors: list[str] = []

        if avg_m < pass_threshold:
            risk_points += 3
            factors.append(f"Average below pass mark ({avg_m:.1f}%)")
        elif avg_m < 60.0:
            risk_points += 2
            factors.append(f"Average marks below 60% ({avg_m:.1f}%)")
        elif avg_m < 70.0:
            risk_points += 1
            factors.append(f"Borderline marks ({avg_m:.1f}%)")

        if failed_subj >= 2:
            risk_points += 3
            factors.append(f"{failed_subj} failed subjects")
        elif failed_subj == 1:
            risk_points += 1
            factors.append("1 failed subject")

        if att < 65.0:
            risk_points += 3
            factors.append(f"Critical attendance ({att:.1f}%)")
        elif att < attendance_threshold:
            risk_points += 2
            factors.append(f"Attendance below {attendance_threshold:.0f}% ({att:.1f}%)")

        if pd.notna(trend) and float(trend) <= -8.0:
            risk_points += 1
            factors.append(f"Declining exam trend ({float(trend):+.1f}%)")

        if risk_points >= 4:
            risk_level = "High Risk"
        elif risk_points >= 2:
            risk_level = "Moderate Risk"
        else:
            risk_level = "Low Risk"

        if not factors:
            factors.append("Consistent marks & healthy attendance")

        rows.append({
            "Student_ID": row["Student_ID"],
            "Student_Name": row["Student_Name"],
            "Class": row["Class"],
            "Section": row["Section"],
            "Average_Marks_Pct": avg_m,
            "Attendance_Percentage": att,
            "Failed_Subjects": failed_subj,
            "Risk_Score": risk_points,
            "Risk_Category": risk_level,
            "Contributing_Factors": " · ".join(factors),
        })

    result = pd.DataFrame(rows)
    return result.sort_values(by=["Risk_Score", "Average_Marks_Pct"], ascending=[False, True]).reset_index(drop=True)


def _prepare_historical_ml_dataset(
    df: pd.DataFrame,
    pass_threshold: float = 40.0,
    attendance_threshold: float = 75.0,
) -> tuple[pd.DataFrame, list[str]] | None:
    """Build student-exam feature matrix using earlier exam marks to predict final exam support risk."""
    if df.empty or "Examination_Type" not in df.columns:
        return None

    exams_present = df["Examination_Type"].dropna().astype(str).unique().tolist()
    if len(exams_present) < 2:
        return None

    # Use Academic_Year + Student_ID as observational unit when multi-year records exist
    working = df.copy()
    working["Unit_Key"] = working["Student_ID"].astype(str) + "__" + working["Academic_Year"].astype(str)

    # Pivot exam averages per student-year
    exam_pivot = working.pivot_table(
        index=["Unit_Key", "Student_ID", "Student_Name", "Class", "Section"],
        columns="Examination_Type",
        values="Score_Percentage",
        aggfunc="mean",
    ).reset_index()

    # Determine target exam (prefer Final, else latest available) and prior exam feature(s)
    if "Final" in exam_pivot.columns:
        target_exam = "Final"
        prior_exams = [c for c in exams_present if c != "Final" and c in exam_pivot.columns]
    else:
        target_exam = exams_present[-1]
        prior_exams = [c for c in exams_present[:-1] if c in exam_pivot.columns]

    if not prior_exams:
        return None

    att_series = working.groupby("Unit_Key")["Attendance_Percentage"].mean().rename("Attendance_Percentage")
    min_prior = (
        working[working["Examination_Type"].isin(prior_exams)]
        .groupby("Unit_Key")["Score_Percentage"]
        .min()
        .rename("Lowest_Prior_Subject")
    )

    ml_df = exam_pivot.merge(att_series, on="Unit_Key", how="left").merge(min_prior, on="Unit_Key", how="left")
    ml_df = ml_df.dropna(subset=[target_exam, "Attendance_Percentage"]).copy()

    # Fill missing single-prior exam (e.g. if a year only had Midterm) with row-wise mean of available prior exams
    ml_df["Previous_Exam_Avg"] = ml_df[prior_exams].mean(axis=1)
    ml_df = ml_df.dropna(subset=["Previous_Exam_Avg", "Lowest_Prior_Subject"]).copy()

    if len(ml_df) < 20:
        return None

    def _target_risk(row: pd.Series) -> str:
        final_score = float(row[target_exam])
        att = float(row["Attendance_Percentage"])
        if final_score < pass_threshold or (final_score < 55.0 and att < attendance_threshold):
            return "High Risk"
        if final_score < 70.0 or att < attendance_threshold:
            return "Moderate Risk"
        return "Low Risk"

    ml_df["Target_Risk"] = ml_df.apply(_target_risk, axis=1)
    if ml_df["Target_Risk"].nunique() < 2:
        return None

    feature_cols = ["Previous_Exam_Avg", "Attendance_Percentage", "Lowest_Prior_Subject"]
    return ml_df, feature_cols


def run_academic_support_model(
    df: pd.DataFrame,
    student_df: pd.DataFrame,
    algorithm: str = "Decision Tree",
    pass_threshold: float = 40.0,
    attendance_threshold: float = 75.0,
) -> dict[str, Any]:
    """Run validated Scikit-learn prediction if sufficient historical data exists; else rule-based."""
    rule_df = compute_rule_based_risk(
        student_df,
        pass_threshold=pass_threshold,
        attendance_threshold=attendance_threshold,
    )

    prepared = _prepare_historical_ml_dataset(
        df,
        pass_threshold=pass_threshold,
        attendance_threshold=attendance_threshold,
    )
    if prepared is None:
        return {
            "mode": "Rule-Based Classification",
            "ml_used": False,
            "reason": (
                "Insufficient multi-exam historical records (requires >= 20 student-term records with prior "
                "and final examinations across at least 2 risk levels). Using transparent rule-based indicators."
            ),
            "predictions": rule_df,
            "validation_accuracy": None,
            "feature_importance": pd.DataFrame(),
            "sample_size": len(rule_df),
        }

    ml_df, feature_cols = prepared
    X = ml_df[feature_cols]
    y = ml_df["Target_Risk"]

    # Stratify only if every class has >= 2 instances
    can_stratify = y.value_counts().min() >= 2
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y if can_stratify else None,
    )

    if algorithm == "Logistic Regression":
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, random_state=42))
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        coef_vals = np.abs(model.named_steps["logisticregression"].coef_).mean(axis=0)
        importance_vals = coef_vals / max(float(coef_vals.sum()), 1e-9)
    else:
        model = DecisionTreeClassifier(max_depth=3, min_samples_leaf=3, random_state=42)
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        importance_vals = model.feature_importances_

    val_acc = round(float(accuracy_score(y_test, y_pred) * 100), 1)

    # Apply trained model to current student summary (using Average_Marks_Pct, Attendance, Min_Score)
    current_features = student_df[["Average_Marks_Pct", "Attendance_Percentage", "Min_Score"]].rename(
        columns={
            "Average_Marks_Pct": "Previous_Exam_Avg",
            "Min_Score": "Lowest_Prior_Subject",
        }
    )
    ml_preds = model.predict(current_features)

    combined = rule_df.copy()
    pred_map = dict(zip(student_df["Student_ID"].astype(str), ml_preds))
    combined["ML_Predicted_Risk"] = combined["Student_ID"].astype(str).map(pred_map)

    feat_df = pd.DataFrame({
        "Feature": ["Prior Exam Average (%)", "Attendance (%)", "Lowest Subject Score (%)"],
        "Importance (%)": [round(float(v * 100), 1) for v in importance_vals],
    }).sort_values("Importance (%)", ascending=False).reset_index(drop=True)

    return {
        "mode": f"Scikit-learn {algorithm} + Rule Indicators",
        "ml_used": True,
        "reason": (
            f"Trained on {len(X_train)} historical student-term records and validated on {len(X_test)} holdout records."
        ),
        "predictions": combined,
        "validation_accuracy": val_acc,
        "feature_importance": feat_df,
        "sample_size": len(ml_df),
    }
