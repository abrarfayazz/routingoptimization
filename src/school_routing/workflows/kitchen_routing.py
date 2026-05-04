from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import folium
import pandas as pd
from sklearn.cluster import KMeans

from school_routing.geo import haversine_distance, route_length_haversine
from school_routing.io import clean_coordinates, ensure_output_parent, load_table
from school_routing.ors import ORSClient


@dataclass(slots=True)
class KitchenRoutingConfig:
    stops_path: str
    output_dir: str
    mandal_col: str = "mandal"
    name_col: str = "name"
    lon_col: str = "longitude"
    lat_col: str = "latitude"
    demand_col: str = "demand_units"
    kitchen_flag_col: str = "is_kitchen"
    trucks_col: str = "trucks"
    max_route_km: float = 95.0
    max_stops_per_route: int = 48


def _nearest_neighbor_route(
    start: tuple[float, float],
    stops: list[dict],
    *,
    lon_key: str,
    lat_key: str,
    max_route_km: float,
    max_stops: int,
) -> list[dict]:
    remaining = stops.copy()
    route: list[dict] = []
    current = start
    while remaining and len(route) < max_stops:
        next_stop = min(
            remaining,
            key=lambda row: haversine_distance(
                current[0], current[1], float(row[lon_key]), float(row[lat_key])
            ),
        )
        trial_coords = [start]
        trial_coords.extend(
            (float(stop[lon_key]), float(stop[lat_key])) for stop in route + [next_stop]
        )
        trial_coords.append(start)
        if route_length_haversine(trial_coords) / 1000 > max_route_km:
            break
        route.append(next_stop)
        remaining.remove(next_stop)
        current = (float(next_stop[lon_key]), float(next_stop[lat_key]))
    return route


def _cluster_stops(stops_df: pd.DataFrame, cluster_count: int) -> list[pd.DataFrame]:
    if stops_df.empty:
        return []
    cluster_count = max(1, min(cluster_count, len(stops_df)))
    if cluster_count == 1:
        return [stops_df.reset_index(drop=True)]
    coords = stops_df[["latitude", "longitude"]].to_numpy()
    model = KMeans(n_clusters=cluster_count, random_state=42, n_init="auto")
    labeled = stops_df.copy()
    labeled["cluster_id"] = model.fit_predict(coords)
    return [
        labeled[labeled["cluster_id"] == cluster_id].drop(columns=["cluster_id"]).reset_index(drop=True)
        for cluster_id in range(cluster_count)
    ]


def build_kitchen_routes(
    config: KitchenRoutingConfig,
    *,
    ors_client: ORSClient | None = None,
) -> dict:
    ors_client = ors_client or ORSClient()
    stops_df = clean_coordinates(
        load_table(config.stops_path),
        lon_col=config.lon_col,
        lat_col=config.lat_col,
    )
    stops_df[config.kitchen_flag_col] = stops_df[config.kitchen_flag_col].astype(bool)
    stops_df[config.trucks_col] = pd.to_numeric(
        stops_df[config.trucks_col], errors="coerce"
    ).fillna(1).astype(int)
    stops_df[config.demand_col] = pd.to_numeric(
        stops_df[config.demand_col], errors="coerce"
    ).fillna(0)

    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    map_center = [
        stops_df[config.lat_col].mean(),
        stops_df[config.lon_col].mean(),
    ]
    route_map = folium.Map(location=map_center, zoom_start=10, tiles="CartoDB positron")
    colors = ["#1d4ed8", "#059669", "#dc2626", "#7c3aed", "#ea580c", "#0891b2"]
    summaries = []

    for mandal, mandal_df in stops_df.groupby(config.mandal_col):
        kitchens = mandal_df[mandal_df[config.kitchen_flag_col]]
        if kitchens.empty:
            continue
        kitchen = kitchens.iloc[0]
        kitchen_coord = (float(kitchen[config.lon_col]), float(kitchen[config.lat_col]))
        school_stops = mandal_df[~mandal_df[config.kitchen_flag_col]].reset_index(drop=True)
        cluster_frames = _cluster_stops(
            school_stops, int(kitchen[config.trucks_col])
        )

        folium.Marker(
            location=[kitchen[config.lat_col], kitchen[config.lon_col]],
            popup=f"Central kitchen: {kitchen[config.name_col]} ({mandal})",
            icon=folium.Icon(color="black", icon="industry", prefix="fa"),
        ).add_to(route_map)

        for index, cluster in enumerate(cluster_frames, start=1):
            route_stops = _nearest_neighbor_route(
                kitchen_coord,
                cluster.to_dict(orient="records"),
                lon_key=config.lon_col,
                lat_key=config.lat_col,
                max_route_km=config.max_route_km,
                max_stops=config.max_stops_per_route,
            )
            coordinates = [kitchen_coord]
            coordinates.extend(
                (float(stop[config.lon_col]), float(stop[config.lat_col])) for stop in route_stops
            )
            coordinates.append(kitchen_coord)

            route_distance_m = None
            geojson = None
            try:
                route_distance_m, geojson = ors_client.directions(coordinates)
            except Exception:
                route_distance_m = route_length_haversine(coordinates)

            total_demand = sum(float(stop[config.demand_col]) for stop in route_stops)
            summaries.append(
                {
                    "mandal": mandal,
                    "truck_number": index,
                    "kitchen_name": kitchen[config.name_col],
                    "stops_assigned": len(route_stops),
                    "route_distance_km": round((route_distance_m or 0.0) / 1000, 2),
                    "demand_units": total_demand,
                    "school_names": " | ".join(stop[config.name_col] for stop in route_stops),
                }
            )

            color = colors[(index - 1) % len(colors)]
            if geojson and geojson.get("features"):
                folium.GeoJson(
                    geojson,
                    style_function=lambda _: {"color": color, "weight": 4},
                    tooltip=f"{mandal} truck {index}",
                ).add_to(route_map)
            for stop in route_stops:
                folium.CircleMarker(
                    location=[stop[config.lat_col], stop[config.lon_col]],
                    radius=5,
                    color=color,
                    fill=True,
                    fill_opacity=0.8,
                    popup=f"{stop[config.name_col]} ({mandal})",
                ).add_to(route_map)

    summary_df = pd.DataFrame(summaries)
    summary_csv = ensure_output_parent(output_dir / "route_summary.csv")
    summary_df.to_csv(summary_csv, index=False)
    (output_dir / "route_summary.json").write_text(
        json.dumps(summaries, indent=2), encoding="utf-8"
    )
    route_map.save(str(output_dir / "route_map.html"))
    return {
        "summary_csv": str(summary_csv),
        "summary_json": str(output_dir / "route_summary.json"),
        "map_html": str(output_dir / "route_map.html"),
        "route_count": len(summaries),
    }

