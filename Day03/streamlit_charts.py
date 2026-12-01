import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
st.header('Simple Charts')
sales1 = [ 45, 53, 65, 66, 97 ]
sales2 = [ 256, 274, 319, 327, 375 ]
sales3 = [ 143, 157, 145, 145, 155 ]
chart_data = { "sales1": sales1, "sales2": sales2, "sales3": sales3 }
st.dataframe(chart_data)
st.text('Simple Line Chart')
st.line_chart(chart_data, use_container_width=True)
st.text('Simple Bar Chart')
st.bar_chart(chart_data)
st.text('Simple Area Chart')
st.area_chart(chart_data)