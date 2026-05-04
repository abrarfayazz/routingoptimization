from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass(slots=True)
class ORSClient:
    base_url: str = "http://localhost:8080/ors"
    profile: str = "driving-car"
    timeout: int = 120
    batch_size: int = 50
    retries: int = 3
    backoff_factor: float = 0.5

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        self.session = requests.Session()
        retry = Retry(
            total=self.retries,
            backoff_factor=self.backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def matrix_distances(
        self, source: tuple[float, float], destinations: list[tuple[float, float]]
    ) -> list[float | None]:
        if not destinations:
            return []

        coordinates = [[source[0], source[1]]] + [[lon, lat] for lon, lat in destinations]
        payload = {
            "locations": coordinates,
            "sources": [0],
            "destinations": list(range(1, len(coordinates))),
            "metrics": ["distance"],
            "units": "m",
        }
        response = self.session.post(
            f"{self.base_url}/v2/matrix/{self.profile}",
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        matrix = data.get("distances")
        if not isinstance(matrix, list) or not matrix or not isinstance(matrix[0], list):
            raise ValueError("Unexpected ORS matrix response")
        return [value if isinstance(value, (int, float)) else None for value in matrix[0]]

    def nearest_record(
        self,
        source: tuple[float, float],
        records: list[dict[str, Any]],
        *,
        lon_key: str,
        lat_key: str,
    ) -> tuple[dict[str, Any] | None, float | None]:
        if not records:
            return None, None

        nearest: dict[str, Any] | None = None
        min_distance: float | None = None
        destinations_per_batch = max(1, self.batch_size - 1)

        for start in range(0, len(records), destinations_per_batch):
            batch = records[start : start + destinations_per_batch]
            distances = self.matrix_distances(
                source,
                [(float(row[lon_key]), float(row[lat_key])) for row in batch],
            )
            for row, distance in zip(batch, distances):
                if distance is None:
                    continue
                if min_distance is None or distance < min_distance:
                    min_distance = float(distance)
                    nearest = row
        return nearest, min_distance

    def directions(
        self, coordinates: list[tuple[float, float]]
    ) -> tuple[float, dict[str, Any] | None]:
        if len(coordinates) < 2:
            return 0.0, None
        payload = {"coordinates": [[lon, lat] for lon, lat in coordinates]}
        response = self.session.post(
            f"{self.base_url}/v2/directions/{self.profile}/geojson",
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        features = data.get("features") or []
        if not features:
            return 0.0, None
        summary = features[0].get("properties", {}).get("summary", {})
        return float(summary.get("distance", 0.0)), data

