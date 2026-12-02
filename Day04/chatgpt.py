
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Olympic Medal Dashboard",
    page_icon="🏅",
    layout="wide"
)

st.title("🏅 Olympic Medal Dashboard")
st.markdown("Explore Olympic medal counts by nation.")


# --------------------------------------------------
# 2. HELPER FUNCTIONS
# --------------------------------------------------

def normalize(text):
    """Convert column names into a comparable format."""
    return "".join(ch.lower() for ch in str(text) if ch.isalnum())


def find_column(columns, aliases):
    """Find a column using possible column-name variations."""
    lookup = {normalize(col): col for col in columns}

    for alias in aliases:
        key = normalize(alias)
        if key in lookup:
            return lookup[key]

    return None


# --------------------------------------------------
# 3. LOAD AND PROCESS CSV DATA
# --------------------------------------------------

@st.cache_data
def load_medal_data():

    df = pd.read_csv(Path(__file__).with_name("medal.csv"), sep=";")

    # Identify the country/nation column
    nation_col = find_column(
        df.columns,
        ["Nation", "Country", "Team", "Team/NOC", "NOC", "Region"]
    )

    if nation_col is None:
        raise ValueError("Could not identify the Nation/Country column.")

    # Identify medal count columns
    medal_columns = {
        "Gold": find_column(df.columns, ["Gold", "Gold Medal"]),
        "Silver": find_column(df.columns, ["Silver", "Silver Medal"]),
        "Bronze": find_column(df.columns, ["Bronze", "Bronze Medal"])
    }

    # Case 1: CSV already contains medal counts
    if all(medal_columns.values()):

        data = df[[nation_col] + list(medal_columns.values())].copy()
        data = data.dropna(subset=[nation_col])

        data[nation_col] = data[nation_col].astype(str).str.strip()

        for medal, column in medal_columns.items():
            data[medal] = pd.to_numeric(
                data[column], errors="coerce"
            ).fillna(0)

        result = (
            data.groupby(nation_col)[["Gold", "Silver", "Bronze"]]
            .sum()
            .reset_index()
        )

    # Case 2: CSV contains individual medal records
    else:

        medal_col = find_column(
            df.columns,
            ["Medal", "Medal Type"]
        )

        if medal_col is None:
            raise ValueError(
                "CSV must contain Gold, Silver, Bronze columns "
                "or a Medal column."
            )

        data = df[[nation_col, medal_col]].copy()
        data = data.dropna(subset=[nation_col, medal_col])

        data[nation_col] = data[nation_col].astype(str).str.strip()

        medal_map = {
            "gold": "Gold",
            "goldmedal": "Gold",
            "silver": "Silver",
            "silvermedal": "Silver",
            "bronze": "Bronze",
            "bronzemedal": "Bronze"
        }

        data["MedalType"] = data[medal_col].apply(
            lambda value: medal_map.get(normalize(value))
        )

        data = data.dropna(subset=["MedalType"])

        result = (
            data.groupby([nation_col, "MedalType"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
        )

        for medal in ["Gold", "Silver", "Bronze"]:
            if medal not in result.columns:
                result[medal] = 0

        result = result[[nation_col, "Gold", "Silver", "Bronze"]]

    # Calculate overall medals for each nation
    result["Total"] = (
        result["Gold"] +
        result["Silver"] +
        result["Bronze"]
    )

    return result.rename(columns={nation_col: "Nation"})


# --------------------------------------------------
# 4. HANDLE DATA LOADING ERRORS
# --------------------------------------------------

try:
    medal_data = load_medal_data()

except FileNotFoundError:
    st.error("medal.csv was not found in the same folder as chatgpt.py.")
    st.stop()

except ValueError as error:
    st.error(str(error))
    st.stop()


# --------------------------------------------------
# 5. KPI METRICS
# --------------------------------------------------

total_gold = int(medal_data["Gold"].sum())
total_silver = int(medal_data["Silver"].sum())
total_bronze = int(medal_data["Bronze"].sum())
total_medals = int(medal_data["Total"].sum())

st.subheader("Overall Medal Statistics")

col1, col2, col3, col4 = st.columns(4)

col1.metric("🥇 Gold Medals", f"{total_gold:,}")
col2.metric("🥈 Silver Medals", f"{total_silver:,}")
col3.metric("🥉 Bronze Medals", f"{total_bronze:,}")
col4.metric("🏅 Total Medals", f"{total_medals:,}")


st.divider()


# --------------------------------------------------
# 6. SIDEBAR FILTER
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

selected_medal = st.sidebar.selectbox(
    "Select Medal Type",
    ["Gold", "Silver", "Bronze", "Total"]
)

max_nations = min(30, max(1, len(medal_data)))

top_n = st.sidebar.slider(
    "Number of Nations to Display",
    min_value=1,
    max_value=max_nations,
    value=min(10, max_nations)
)


# --------------------------------------------------
# 7. FILTER AND SORT DATA
# --------------------------------------------------

chart_data = medal_data.sort_values(
    by=selected_medal,
    ascending=False
)

top_data = chart_data.head(top_n)


# --------------------------------------------------
# 8. DISPLAY DYNAMIC CHARTS
# --------------------------------------------------

st.subheader(f"{selected_medal} Medals by Nation")

col1, col2 = st.columns(2)

# Horizontal bar chart
with col1:

    fig_bar = px.bar(
        top_data.sort_values(selected_medal),
        x=selected_medal,
        y="Nation",
        orientation="h",
        title=f"Top {top_n} Nations - {selected_medal} Medals",
        labels={
            selected_medal: "Number of Medals",
            "Nation": "Nation"
        },
        text=selected_medal
    )

    fig_bar.update_layout(
        yaxis_title="Nation",
        xaxis_title="Number of Medals"
    )

    st.plotly_chart(fig_bar, use_container_width=True)


# Donut chart
with col2:

    pie_data = top_data[["Nation", selected_medal]].copy()

    other_medals = int(
        chart_data.iloc[top_n:][selected_medal].sum()
    )

    if other_medals > 0:
        pie_data = pd.concat(
            [
                pie_data,
                pd.DataFrame({
                    "Nation": ["Other Nations"],
                    selected_medal: [other_medals]
                })
            ],
            ignore_index=True
        )

    if int(chart_data[selected_medal].sum()) > 0:

        fig_pie = px.pie(
            pie_data,
            names="Nation",
            values=selected_medal,
            hole=0.45,
            title=f"{selected_medal} Medal Distribution"
        )

        st.plotly_chart(fig_pie, use_container_width=True)

    else:
        st.info(f"No {selected_medal.lower()} medals found.")


# --------------------------------------------------
# 9. DISPLAY MEDAL TABLE
# --------------------------------------------------

st.divider()

st.subheader("Medal Count by Nation")

st.dataframe(
    chart_data,
    use_container_width=True,
    hide_index=True
)

st.caption("Data source: medal.csv")
