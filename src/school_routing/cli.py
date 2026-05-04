from __future__ import annotations

import argparse

from school_routing.workflows.facility_assignment import (
    FacilityAssignmentConfig,
    assign_nearest_facility,
)
from school_routing.workflows.kitchen_routing import (
    KitchenRoutingConfig,
    build_kitchen_routes,
)
from school_routing.workflows.school_access import (
    SchoolAccessConfig,
    build_school_access_table,
)


def _parse_radius_list(raw: str) -> list[int]:
    return [int(part.strip()) for part in raw.split(",") if part.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="school-routing")
    subparsers = parser.add_subparsers(dest="command", required=True)

    nearest = subparsers.add_parser("nearest-facility")
    nearest.add_argument("--origins", required=True)
    nearest.add_argument("--destinations", required=True)
    nearest.add_argument("--output", required=True)
    nearest.add_argument("--origin-id-col", default="origin_id")
    nearest.add_argument("--origin-name-col", default="origin_name")
    nearest.add_argument("--origin-lon-col", default="longitude")
    nearest.add_argument("--origin-lat-col", default="latitude")
    nearest.add_argument("--destination-id-col", default="destination_id")
    nearest.add_argument("--destination-name-col", default="destination_name")
    nearest.add_argument("--destination-lon-col", default="longitude")
    nearest.add_argument("--destination-lat-col", default="latitude")
    nearest.add_argument("--radius-meters", default="1000,3000,5000")

    access = subparsers.add_parser("school-access")
    access.add_argument("--habitations", required=True)
    access.add_argument("--schools", required=True)
    access.add_argument("--output", required=True)
    access.add_argument("--max-radius-m", type=int, default=50000)

    kitchen = subparsers.add_parser("kitchen-routes")
    kitchen.add_argument("--stops", required=True)
    kitchen.add_argument("--output-dir", required=True)
    kitchen.add_argument("--max-route-km", type=float, default=95.0)
    kitchen.add_argument("--max-stops-per-route", type=int, default=48)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "nearest-facility":
        assign_nearest_facility(
            FacilityAssignmentConfig(
                origins_path=args.origins,
                destinations_path=args.destinations,
                output_path=args.output,
                origin_id_col=args.origin_id_col,
                origin_name_col=args.origin_name_col,
                origin_lon_col=args.origin_lon_col,
                origin_lat_col=args.origin_lat_col,
                destination_id_col=args.destination_id_col,
                destination_name_col=args.destination_name_col,
                destination_lon_col=args.destination_lon_col,
                destination_lat_col=args.destination_lat_col,
                radius_meters=_parse_radius_list(args.radius_meters),
            )
        )
        return

    if args.command == "school-access":
        build_school_access_table(
            SchoolAccessConfig(
                habitations_path=args.habitations,
                schools_path=args.schools,
                output_path=args.output,
                max_radius_m=args.max_radius_m,
            )
        )
        return

    if args.command == "kitchen-routes":
        build_kitchen_routes(
            KitchenRoutingConfig(
                stops_path=args.stops,
                output_dir=args.output_dir,
                max_route_km=args.max_route_km,
                max_stops_per_route=args.max_stops_per_route,
            )
        )

