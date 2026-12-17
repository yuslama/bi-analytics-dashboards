"""Build the local SQLite analytics warehouse from strictly sanitized CSV marts."""

from __future__ import annotations

import argparse
import csv
import sqlite3
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MARTS_DIR = REPO_ROOT / "csv-marts"
DEFAULT_DB_PATH = REPO_ROOT / "analytics_warehouse.sqlite"

SCHEMAS: dict[str, tuple[str, list[tuple[str, type]]]] = {
    "employee_annual_summary": (
        """
        CREATE TABLE employee_annual_summary (
            period_label TEXT PRIMARY KEY,
            unique_source_reviews INTEGER NOT NULL,
            aspect_tag_rows INTEGER NOT NULL,
            unique_review_avg_rating REAL NOT NULL
        );
        """,
        [
            ("period_label", str),
            ("unique_source_reviews", int),
            ("aspect_tag_rows", int),
            ("unique_review_avg_rating", float),
        ],
    ),
    "employee_job_family_summary": (
        """
        CREATE TABLE employee_job_family_summary (
            job_family TEXT PRIMARY KEY,
            unique_source_reviews INTEGER NOT NULL,
            total_aspect_tags INTEGER NOT NULL,
            positive_tags INTEGER NOT NULL,
            neutral_tags INTEGER NOT NULL,
            negative_tags INTEGER NOT NULL,
            positive_share_pct REAL NOT NULL,
            negative_share_pct REAL NOT NULL,
            unique_review_avg_rating REAL NOT NULL
        );
        """,
        [
            ("job_family", str),
            ("unique_source_reviews", int),
            ("total_aspect_tags", int),
            ("positive_tags", int),
            ("neutral_tags", int),
            ("negative_tags", int),
            ("positive_share_pct", float),
            ("negative_share_pct", float),
            ("unique_review_avg_rating", float),
        ],
    ),
    "union_square_categories": (
        """
        CREATE TABLE union_square_categories (
            category TEXT PRIMARY KEY,
            total_listings INTEGER NOT NULL,
            listing_share_pct REAL NOT NULL,
            mapped_listings INTEGER NOT NULL,
            unlocated_listings INTEGER NOT NULL,
            raw_distinct_types INTEGER NOT NULL,
            trimmed_distinct_types INTEGER NOT NULL,
            canonical_distinct_types INTEGER NOT NULL
        );
        """,
        [
            ("category", str),
            ("total_listings", int),
            ("listing_share_pct", float),
            ("mapped_listings", int),
            ("unlocated_listings", int),
            ("raw_distinct_types", int),
            ("trimmed_distinct_types", int),
            ("canonical_distinct_types", int),
        ],
    ),
    "union_square_zips": (
        """
        CREATE TABLE union_square_zips (
            postcode TEXT PRIMARY KEY,
            total_listings INTEGER NOT NULL,
            mapped_listings INTEGER NOT NULL,
            unlocated_listings INTEGER NOT NULL
        );
        """,
        [
            ("postcode", str),
            ("total_listings", int),
            ("mapped_listings", int),
            ("unlocated_listings", int),
        ],
    ),
    "pepsico_canonical_skus": (
        """
        CREATE TABLE pepsico_canonical_skus (
            canonical_key TEXT PRIMARY KEY,
            display_category TEXT NOT NULL,
            ownership TEXT NOT NULL,
            earliest_launch_year INTEGER,
            launch_cohort TEXT NOT NULL,
            snapshot_status TEXT NOT NULL,
            raw_row_occurrences INTEGER NOT NULL
        );
        """,
        [
            ("canonical_key", str),
            ("display_category", str),
            ("ownership", str),
            ("earliest_launch_year", int),
            ("launch_cohort", str),
            ("snapshot_status", str),
            ("raw_row_occurrences", int),
        ],
    ),
    "pepsico_grain_summary": (
        """
        CREATE TABLE pepsico_grain_summary (
            grain_definition TEXT PRIMARY KEY,
            total_count INTEGER NOT NULL,
            active_count INTEGER NOT NULL,
            discontinued_count INTEGER NOT NULL,
            active_share_pct REAL NOT NULL
        );
        """,
        [
            ("grain_definition", str),
            ("total_count", int),
            ("active_count", int),
            ("discontinued_count", int),
            ("active_share_pct", float),
        ],
    ),
    "foodyum_products": (
        """
        CREATE TABLE foodyum_products (
            product_id TEXT PRIMARY KEY,
            product_type TEXT NOT NULL,
            brand_clean TEXT NOT NULL,
            brand_was_placeholder INTEGER NOT NULL,
            weight_grams REAL NOT NULL,
            weight_had_suffix INTEGER NOT NULL,
            price_usd REAL NOT NULL,
            avg_units_sold REAL NOT NULL,
            year_clean INTEGER NOT NULL,
            year_provenance TEXT NOT NULL,
            stock_location TEXT NOT NULL
        );
        """,
        [
            ("product_id", str),
            ("product_type", str),
            ("brand_clean", str),
            ("brand_was_placeholder", int),
            ("weight_grams", float),
            ("weight_had_suffix", int),
            ("price_usd", float),
            ("avg_units_sold", float),
            ("year_clean", int),
            ("year_provenance", str),
            ("stock_location", str),
        ],
    ),
    "coursera_level_audit": (
        """
        CREATE TABLE coursera_level_audit (
            difficulty_level TEXT PRIMARY KEY,
            pooled_rows INTEGER NOT NULL,
            unique_courses INTEGER NOT NULL,
            zero_review_courses INTEGER NOT NULL,
            pooled_mean_reviews REAL NOT NULL,
            unique_mean_reviews REAL NOT NULL,
            unique_median_reviews REAL NOT NULL
        );
        """,
        [
            ("difficulty_level", str),
            ("pooled_rows", int),
            ("unique_courses", int),
            ("zero_review_courses", int),
            ("pooled_mean_reviews", float),
            ("unique_mean_reviews", float),
            ("unique_median_reviews", float),
        ],
    ),
    "coursera_unique_courses": (
        """
        CREATE TABLE coursera_unique_courses (
            course_hash TEXT PRIMARY KEY,
            difficulty_level TEXT NOT NULL,
            rating REAL,
            review_count REAL NOT NULL,
            keyword_appearances INTEGER NOT NULL,
            is_rated INTEGER NOT NULL
        );
        """,
        [
            ("course_hash", str),
            ("difficulty_level", str),
            ("rating", float),
            ("review_count", float),
            ("keyword_appearances", int),
            ("is_rated", int),
        ],
    ),
}


