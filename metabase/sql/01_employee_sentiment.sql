-- Dashboard 1: Employee Sentiment HR Companion (Complementary <10-Review Suppression)
-- Source tables: employee_annual_summary, employee_job_family_summary

-- KPI 1: Unique Source Reviews (expected: 1,711)
SELECT SUM(unique_source_reviews) AS "Unique Source Reviews"
FROM employee_annual_summary;

-- KPI 2: Repeated Aspect-Tag Rows (expected: 6,136)
SELECT SUM(aspect_tag_rows) AS "Repeated Aspect-Tag Rows"
FROM employee_annual_summary;

-- Chart 1: Annual Unique Source Reviews (2016-2025, Partial/Pooled Flagged*)
SELECT
    period_label AS "Year (*Partial / Pooled)",
    unique_source_reviews AS "Unique Reviews",
    aspect_tag_rows AS "Aspect-Tag Rows",
    unique_review_avg_rating AS "Unique-Review Avg Rating"
FROM employee_annual_summary
ORDER BY period_label;

-- Chart 2: Job-Family Aspect Polarity (All Groups n >= 14; Small Families Pooled = 29)
SELECT
    job_family AS "Job Family",
    unique_source_reviews AS "Unique Reviews",
    positive_tags AS "Positive",
    neutral_tags AS "Neutral",
    negative_tags AS "Negative",
    positive_share_pct AS "Positive Share (%)",
    negative_share_pct AS "Negative Share (%)"
FROM employee_job_family_summary
ORDER BY total_aspect_tags DESC;
