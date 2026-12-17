"""Automated data-reconciliation, privacy-suppression, and SQL execution tests for the BI suite."""

from __future__ import annotations

import csv
import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from metabase.build_warehouse import build_warehouse

REPO_ROOT = Path(__file__).resolve().parent.parent
MARTS_DIR = REPO_ROOT / "csv-marts"
SQL_DIR = REPO_ROOT / "metabase" / "sql"
DATA_DIR = REPO_ROOT / "data"


class TestBIAnalyticsDashboards(unittest.TestCase):
    def test_employee_marts_enforce_complementary_suppression_and_exact_totals(self):
        with (MARTS_DIR / "employee_annual_summary.csv").open(encoding="utf-8-sig") as f:
            annual = list(csv.DictReader(f))
        with (MARTS_DIR / "employee_job_family_summary.csv").open(encoding="utf-8-sig") as f:
            families = list(csv.DictReader(f))

        self.assertEqual(sum(int(r["unique_source_reviews"]) for r in annual), 1711)
        self.assertEqual(sum(int(r["aspect_tag_rows"]) for r in annual), 6136)
        self.assertTrue(all(int(r["unique_source_reviews"]) >= 10 for r in annual))

        self.assertEqual(sum(int(r["unique_source_reviews"]) for r in families), 1711)
        self.assertEqual(sum(int(r["total_aspect_tags"]) for r in families), 6136)
        self.assertTrue(all(int(r["unique_source_reviews"]) >= 10 for r in families))
        # Ensure isolated <10 Legal/HR cells never appear unpooled
        family_names = {r["job_family"] for r in families}
        self.assertNotIn("Legal", family_names)
        self.assertNotIn("HR", family_names)

    def test_union_square_marts_reconcile_volume_variety_and_zip_codes(self):
        with (MARTS_DIR / "union_square_categories.csv").open(encoding="utf-8-sig") as f:
            cats = list(csv.DictReader(f))
        with (MARTS_DIR / "union_square_zips.csv").open(encoding="utf-8-sig") as f:
            zips = list(csv.DictReader(f))

        self.assertEqual(sum(int(r["total_listings"]) for r in cats), 880)
        self.assertEqual(sum(int(r["mapped_listings"]) for r in cats), 875)
        self.assertEqual(sum(int(r["unlocated_listings"]) for r in cats), 5)
        self.assertEqual(sum(int(r["raw_distinct_types"]) for r in cats), 28)
        self.assertEqual(sum(int(r["trimmed_distinct_types"]) for r in cats), 27)
        self.assertEqual(sum(int(r["canonical_distinct_types"]) for r in cats), 25)

        zip_map = {r["postcode"]: int(r["total_listings"]) for r in zips}
        self.assertEqual(zip_map, {"10003": 626, "10011": 252, "10010": 1, "10013": 1})
        self.assertEqual(sum(int(r["mapped_listings"]) for r in zips), 875)

    def test_pepsico_foodyum_and_coursera_marts_reconcile(self):
        with (MARTS_DIR / "pepsico_canonical_skus.csv").open(encoding="utf-8-sig") as f:
            skus = list(csv.DictReader(f))
        self.assertEqual(len(skus), 187)
        self.assertEqual(sum(1 for r in skus if r["snapshot_status"] == "Active"), 151)
        self.assertEqual(sum(1 for r in skus if r["snapshot_status"] == "Discontinued"), 36)

        with (MARTS_DIR / "foodyum_products.csv").open(encoding="utf-8-sig") as f:
            food = list(csv.DictReader(f))
        self.assertEqual(len(food), 1700)
        self.assertEqual(sum(1 for r in food if r["year_provenance"].startswith("Assumed")), 170)
        self.assertEqual(sum(int(r["brand_was_placeholder"]) for r in food), 25)

        with (MARTS_DIR / "coursera_level_audit.csv").open(encoding="utf-8-sig") as f:
            levels = list(csv.DictReader(f))
        self.assertEqual(sum(int(r["pooled_rows"]) for r in levels), 8370)
        self.assertEqual(sum(int(r["unique_courses"]) for r in levels), 6093)
        self.assertEqual(sum(int(r["zero_review_courses"]) for r in levels), 1068)

    def test_warehouse_build_and_all_metabase_sql_scripts_execute_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "warehouse.sqlite"
            counts = build_warehouse(MARTS_DIR, db_path)
            self.assertEqual(len(counts), 9)
            self.assertEqual(counts["foodyum_products"], 1700)
            self.assertEqual(counts["coursera_unique_courses"], 6093)

            conn = sqlite3.connect(db_path)
            try:
                for sql_file in sorted(SQL_DIR.glob("*.sql")):
                    raw_lines = [
                        line for line in sql_file.read_text(encoding="utf-8").splitlines()
                        if not line.lstrip().startswith("--")
                    ]
                    statements = [s.strip() for s in "\n".join(raw_lines).split(";") if s.strip()]
                    self.assertGreaterEqual(len(statements), 3, f"Too few SQL queries in {sql_file.name}")
                    for stmt in statements:
                        rows = conn.execute(stmt).fetchall()
                        self.assertGreater(len(rows), 0, f"Empty result in {sql_file.name}")
            finally:
                conn.close()

    def test_obesity_json_and_repository_have_no_local_paths_or_secrets(self):
        obesity = json.loads((DATA_DIR / "obesity_11b_summary.json").read_text(encoding="utf-8"))
        self.assertAlmostEqual(obesity["locked_test_evaluation"]["combined"]["macro_f1"], 0.9054, places=4)
        self.assertEqual(obesity["locked_test_evaluation"]["combined"]["n_samples"], 4574)
        self.assertEqual(obesity["provenance_summary"]["modeling_unique_feature_groups"], 22841)
        self.assertIn("competition_s4e2", obesity["locked_test_evaluation"]["by_source"])
        self.assertIn("original_uci", obesity["locked_test_evaluation"]["by_source"])

        for path in [
            DATA_DIR / "obesity_11b_summary.json",
            REPO_ROOT / "metabase" / "provision_metabase.py",
            REPO_ROOT / "metabase" / "build_warehouse.py",
            REPO_ROOT / "streamlit_app" / "app.py",
        ]:
            content = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(/Users/|C:\\Users\\)", content), f"Local path leaked in {path}")


if __name__ == "__main__":
    unittest.main()
