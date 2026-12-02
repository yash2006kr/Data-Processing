import streamlit as st 
import folium
import pandas as pd
st.header ('Chart Elements - Folium Maps')
latitudes = [-34, 49, -38, 59.93, 5.33 ]
longitudes = [-58, 2, 145, 30.32, -4.03 ]
names = [ 'Buenos Aires', 'Paris', 'Melbourne', 'St. Petersbourg', 'Abidjan' ]
values = [ 10, 12, 40, 70, 23 ]
map_data = pd.DataFrame({ 'lat': latitudes, 'lon': longitudes, 'name': names,
'value': values })
my_map = folium.Map(location= [map_data['lat'].mean(), map_data['lon'].mean ()],
zoom_start=2)
for index, row in map_data. iterrows () :
    folium.CircleMarker(location=[row ['lat'], row['lon']], radius=row['value']/5, color='pink', fill=True, fill_opacity=1.0).add_to(my_map)
    folium.Marker(location=[row['lat'], row['lon']], icon=folium.DivIcon(html =
    f"<div>{row['name']} {row ['value']}</div>")) .add_to (my_map)
st.components.v1.html(my_map._repr_html_(), width=800, height=600)