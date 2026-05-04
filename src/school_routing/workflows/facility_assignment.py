from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from school_routing.geo import haversine_vectorized
from school_routing.io import clean_coordinates, ensure_output_parent, load_table
from school_routing.ors import ORSClient


@dataclass(slots=True)
class FacilityAssignmentConfig:
    origins_path: str
    destinations_path: str
    output_path: str
    origin_id_col: str
    origin_name_col: str
    origin_lon_col: str
    origin_lat_col: str
    destination_id_col: str
    destination_name_col: str
    destination_lon_col: str
    destination_lat_col: str
    radius_meters: list[int]


def assign_nearest_facility(
    config: FacilityAssignmentConfig,
    *,
    ors_client: ORSClient | None = None,
) -> pd.DataFrame:
    ors_client = ors_client or ORSClient()

    origins = clean_coordinates(
        load_table(config.origins_path),
        lon_col=config.origin_lon_col,
        lat_col=config.origin_lat_col,
    )
    destinations = clean_coordinates(
        load_table(config.destinations_path),
        lon_col=config.destination_lon_col,
        lat_col=config.destination_lat_col,
    )

    destination_records = destinations.to_dict(orient="records")
    destination_lons = destinations[config.destination_lon_col].to_numpy()
    destination_lats = destinations[config.destination_lat_col].to_numpy()

    rows: list[dict[str, Any]] = []
    for origin in origins.to_dict(orient="records"):
        source = (float(origin[config.origin_lon_col]), float(origin[config.origin_lat_col]))
        straight_line = haversine_vectorized(
            source[0], source[1], destination_lons, destination_lats
        )
        matched_record = None
        matched_distance = None
        buffer_used = None

        for radius in config.radius_meters:
            candidate_indices = [i for i, dist in enumerate(straight_line) if dist <= radius]
            candidates = [destination_records[i] for i in candidate_indices]
            matched_record, matched_distance = ors_client.nearest_record(
                source,
                candidates,
                lon_key=config.destination_lon_col,
                lat_key=config.destination_lat_col,
            )
            if matched_record is not None:
                buffer_used = radius
                break

        row = {
            config.origin_id_col: origin[config.origin_id_col],
            config.origin_name_col: origin[config.origin_name_col],
            config.origin_lon_col: origin[config.origin_lon_col],
            config.origin_lat_col: origin[config.origin_lat_col],
            "nearest_destination_id": None,
            "nearest_destination_name": None,
            "distance_m": matched_distance,
            "buffer_used_m": buffer_used,
            "status": "matched" if matched_record is not None else "unmatched",
        }
        if matched_record is not None:
            row["nearest_destination_id"] = matched_record[config.destination_id_col]
            row["nearest_destination_name"] = matched_record[config.destination_name_col]
        rows.append(row)

    result = pd.DataFrame(rows)
    ensure_output_parent(config.output_path)
    result.to_csv(config.output_path, index=False)
    return result

