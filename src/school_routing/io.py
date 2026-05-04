from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported tabular file type: {path.suffix}")


def clean_coordinates(
    df: pd.DataFrame, *, lon_col: str, lat_col: str
) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned[lon_col] = pd.to_numeric(cleaned[lon_col], errors="coerce")
    cleaned[lat_col] = pd.to_numeric(cleaned[lat_col], errors="coerce")
    cleaned = cleaned.dropna(subset=[lon_col, lat_col])
    cleaned = cleaned[
        cleaned[lon_col].between(-180, 180) & cleaned[lat_col].between(-90, 90)
    ]
    return cleaned.reset_index(drop=True)


def ensure_output_parent(path: str | Path) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path

