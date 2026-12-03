# Student Performance Analytics (`day06`)

**Student Performance Analytics** is a modern, interactive academic data analytics dashboard built with **Python** and **Streamlit**.

It focuses on three core academic objectives:
1. **Analyze** student marks, attendance, and examination performance across classes, sections, and subjects.
2. **Predict & Flag** students who may need academic support using transparent indicators and validated Scikit-learn models.
3. **Visualize** subject-wise, exam-wise, and individual student performance with a clean SaaS dashboard interface.

---

## Key Features

- **Dashboard Overview:** Dynamic filters (`Academic Year`, `Class / Grade`, `Section`, `Subject`), 4 KPI cards (`Total Students`, `Average Marks`, `Average Attendance`, `Pass Percentage`) with real year-over-year comparison deltas, Student Performance Distribution donut chart, Subject-wise Performance bars, Examination Results breakdown, Attendance Overview & alerts, Top 5 Performing Students, and Students Requiring Attention.
- **Student Details:** Search by Student ID, Name, or Class to inspect total/average marks, attendance status, individual subject comparison chart, highest/lowest subject analysis, and explainable rule-based academic support recommendations.
- **Performance Analysis:** Grouped subject and class/section comparisons alongside Matplotlib & Seaborn statistical plots (subject score spread boxplots and attendance-vs-marks correlation scatter).
- **Academic Support Prediction:** Combines transparent rule-based risk classification (`Low Risk`, `Moderate Risk`, `High Risk`) with an optional validated Scikit-learn classifier (`Decision Tree` or `Logistic Regression`) when multi-exam historical records are available, including holdout validation accuracy and feature importance.
- **Data Management:** Upload `.csv` or `.xlsx`/`.xls` student datasets (including wide-format subject sheets and optional separate attendance files), inspect missing values and data types, view the automated cleaning log, and download cleaned CSV or Excel reports.

---

## Technologies & Python Foundations Used

- **Python** — Modular functions, type hints, `pathlib`, `datetime`, `csv`, and `io`
- **Streamlit** — Multipage sidebar navigation, `st.columns`, `st.container`, `st.tabs`, `st.metric`, `st.dataframe`, `st.plotly_chart`, `st.file_uploader`, `st.download_button`, and responsive CSS
- **Pandas & NumPy** — Data cleaning (`dropna`, `fillna`, `to_numeric`, `to_datetime`), reshaping (`melt`, `pivot_table`), `groupby` aggregations, and array math
- **Plotly, Matplotlib & Seaborn** — Interactive donut/bar/line charts and statistical box/scatter plots
- **Scikit-learn** — Validated `DecisionTreeClassifier` and `LogisticRegression` academic support risk models
- **OpenPyXL** — Excel workbook import and multi-sheet report export

---

## Project Directory Structure

```text
day06/
├── app.py                        # Main Streamlit entrypoint, top header, theme & navigation
├── requirements.txt              # Project dependencies
├── README.md                     # Project documentation
├── .streamlit/
│   └── config.toml               # Light SaaS theme palette & upload settings
├── assets/
│   └── style.css                 # Card styling, KPI typography & responsive mobile rules
├── data/
│   └── sample_students.csv       # Built-in sample academic dataset (30 students, 2 years, 5 subjects)
└── modules/
    ├── __init__.py
    ├── data_loader.py            # CSV/Excel loading, schema adaptation & wide-to-long reshaping
    ├── data_cleaning.py          # Missing value checks, imputation & Score_Percentage calculation
    ├── performance_analysis.py   # KPIs, student/subject summaries, attendance & recommendations
    ├── visualizations.py         # Plotly, Matplotlib & Seaborn chart builders
    ├── prediction.py             # Rule-based risk engine & validated Scikit-learn predictor
    └── pages.py                  # Renderers for the 5 core application pages
```

---

## Installation & Execution

```bash
cd day06
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

---

## Explanation of Major Modules

- **`app.py`**: Configures the Streamlit page, loads `assets/style.css`, initializes the cleaned sample dataset in `st.session_state`, renders the compact top header and 5-page sidebar navigation, and dispatches the active page.
- **`modules/data_loader.py`**: Loads built-in or uploaded CSV/Excel files, matches flexible column aliases, melts wide subject tables into long format, and supports merging a separate attendance sheet.
- **`modules/data_cleaning.py`**: Removes duplicate rows, converts numeric/date fields safely, imputes missing attendance or categorical values, computes `Score_Percentage`, and logs every cleaning action.
- **`modules/performance_analysis.py`**: Computes dashboard KPIs (including real prior-year comparison deltas), student-level aggregates, performance tiers, subject/exam breakdowns, attendance alerts, flagged attention reasons, and student-level support recommendations.
- **`modules/prediction.py`**: Computes explainable rule-based risk scores (`Low`, `Moderate`, `High Risk`) and trains/validates a Scikit-learn classifier only when sufficient historical exam records exist.
- **`modules/visualizations.py`**: Generates consistent, filter-reactive Plotly, Matplotlib, and Seaborn charts aligned to the `#5420B8` / `#3998ED` / `#F4F6FC` palette.
- **`modules/pages.py`**: Implements the 5 pages (`Dashboard`, `Student Details`, `Performance Analysis`, `Academic Support`, and `Data Management`).
