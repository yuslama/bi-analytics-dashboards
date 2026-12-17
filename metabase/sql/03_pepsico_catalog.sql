-- Dashboard 3: PepsiCo Product Catalog (Canonical 187 SKUs vs. Launch-Decade Cohorts)
-- Source tables: pepsico_canonical_skus, pepsico_grain_summary

-- Table 1: Grain Reconciliation (187 Canonical vs. 190 Regional vs. 223 Raw Tableau Rows)
SELECT
    grain_definition AS "Grain Definition",
    total_count AS "Total",
    active_count AS "Active",
    discontinued_count AS "Discontinued",
    active_share_pct AS "Active Share (%)"
FROM pepsico_grain_summary
ORDER BY total_count ASC;

-- Chart 1: Launch-Decade Cohorts by Snapshot Status (n = 187; 0 End Dates Recorded)
SELECT
    launch_cohort AS "Launch Cohort",
    SUM(CASE WHEN snapshot_status = 'Active' THEN 1 ELSE 0 END) AS "Currently Active",
    SUM(CASE WHEN snapshot_status = 'Discontinued' THEN 1 ELSE 0 END) AS "Currently Discontinued"
FROM pepsico_canonical_skus
GROUP BY launch_cohort
ORDER BY MIN(earliest_launch_year);

-- Chart 2: Top Categories by Canonical SKU Status (Linear Scale)
SELECT
    display_category AS "Category",
    SUM(CASE WHEN snapshot_status = 'Active' THEN 1 ELSE 0 END) AS "Active SKUs",
    SUM(CASE WHEN snapshot_status = 'Discontinued' THEN 1 ELSE 0 END) AS "Discontinued SKUs"
FROM pepsico_canonical_skus
GROUP BY display_category
HAVING COUNT(*) >= 6
ORDER BY COUNT(*) DESC, display_category ASC;
