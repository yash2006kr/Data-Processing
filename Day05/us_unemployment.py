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


def main():
    geojson_path = Path(__file__).with_name("us-states.json")
    unemployment_path = Path(__file__).with_name("US_Unemployment_Oct2012.csv")
    missing_files = [
        path.name
        for path in (geojson_path, unemployment_path)
        if not path.is_file()
    ]
    if missing_files:
        raise FileNotFoundError(
            "Required map data file(s) are missing beside this script: "
            + ", ".join(missing_files)
        )

    state_data = pd.read_csv(unemployment_path)
    unemployment_map = folium.Map(
        location=[48, -102],
        zoom_start=3,
        tiles=(
            "https://server.arcgisonline.com/ArcGIS/rest/services/"
            "World_Street_Map/MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Esri",
    )

    folium.Choropleth(
        geo_data=str(geojson_path),
        name="choropleth",
        data=state_data,
        columns=["State", "Unemployment"],
        key_on="feature.id",
        fill_color="YlGn",
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name="Unemployment Rate (%)",
    ).add_to(unemployment_map)
    folium.LayerControl().add_to(unemployment_map)

    file_path = Path(__file__).with_name("us_unemployment_map.html")
    unemployment_map.save(file_path)
    webbrowser.open(file_path.resolve().as_uri())


if __name__ == "__main__":
    main()
