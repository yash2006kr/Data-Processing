import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
st.header('Simple Charts')
dates = [ '2026-01-01', '2026-01-02', '2026-01-03', '2026-01-04', '2026-01-05' ]
sales1 = [ 45, 53, 65, 66, 97 ]
sales2 = [ 256, 274, 319, 327, 375 ]
sales3 = [ 143, 157, 145, 145, 155 ]
chart_data = { "date": dates,"sales1": sales1, "sales2": sales2, "sales3": sales3 }
df = pd.DataFrame(chart_data)
st.dataframe(df)
df_melted = pd.melt(df, id_vars=['date'], var_name='teams', value_name='sales')
st.dataframe(df_melted)
st.text('Altair Line Chart')
chart = alt.Chart(df_melted, title='Daily Sales comparison by Teams').mark_line().encode(x='date', y='sales', color='teams', strokeDash='teams').properties(width=650, height=350)
st.altair_chart(chart)
st.text('Altair Bar Chart + Text Labels')
chart = alt.Chart(df_melted, title='Daily Cumulative Sales').mark_bar().encode(x='date', y='sales', color='teams')
text = alt.Chart(df_melted).mark_text(dx=0, dy=0, color='black').encode(x='date', y='sales', detail='teams', text=alt.Text('sales:Q'))
st.altair_chart(chart+text, use_container_width=True)
st.text('Altair Scatter Chart')
chart = alt.Chart(df_melted).mark_circle().encode(x='date', y='sales', color='teams')
st.altair_chart(chart, use_container_width=True)
