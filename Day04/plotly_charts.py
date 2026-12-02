import streamlit as st
import pandas as pd
import plotly.express as px
st.header('Plotly Charts')
medal = pd.read_csv('medal.csv',delimiter=';')
st.dataframe(medal)
fig = px.pie(medal, values='gold', names='country',hole=0.3, title='Olympic Gold Medal Distribution')
fig.update_traces(textposition='inside', textinfo='percent+value+label')
fig.update_layout(font = dict(size=16))
st.plotly_chart(fig)
st.text('Plotly Bar Chart')
for col in ['silver','bronze']:
    medal[col] = pd.to_numeric(medal[col], errors='coerce').fillna(0).astype('int64')
fig = px.bar(medal, x='country', y=['gold','silver','bronze'], text_auto=True, title='Olympic Medal Count by Country')
st.plotly_chart(fig)