-- Dashboard 2: Union Square Business Directory (Volume vs. Type Variety & Mapped Coverage)
-- Source tables: union_square_categories, union_square_zips

-- KPI 1: Nonspatial Total Establishments (expected: 880)
SELECT
    SUM(total_listings) AS "Total Listings",
    SUM(mapped_listings) AS "Mapped Listings",
    SUM(unlocated_listings) AS "Unlocated (Kept in Totals)"
FROM union_square_categories;

-- Chart 1: Establishment Volume vs. Canonical Type Variety by Category
SELECT
    category AS "Category",
    total_listings AS "Listings (Volume)",
    canonical_distinct_types AS "Canonical Types (Variety)"
FROM union_square_categories
ORDER BY total_listings DESC;

-- Table 2: Category Coverage & Type Normalization Summary (0 PII; Counts != Density)
SELECT
    category AS "Category",
    total_listings AS "Total",
    mapped_listings AS "Mapped",
    unlocated_listings AS "Unlocated",
    raw_distinct_types AS "Raw Types",
    trimmed_distinct_types AS "Trimmed Types",
    canonical_distinct_types AS "Canonical Types"
FROM union_square_categories
ORDER BY total_listings DESC;

-- Table 3: ZIP Code Coverage Breakdown (10003 + 10011 = 878; plus 10010 & 10013)
SELECT
    postcode AS "ZIP Code",
    total_listings AS "Total Listings",
    mapped_listings AS "Mapped",
    unlocated_listings AS "Unlocated"
FROM union_square_zips
ORDER BY total_listings DESC, postcode ASC;
