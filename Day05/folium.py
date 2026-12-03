import sys
import webbrowser
from pathlib import Path

script_dir = str(Path(__file__).resolve().parent)
sys.path = [
    entry for entry in sys.path
    if str(Path(entry or ".").resolve()) != script_dir
]

import folium


my_map = folium.Map(
    location=[37.25947, 127.05145],
    zoom_start=13,
    tiles="Esri.WorldStreetMap",
)

folium.Marker(
    location=[37.259, 127.0514],
    popup="Mt. Hood Meadows",
    icon=folium.Icon(icon="cloud"),
).add_to(my_map)

folium.Marker(
    location=[37.378, 127.192],
    popup="Timberline Lodge",
    icon=folium.Icon(color="green"),
).add_to(my_map)

folium.CircleMarker(
    location=[37.420, 127.205],
    radius=100,
    popup="circle",
    color="#3186cc",
    fill=True,
    fill_color="#3186cc",
).add_to(my_map)

file_path = Path(__file__).with_name("map.html")
my_map.save(file_path)
webbrowser.open(file_path.resolve().as_uri())