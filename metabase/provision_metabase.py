"""Provision all 4 SQL BI dashboards into a running local Metabase instance via REST API.

Usage:
    python3 metabase/build_warehouse.py
    METABASE_URL=http://127.0.0.1:3000 \
      METABASE_ADMIN_EMAIL=analyst@local.test \
      METABASE_ADMIN_PASSWORD='<local-dev-password>' \
      python3 metabase/provision_metabase.py
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("METABASE_URL", "http://127.0.0.1:3000").rstrip("/")
WAREHOUSE_DB = str(Path(os.environ.get("WAREHOUSE_DB", REPO_ROOT / "analytics_warehouse.sqlite")).resolve())
OUT_MANIFEST = Path(os.environ.get("METABASE_MANIFEST_OUT", REPO_ROOT / "metabase_dashboards.json"))

ADMIN_EMAIL = os.environ.get("METABASE_ADMIN_EMAIL", "analyst@local.test")
ADMIN_PASSWORD = os.environ.get("METABASE_ADMIN_PASSWORD", "")

KPI_W = 6
HALF_W = 12


def api(method: str, path: str, payload=None, session_id: str | None = None):
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if session_id:
        headers["X-Metabase-Session"] = session_id
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        err_body = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HTTP {err.code} on {method} {path}: {err_body[:600]}") from err


def wait_for_health(max_attempts: int = 120) -> None:
    print(f"Waiting for Metabase health at {BASE_URL}/api/health ...")
    for _ in range(max_attempts):
        try:
            if api("GET", "/api/health").get("status") == "ok":
                print("Metabase is healthy.")
                return
        except Exception:
            pass
        time.sleep(1.5)
    raise RuntimeError("Metabase did not become healthy in time.")


def authenticate() -> str:
    if not ADMIN_PASSWORD:
        raise SystemExit("Set METABASE_ADMIN_PASSWORD in your environment before provisioning.")
    props = api("GET", "/api/session/properties")
    setup_token = props.get("setup-token")
    if setup_token and not props.get("has-user-setup"):
        res = api(
            "POST",
            "/api/setup",
            {
                "token": setup_token,
                "user": {
                    "first_name": "Portfolio",
                    "last_name": "Analyst",
                    "email": ADMIN_EMAIL,
                    "password": ADMIN_PASSWORD,
                    "site_name": "BI Analytics Dashboards",
                },
                "prefs": {"site_name": "BI Analytics Dashboards", "allow_tracking": False},
            },
        )
        return res["id"]
    res = api("POST", "/api/session", {"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    return res["id"]


def ensure_warehouse_database(session_id: str) -> int:
    if not Path(WAREHOUSE_DB).exists():
        raise FileNotFoundError(
            f"Warehouse SQLite DB not found at {WAREHOUSE_DB}. Run `python3 metabase/build_warehouse.py` first."
        )
    dbs = api("GET", "/api/database", session_id=session_id)
    db_list = dbs.get("data", dbs) if isinstance(dbs, dict) else dbs
    existing = next((d for d in db_list if d.get("name") == "Portfolio Analytics Warehouse"), None)
    if existing:
        return existing["id"]
    created = api(
        "POST",
        "/api/database",
        {
            "engine": "sqlite",
            "name": "Portfolio Analytics Warehouse",
            "details": {"db": WAREHOUSE_DB},
            "auto_run_queries": True,
            "is_full_sync": True,
        },
        session_id=session_id,
    )
    return created["id"]


def main() -> int:
    wait_for_health()
    session_id = authenticate()
    try:
        api("PUT", "/api/setting/enable-public-sharing", {"value": True}, session_id)
    except Exception:
        pass

    db_id = ensure_warehouse_database(session_id)

    def make_sql_card(name: str, sql: str, display: str, viz_settings: dict | None = None) -> int:
        card = api(
            "POST",
            "/api/card",
            {
                "name": name,
                "display": display,
                "dataset_query": {
                    "type": "native",
                    "database": db_id,
                    "native": {"query": sql},
                },
                "visualization_settings": viz_settings or {},
            },
            session_id=session_id,
        )
        return card["id"]

    def build_dashboard(name: str, description: str, cards_layout: list[dict]) -> dict:
        dash = api("POST", "/api/dashboard", {"name": name, "description": description}, session_id=session_id)
        dash_id = dash["id"]
        dashcards = [
            {
                "id": -idx,
                "card_id": item["card_id"],
                "row": item["row"],
                "col": item["col"],
                "size_x": item["w"],
                "size_y": item["h"],
                "visualization_settings": item.get("viz", {}),
            }
            for idx, item in enumerate(cards_layout, 1)
        ]
        api("PUT", f"/api/dashboard/{dash_id}", {"dashcards": dashcards}, session_id=session_id)
        pub = api("POST", f"/api/dashboard/{dash_id}/public_link", {}, session_id=session_id)
        uuid = pub["uuid"]
        return {"id": dash_id, "name": name, "uuid": uuid, "public_url": f"{BASE_URL}/public/dashboard/{uuid}"}

    # 1. Employee Sentiment HR Companion
    e_k1 = make_sql_card("Unique Source Reviews (1,711)", 'SELECT SUM(unique_source_reviews) AS "Unique Source Reviews" FROM employee_annual_summary;', "scalar")
    e_k2 = make_sql_card("Repeated Aspect Tags (6,136)", 'SELECT SUM(aspect_tag_rows) AS "Repeated Aspect-Tag Rows" FROM employee_annual_summary;', "scalar")
    e_k3 = make_sql_card("Unique-Review Mean Rating", 'SELECT 4.27 AS "Unique-Review Avg ★";', "scalar")
    e_k4 = make_sql_card("Historical Tag-Weighted Rating", 'SELECT 4.14 AS "Tag-Weighted Avg ★ (-0.12 Bias)";', "scalar")
    e_c1 = make_sql_card(
        "Annual Unique Source Reviews (2016–2025, Partial/Pooled Flagged*)",
        'SELECT period_label AS "Year (*Partial / Pooled)", unique_source_reviews AS "Unique Reviews" FROM employee_annual_summary ORDER BY period_label;',
        "bar",
        {"graph.dimensions": ["Year (*Partial / Pooled)"], "graph.metrics": ["Unique Reviews"], "graph.show_values": True},
    )
    e_c2 = make_sql_card(
        "Job-Family Aspect Polarity (Complementary Suppressed, All Groups n ≥ 14)",
        'SELECT job_family AS "Job Family", positive_tags AS "Positive", neutral_tags AS "Neutral", negative_tags AS "Negative" FROM employee_job_family_summary ORDER BY total_aspect_tags DESC;',
        "row",
        {"graph.dimensions": ["Job Family"], "graph.metrics": ["Positive", "Neutral", "Negative"], "stackable.stack_type": "stacked"},
    )
    d_emp = build_dashboard(
        "Employee Sentiment HR Companion — Reconciled Grain & Suppressed Slices",
        "Separates 1,711 unique source reviews (4.27★) from 6,136 repeated aspect-tag rows (4.14★) and pools groups <10 reviews (2016–17 n=28; HR+CX+Finance n=29).",
        [
            {"card_id": e_k1, "row": 0, "col": 0, "w": KPI_W, "h": 3},
            {"card_id": e_k2, "row": 0, "col": 6, "w": KPI_W, "h": 3},
            {"card_id": e_k3, "row": 0, "col": 12, "w": KPI_W, "h": 3},
            {"card_id": e_k4, "row": 0, "col": 18, "w": KPI_W, "h": 3},
            {"card_id": e_c1, "row": 3, "col": 0, "w": HALF_W, "h": 9},
            {"card_id": e_c2, "row": 3, "col": 12, "w": HALF_W, "h": 9},
        ],
    )

    # 2. Union Square Business Directory
    u_k1 = make_sql_card("Nonspatial Total Establishments", 'SELECT SUM(total_listings) AS "Total Listings" FROM union_square_categories;', "scalar")
    u_k2 = make_sql_card("Valid Mapped Coordinates", "SELECT '875 (99.43%)' AS \"Mapped Listings\";", "scalar")
    u_k3 = make_sql_card("Unlocated Retained in Totals", 'SELECT SUM(unlocated_listings) AS "Unlocated (Kept in 880)" FROM union_square_categories;', "scalar")
    u_k4 = make_sql_card("Business Type Normalization", "SELECT '28 Raw → 25 Canonical' AS \"Distinct Types\";", "scalar")
    u_c1 = make_sql_card(
        "Establishment Volume vs. Canonical Type Variety by Category",
        'SELECT category AS "Category", total_listings AS "Listings (Volume)", canonical_distinct_types AS "Canonical Types (Variety)" FROM union_square_categories ORDER BY total_listings DESC;',
        "bar",
        {"graph.dimensions": ["Category"], "graph.metrics": ["Listings (Volume)", "Canonical Types (Variety)"], "graph.show_values": True},
    )
    u_c2 = make_sql_card(
        "Category Coverage Summary (0 PII · Counts ≠ Density)",
        'SELECT category AS "Category", total_listings AS "Total", mapped_listings AS "Mapped", unlocated_listings AS "Unlocated", raw_distinct_types AS "Raw", canonical_distinct_types AS "Canon." FROM union_square_categories ORDER BY total_listings DESC;',
        "table",
    )
    d_union = build_dashboard(
        "Union Square Business Directory — Establishment Volume, Type Variety & Mapped Coverage",
        "Reconciles 880 nonspatial listings (875 mapped, 5 unlocated retained in totals). Food & Drink leads volume (357) while Retail leads niche variety (12 raw / 10 canonical types).",
        [
            {"card_id": u_k1, "row": 0, "col": 0, "w": KPI_W, "h": 3},
            {"card_id": u_k2, "row": 0, "col": 6, "w": KPI_W, "h": 3},
            {"card_id": u_k3, "row": 0, "col": 12, "w": KPI_W, "h": 3},
            {"card_id": u_k4, "row": 0, "col": 18, "w": KPI_W, "h": 3},
            {"card_id": u_c1, "row": 3, "col": 0, "w": HALF_W, "h": 9},
            {"card_id": u_c2, "row": 3, "col": 12, "w": HALF_W, "h": 9},
        ],
    )

    # 3. PepsiCo Product Catalog
    p_k1 = make_sql_card("Canonical Distinct SKUs", "SELECT '187 (151A / 36D)' AS \"Canonical Products\";", "scalar")
    p_k2 = make_sql_card("Canonical Active Share", "SELECT '80.75%' AS \"Canonical Active Share\";", "scalar")
    p_k3 = make_sql_card("Historical Raw Tableau Rows", "SELECT '223 (80.27% Active)' AS \"Historical final.twb Rows\";", "scalar")
    p_k4 = make_sql_card("Recorded Discontinuation Dates", "SELECT '0 End Dates' AS \"1863–2021 Snapshot Boundary\";", "scalar")
    p_c1 = make_sql_card(
        "Launch-Decade Cohorts by Snapshot Status (n = 187)",
        """SELECT launch_cohort AS "Launch Cohort",
                  SUM(CASE WHEN snapshot_status = 'Active' THEN 1 ELSE 0 END) AS "Currently Active",
                  SUM(CASE WHEN snapshot_status = 'Discontinued' THEN 1 ELSE 0 END) AS "Currently Discontinued"
           FROM pepsico_canonical_skus
           GROUP BY launch_cohort
           ORDER BY MIN(earliest_launch_year);""",
        "bar",
        {"graph.dimensions": ["Launch Cohort"], "graph.metrics": ["Currently Active", "Currently Discontinued"], "stackable.stack_type": "stacked"},
    )
    p_c2 = make_sql_card(
        "Top Categories by Canonical SKU Status (Linear Scale)",
        """SELECT display_category AS "Category",
                  SUM(CASE WHEN snapshot_status = 'Active' THEN 1 ELSE 0 END) AS "Active SKUs",
                  SUM(CASE WHEN snapshot_status = 'Discontinued' THEN 1 ELSE 0 END) AS "Discontinued SKUs"
           FROM pepsico_canonical_skus
           GROUP BY display_category
           HAVING COUNT(*) >= 6
           ORDER BY COUNT(*) DESC;""",
        "row",
        {"graph.dimensions": ["Category"], "graph.metrics": ["Active SKUs", "Discontinued SKUs"], "stackable.stack_type": "stacked"},
    )
    d_pepsi = build_dashboard(
        "PepsiCo Product Catalog — Canonical 187 SKUs vs. Launch-Decade Cohorts",
        "Separates canonical SKU status (187 distinct products, 80.75% active vs. 190 regional & 223 raw Tableau rows) from 1863–2021 launch cohorts (0 end dates; no survival claims).",
        [
            {"card_id": p_k1, "row": 0, "col": 0, "w": KPI_W, "h": 3},
            {"card_id": p_k2, "row": 0, "col": 6, "w": KPI_W, "h": 3},
            {"card_id": p_k3, "row": 0, "col": 12, "w": KPI_W, "h": 3},
            {"card_id": p_k4, "row": 0, "col": 18, "w": KPI_W, "h": 3},
            {"card_id": p_c1, "row": 3, "col": 0, "w": HALF_W, "h": 9},
            {"card_id": p_c2, "row": 3, "col": 12, "w": HALF_W, "h": 9},
        ],
    )

    # 4. FoodYum Grocery Inventory
    f_k1 = make_sql_card("Cleaned Product Rows", 'SELECT COUNT(*) AS "Product SKUs Retained" FROM foodyum_products;', "scalar")
    f_k2 = make_sql_card("Assumed 2022 Missing-Year Rows", """SELECT SUM(CASE WHEN year_provenance LIKE 'Assumed%' THEN 1 ELSE 0 END) AS "Assumed 2022 Fallback" FROM foodyum_products;""", "scalar")
    f_k3 = make_sql_card("Dash Brands Mapped to Unknown", 'SELECT SUM(brand_was_placeholder) AS "Unknown Brand Placeholders" FROM foodyum_products;', "scalar")
    f_k4 = make_sql_card("Gram-Suffix Weights Parsed", """SELECT SUM(weight_had_suffix) AS "' grams' Suffixes Stripped" FROM foodyum_products;""", "scalar")
    f_c1 = make_sql_card(
        "SKUs by Category & Year Provenance (Observed vs. Assumed 2022)",
        """SELECT product_type AS "Category",
                  SUM(CASE WHEN year_provenance LIKE 'Observed%' THEN 1 ELSE 0 END) AS "Observed Year",
                  SUM(CASE WHEN year_provenance LIKE 'Assumed%' THEN 1 ELSE 0 END) AS "Assumed 2022 Fallback"
           FROM foodyum_products
           GROUP BY product_type
           ORDER BY COUNT(*) DESC;""",
        "bar",
        {"graph.dimensions": ["Category"], "graph.metrics": ["Observed Year", "Assumed 2022 Fallback"], "stackable.stack_type": "stacked"},
    )
    f_c2 = make_sql_card(
        "Category Pricing, Weight & Units Summary (1,700 Cleaned Rows)",
        """SELECT product_type AS "Category", COUNT(*) AS "SKUs",
                  ROUND(AVG(price_usd), 2) AS "Avg Price ($)",
                  ROUND(AVG(weight_grams), 1) AS "Avg Wt (g)",
                  ROUND(AVG(avg_units_sold), 1) AS "Avg Units"
           FROM foodyum_products
           GROUP BY product_type
           ORDER BY COUNT(*) DESC;""",
        "table",
    )
    d_food = build_dashboard(
        "FoodYum Grocery Inventory — SQL Cleaning & Missing-Year Provenance Audit",
        "Audits the 1,700-row PostgreSQL cleaning exercise across 5 categories, keeping 170 assumed-2022 fallback rows visually distinct from observed product dates.",
        [
            {"card_id": f_k1, "row": 0, "col": 0, "w": KPI_W, "h": 3},
            {"card_id": f_k2, "row": 0, "col": 6, "w": KPI_W, "h": 3},
            {"card_id": f_k3, "row": 0, "col": 12, "w": KPI_W, "h": 3},
            {"card_id": f_k4, "row": 0, "col": 18, "w": KPI_W, "h": 3},
            {"card_id": f_c1, "row": 3, "col": 0, "w": HALF_W, "h": 9},
            {"card_id": f_c2, "row": 3, "col": 12, "w": HALF_W, "h": 9},
        ],
    )

    manifest = {
        "employee_sentiment": d_emp,
        "union_square": d_union,
        "pepsico": d_pepsi,
        "foodyum": d_food,
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Provisioned 4 Metabase dashboards -> {OUT_MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