def _cast(raw: str, caster: type):
    val = (raw or "").strip()
    if val == "":
        return None
    if caster is int:
        return int(float(val))
    if caster is float:
        return float(val)
    return val


def build_warehouse(marts_dir: Path = DEFAULT_MARTS_DIR, db_path: Path = DEFAULT_DB_PATH) -> dict[str, int]:
    """Create a fresh SQLite warehouse populated from sanitized CSV marts."""
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    counts: dict[str, int] = {}
    conn = sqlite3.connect(db_path)
    try:
        for table, (ddl, columns) in SCHEMAS.items():
            conn.execute(ddl)
            csv_path = marts_dir / f"{table}.csv"
            col_names = [c[0] for c in columns]
            placeholders = ", ".join("?" for _ in col_names)
            insert_sql = f"INSERT INTO {table} ({', '.join(col_names)}) VALUES ({placeholders})"

            rows = []
            with csv_path.open(encoding="utf-8-sig", newline="") as handle:
                for record in csv.DictReader(handle):
                    rows.append(tuple(_cast(record[name], caster) for name, caster in columns))
            conn.executemany(insert_sql, rows)
            counts[table] = len(rows)
        conn.commit()
    finally:
        conn.close()
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Build SQLite analytics warehouse from sanitized CSV marts.")
    parser.add_argument("--marts-dir", type=Path, default=DEFAULT_MARTS_DIR)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()

    counts = build_warehouse(args.marts_dir, args.db_path)
    print(f"Built SQLite warehouse at {args.db_path} ({len(counts)} tables):")
    for table, count in counts.items():
        print(f"  - {table}: {count:,} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
