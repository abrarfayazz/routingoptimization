from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from school_routing.geo import haversine_vectorized
from school_routing.io import clean_coordinates, ensure_output_parent, load_table
from school_routing.ors import ORSClient


@dataclass(slots=True)
class AccessCategory:
    label: str
    school_category_value: str


@dataclass(slots=True)
class SchoolAccessConfig:
    habitations_path: str
    schools_path: str
    output_path: str
    habitation_name_col: str = "habitation"
    habitation_lon_col: str = "longitude"
    habitation_lat_col: str = "latitude"
    school_name_col: str = "school_name"
    school_code_col: str = "school_code"
    school_category_col: str = "cat"
    school_lon_col: str = "longitude"
    school_lat_col: str = "latitude"
    max_radius_m: int = 50_000


DEFAULT_ACCESS_CATEGORIES = [
    AccessCategory(label="primary", school_category_value="PRIMARY"),
    AccessCategory(label="upper_primary", school_category_value="UPPER PRIMARY SCHOOL"),
    AccessCategory(label="high_school", school_category_value="HIGH SCHOOL"),
]


def build_school_access_table(
    config: SchoolAccessConfig,
    *,
    categories: list[AccessCategory] | None = None,
    ors_client: ORSClient | None = None,
) -> pd.DataFrame:
    ors_client = ors_client or ORSClient()
    categories = categories or DEFAULT_ACCESS_CATEGORIES

    habitations = clean_coordinates(
        load_table(config.habitations_path),
        lon_col=config.habitation_lon_col,
        lat_col=config.habitation_lat_col,
    )
    schools = clean_coordinates(
        load_table(config.schools_path),
        lon_col=config.school_lon_col,
        lat_col=config.school_lat_col,
    )
    schools[config.school_category_col] = (
        schools[config.school_category_col].astype(str).str.strip().str.upper()
    )

    category_frames: dict[str, pd.DataFrame] = {}
    category_coords: dict[str, tuple] = {}
    for category in categories:
        frame = schools[
            schools[config.school_category_col] == category.school_category_value
        ].reset_index(drop=True)
        category_frames[category.label] = frame
        category_coords[category.label] = (
            frame[config.school_lon_col].to_numpy(),
            frame[config.school_lat_col].to_numpy(),
        )

    rows: list[dict] = []
    for habitation in habitations.to_dict(orient="records"):
        row = dict(habitation)
        source = (
            float(habitation[config.habitation_lon_col]),
            float(habitation[config.habitation_lat_col]),
        )
        for category in categories:
            frame = category_frames[category.label]
            lons, lats = category_coords[category.label]
            candidates = []
            if not frame.empty:
                distances = haversine_vectorized(source[0], source[1], lons, lats)
                candidate_ids = [i for i, dist in enumerate(distances) if dist <= config.max_radius_m]
                candidates = frame.iloc[candidate_ids].to_dict(orient="records")
            nearest, distance_m = ors_client.nearest_record(
                source,
                candidates,
                lon_key=config.school_lon_col,
                lat_key=config.school_lat_col,
            )
            prefix = category.label
            row[f"{prefix}_school_name"] = None if nearest is None else nearest[config.school_name_col]
            row[f"{prefix}_school_code"] = None if nearest is None else nearest[config.school_code_col]
            row[f"{prefix}_distance_m"] = distance_m
        rows.append(row)

    result = pd.DataFrame(rows)
    ensure_output_parent(config.output_path)
    result.to_csv(config.output_path, index=False)
    return result

