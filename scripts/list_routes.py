#!/usr/bin/env python3
"""Utility script to list Next.js app routes.

The script walks the `app/` directory and prints a table with the
corresponding route path and the file that defines it. Group routes, named
layouts, and parallel routes are automatically skipped, matching the routing
conventions documented in the Next.js App Router docs.

Example usage:
    python scripts/list_routes.py            # human readable table
    python scripts/list_routes.py --json     # machine-readable JSON
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

APP_DIRECTORY = Path(__file__).resolve().parent.parent / "app"
ROUTE_ENTRY_FILENAMES = {
    "page",
    "route",
}


@dataclass
class RouteEntry:
    """Represents a single route entry discovered in the app directory."""

    url_path: str
    file_path: Path

    def as_dict(self) -> dict[str, str]:
        return {
            "path": self.url_path,
            "file": str(self.file_path.as_posix()),
        }


def extract_segment_name(directory_name: str) -> Optional[str]:
    """Return the URL segment represented by a directory name.

    Next.js uses several directory naming conventions:
    - `(group)` directories influence layout but are not part of the URL.
    - `@slot` directories are parallel routes and are not part of the URL.
    - Dynamic segments, e.g. `[id]`, map directly to the URL.
    - Catch-all segments, e.g. `[...slug]`, are already URL-friendly.

    The function returns ``None`` when the directory name should not be part of
    the URL.
    """

    if not directory_name:
        return None

    if directory_name.startswith("(") and directory_name.endswith(")"):
        return None

    if directory_name.startswith("@"):
        return None

    return directory_name


def find_route_files(directory: Path) -> Iterable[Path]:
    """Yield files that represent a valid route entry within ``directory``."""

    for file in directory.iterdir():
        if not file.is_file():
            continue

        if file.stem in ROUTE_ENTRY_FILENAMES:
            yield file


def traverse_routes(
    directory: Path, segments: List[str], base_directory: Path
) -> Iterable[RouteEntry]:
    """Recursively traverse the ``app`` directory and yield route entries."""

    for file in find_route_files(directory):
        url_path = "/" + "/".join(seg for seg in segments if seg)
        url_path = url_path.replace("//", "/")
        if url_path != "/" and url_path.endswith("/"):
            url_path = url_path[:-1]

        relative_file = file.relative_to(base_directory)
        yield RouteEntry(url_path=url_path, file_path=relative_file)

    for child in sorted(directory.iterdir()):
        if not child.is_dir():
            continue

        segment = extract_segment_name(child.name)
        next_segments = segments if segment is None else [*segments, segment]

        yield from traverse_routes(child, next_segments, base_directory)


def load_routes(app_directory: Path) -> List[RouteEntry]:
    """Load route entries from the given ``app_directory``."""

    app_directory = app_directory.resolve()

    if not app_directory.exists():
        raise SystemExit(f"App directory '{app_directory}' was not found.")

    return sorted(
        traverse_routes(app_directory, [], app_directory),
        key=lambda entry: entry.url_path,
    )


def render_table(routes: Iterable[RouteEntry]) -> str:
    """Render a simple table representing the routes."""

    rows = [(route.url_path, str(route.file_path)) for route in routes]
    if not rows:
        return "No routes found."

    path_width = max(len(path) for path, _ in rows)
    file_width = max(len(file) for _, file in rows)

    header = f"{'Route'.ljust(path_width)} | File".ljust(path_width + file_width + 3)
    separator = f"{'-' * path_width}-+-{'-' * file_width}"
    body = "\n".join(
        f"{path.ljust(path_width)} | {file}" for path, file in rows
    )

    return "\n".join([header, separator, body])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="List Next.js app routes")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the results as JSON instead of a table.",
    )
    parser.add_argument(
        "--app",
        type=Path,
        default=APP_DIRECTORY,
        help="Path to the Next.js app directory (defaults to the repo's app/).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    routes = load_routes(args.app)

    if args.json:
        print(json.dumps([route.as_dict() for route in routes], indent=2))
    else:
        print(render_table(routes))


if __name__ == "__main__":
    main()
