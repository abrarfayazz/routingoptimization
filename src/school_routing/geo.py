from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

EARTH_RADIUS_M = 6_371_000


def haversine_distance(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Return great-circle distance in meters."""
    lon1_rad, lat1_rad, lon2_rad, lat2_rad = map(
        math.radians, [lon1, lat1, lon2, lat2]
    )
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.asin(math.sqrt(a))
    return EARTH_RADIUS_M * c


def haversine_vectorized(
    lon1: float, lat1: float, lons: Sequence[float], lats: Sequence[float]
) -> np.ndarray:
    """Return distances in meters between one point and arrays of coordinates."""
    lon1_arr, lat1_arr, lons_arr, lats_arr = map(
        np.radians, [lon1, lat1, np.asarray(lons), np.asarray(lats)]
    )
    dlon = lons_arr - lon1_arr
    dlat = lats_arr - lat1_arr
    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1_arr) * np.cos(lats_arr) * np.sin(dlon / 2) ** 2
    )
    c = 2 * np.arcsin(np.sqrt(a))
    return EARTH_RADIUS_M * c


def route_length_haversine(coords: Iterable[tuple[float, float]]) -> float:
    points = list(coords)
    if len(points) < 2:
        return 0.0
    return sum(
        haversine_distance(p1[0], p1[1], p2[0], p2[1])
        for p1, p2 in zip(points, points[1:])
    )

