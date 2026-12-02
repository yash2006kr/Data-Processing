import streamlit as st
import pandas as pd
st.header('Chart Elements - st.map')
latitudes = [-34,49,-38,59.93,5.33]
longitudes = [-58,2,145,30.32,-4.03]
names = [ 'Buenos Aires','Paris','Melbourne','Saint Petersburg','Abidjan']
values = [ 10,12,40,70,23]
map_data = pd.DataFrame({'lat':latitudes,'lon':longitudes,'name':names,'value':values})
st.write(map_data)
st.map(map_data,latitude='lat',longitude='lon')
