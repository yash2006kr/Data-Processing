import json
import sys
import webbrowser
from pathlib import Path

import pandas as pd

script_dir = str(Path(__file__).resolve().parent)
sys.path = [
    entry for entry in sys.path
    if str(Path(entry or ".").resolve()) != script_dir
]

import folium


csv_path = Path(__file__).with_name("covid-vaccination-doses-per-capita.csv")
df = pd.read_csv(csv_path)
print(df.info())
df["date"] = pd.to_datetime(df["date"])
df = df.set_index("date")
print(df.info())
print(df.head())

print(len(df["location"].unique()))
covid_c = df.groupby("location")
for key, group in covid_c:
    print("+key:", key)
    print("+number:", len(group))
    print(group.head())
    print("\n")

vaccination_metric = "total_vaccinations_per_hundred"
total_df = (
    df.sort_index()
    .groupby("location")[vaccination_metric]
    .last()
    .dropna()
    .rename_axis("location")
    .reset_index()
)
print(total_df.head())

geojson_path = Path(__file__).with_name("World_Countries_Generalized.geojson")
if not geojson_path.is_file():
    raise FileNotFoundError(
        f"Required map data file is missing: {geojson_path}"
    )

with geojson_path.open(encoding="utf-8") as geojson_file:
    json_data = json.load(geojson_file)

center = [35.762887375145795, 84.08313219586536]
vaccination_map = folium.Map(
    location=center,
    zoom_start=2,
    max_bounds=True,
    min_zoom=1,
    min_lat=-84,
    max_lat=84,
    min_lon=-175,
    max_lon=187,
    tiles=None,
)

folium.Choropleth(
    geo_data=json_data,
    data=total_df,
    columns=["location", vaccination_metric],
    key_on="feature.properties.name",
    fill_color="RdYlGn",
    fill_opacity=0.7,
    line_opacity=0.5,
    legend_name="Total vaccinations per hundred",
).add_to(vaccination_map)
folium.LayerControl().add_to(vaccination_map)

map_path = Path(__file__).with_name("covid_vaccination_map.html")
vaccination_map.save(map_path)
webbrowser.open(map_path.resolve().as_uri())
