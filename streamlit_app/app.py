"""Interactive BI & ML Evaluation Suite (Streamlit + Plotly + SQLite Marts).

Serves all 6 portfolio dashboards interactively from strictly sanitized aggregate CSV marts
and JSON audit outputs bundled in this repository:
  1. ?view=obesity             — Obesity 7-Class ML Leakage & Biometric Ablation Audit
  2. ?view=coursera            — Coursera Catalog Deduplication & Review Sensitivity
  3. ?view=employee-sentiment  — Employee Sentiment HR Companion (Complementary <10 Suppression)
  4. ?view=union-square        — Union Square Business Directory (Volume vs. Type Variety)
  5. ?view=pepsico             — PepsiCo Product Catalog (Canonical 187 SKUs & Launch Cohorts)
  6. ?view=foodyum             — FoodYum Grocery Inventory (SQL Cleaning & Provenance Audit)

Supports `?embed=true` for clean iframe embedding inside portfolio modals.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from metabase.build_warehouse import build_warehouse  # noqa: E402

MARTS_DIR = REPO_ROOT / "csv-marts"
OBESITY_JSON = REPO_ROOT / "data" / "obesity_11b_summary.json"
WAREHOUSE_PATH = REPO_ROOT / ".streamlit_warehouse.sqlite"

VIEWS: dict[str, str] = {
    "obesity": "Obesity 7-Class ML Audit",
    "coursera": "Coursera Review Sensitivity",
    "employee-sentiment": "Employee Sentiment HR Companion (SQL)",
    "union-square": "Union Square Business Directory (SQL)",
    "pepsico": "PepsiCo Product Catalog (SQL)",
    "foodyum": "FoodYum Grocery Inventory (SQL)",
}

params = st.query_params
raw_view = str(params.get("view", "obesity")).strip().lower()
is_embed = str(params.get("embed", "")).strip().lower() in {"1", "true", "yes"}
default_key = raw_view if raw_view in VIEWS else "obesity"
view_keys = list(VIEWS.keys())
default_idx = view_keys.index(default_key)

st.set_page_config(
    page_title="BI & ML Evaluation Suite — Yuslam Asyrofi",
    page_icon=":material/bar_chart:",
    layout="wide",
    initial_sidebar_state="collapsed" if is_embed else "expanded",
)

if is_embed:
    st.markdown(
        """
        <style>
          #MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }
          .block-container { padding-top: 1.25rem; padding-bottom: 1.25rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource
def get_warehouse_path() -> str:
    """Build local SQLite warehouse from strictly sanitized CSV marts once per process."""
    build_warehouse(MARTS_DIR, WAREHOUSE_PATH)
    return str(WAREHOUSE_PATH)


def query_sql(sql: str) -> pd.DataFrame:
    conn = sqlite3.connect(get_warehouse_path())
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


MODEL_LABELS = {
    "tuned_xgboost": "Tuned XGBoost (Selected)",
    "multinomial_logistic_regression": "Multinomial Logistic Reg.",
}
FEATURE_SET_LABELS = {
    "full_raw": "Full 16 Raw Features",
    "full_plus_bmi": "Full 16 + Derived BMI",
    "measurements_only": "Weight + Height Only",
    "without_weight_height": "No Weight/Height (14 Lifestyle)",
}

with st.sidebar:
    st.markdown("### :material/analytics: BI & Analytics Suite")
    selected_label = st.selectbox("Dashboard", list(VIEWS.values()), index=default_idx)
    selected_key = view_keys[list(VIEWS.values()).index(selected_label)]
    if not is_embed and params.get("view") != selected_key:
        st.query_params["view"] = selected_key
    st.divider()
    if selected_key == "obesity":
        st.caption("**Dataset:** Kaggle S4E2 (`20,758`) + UCI (`2,111`)")
        st.caption("**Protocol:** Exact-feature grouped split (`570a800`)")
        st.caption("**Scope:** Educational ML benchmark only (non-clinical)")
    elif selected_key == "coursera":
        st.caption("**Dataset:** `CourseraDataset-Clean.csv` (`a3b9c18`)")
        st.caption("**Raw → Clean → Unique:** `9,595` → `8,370` → `6,093`")
        st.caption("**Metric Note:** Reviews are an engagement proxy, not enrollments")
    elif selected_key == "employee-sentiment":
        st.caption("**Grain:** `1,711` unique reviews vs. `6,136` aspect tags")
        st.caption("**Privacy:** Complementary `<10`-review suppression enforced")
        st.caption("**Source:** `metabase/sql/01_employee_sentiment.sql`")
    elif selected_key == "union-square":
        st.caption("**Coverage:** `880` listings (`875` mapped = `99.43%`, `5` unlocated)")
        st.caption("**Boundary:** Counts & type variety do not measure density")
        st.caption("**Source:** `metabase/sql/02_union_square_directory.sql`")
    elif selected_key == "pepsico":
        st.caption("**Grain:** `187` canonical SKUs vs. `190` regional vs. `223` raw rows")
        st.caption("**Boundary:** `0` discontinuation dates recorded; no survival claims")
        st.caption("**Source:** `metabase/sql/03_pepsico_catalog.sql`")
    elif selected_key == "foodyum":
        st.caption("**Scope:** `1,700` cleaned SKUs; `170` assumed-`2022` missing years")
        st.caption("**Cleaning:** `25` dash brands → `Unknown`; weight suffixes parsed")
        st.caption("**Source:** `metabase/sql/04_foodyum_inventory.sql`")


# ---------------------------------------------------------------------------
# 1. OBESITY 7-CLASS ML AUDIT
# ---------------------------------------------------------------------------
if selected_key == "obesity":
    data = json.loads(OBESITY_JSON.read_text(encoding="utf-8"))
    locked = data["locked_test_evaluation"]

    st.title("Obesity 7-Class Classification — Leakage & Biometric Ablation Audit")
    st.caption(
        "Reconciling historical un-grouped PyCaret 10-fold CV (91.36% accuracy on 22,869 pooled rows) "
        "against a sealed exact-feature-grouped holdout (4,574 rows / 4,570 groups) · Educational benchmark only."
    )

    source_slice = st.selectbox(
        "Locked-Test Holdout Slice",
        ["Combined Holdout (n = 4,574)", "Kaggle S4E2 Only (n = 4,157)", "Original UCI Only (n = 417)"],
    )
    if source_slice.startswith("Kaggle"):
        active_eval = locked["by_source"]["competition_s4e2"]
        slice_caption = "Kaggle S4E2 Holdout Slice (n = 4,157)"
    elif source_slice.startswith("Original"):
        active_eval = locked["by_source"]["original_uci"]
        slice_caption = "Original UCI Holdout Slice (n = 417)"
    else:
        active_eval = locked["combined"]
        slice_caption = "Combined Locked Holdout (n = 4,574)"

    ab_lookup = {
        (a["model_name"], a["feature_set"]): a["oof_combined"]["macro_f1"]
        for a in data["feature_ablations"]
        if "oof_combined" in a
    }
    xgb_full = ab_lookup[("tuned_xgboost", "full_raw")]
    xgb_no_wh = ab_lookup[("tuned_xgboost", "without_weight_height")]
    xgb_drop = xgb_no_wh - xgb_full
    adj = locked["adjacent_errors"]
    prov = data["provenance_summary"]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Locked-Test Macro-F1", f"{active_eval['macro_f1']:.4f}", f"{active_eval['accuracy'] * 100:.2f}% acc", delta_color="off")
    k2.metric("No Weight/Height Ablation", f"{xgb_no_wh:.4f}", f"{xgb_drop:+.4f} macro-F1 drop on Dev CV", delta_color="inverse")
    k3.metric("Adjacent BMI Cutoff Errors", f"{adj['adjacent_share_of_errors_pct']:.2f}%", f"{adj['adjacent_errors']} / {adj['total_errors']} neighboring bands", delta_color="off")
    k4.metric("Atomic Feature Groups", f"{prov['modeling_unique_feature_groups']:,}", f"-{prov['quarantined_conflicting_label_rows']} conflicting rows quarantined", delta_color="off")

    col_left, col_right = st.columns([1.05, 1.05], gap="large")
    with col_left:
        st.subheader("1. 10-Fold Grouped Dev CV — Baselines & Biometric Ablation")
        ab_rows = [
            {
                "Model": MODEL_LABELS[a["model_name"]],
                "Feature Set": FEATURE_SET_LABELS[a["feature_set"]],
                "Macro-F1": round(a["oof_combined"]["macro_f1"], 4),
            }
            for a in data["feature_ablations"]
            if a["model_name"] in MODEL_LABELS and a["feature_set"] in FEATURE_SET_LABELS
        ]
        ab_rows.append(
            {
                "Model": "Majority Baseline",
                "Feature Set": "Prior Only",
                "Macro-F1": round(data["dev_cv_majority"]["oof_combined"]["macro_f1"], 4),
            }
        )
        fig_ab = px.bar(
            pd.DataFrame(ab_rows),
            x="Macro-F1",
            y="Model",
            color="Feature Set",
            barmode="group",
            orientation="h",
            text="Macro-F1",
            category_orders={
                "Model": ["Tuned XGBoost (Selected)", "Multinomial Logistic Reg.", "Majority Baseline"],
                "Feature Set": [
                    "Full 16 Raw Features",
                    "Full 16 + Derived BMI",
                    "Weight + Height Only",
                    "No Weight/Height (14 Lifestyle)",
                    "Prior Only",
                ],
            },
            color_discrete_map={
                "Full 16 Raw Features": "#2563EB",
                "Full 16 + Derived BMI": "#1D4ED8",
                "Weight + Height Only": "#0EA5E9",
                "No Weight/Height (14 Lifestyle)": "#F97316",
                "Prior Only": "#94A3B8",
            },
            range_x=[0, 1.12],
        )
        fig_ab.update_traces(texttemplate="%{text:.4f}", textposition="outside")
        fig_ab.update_layout(
            height=400,
            margin=dict(l=10, r=32, t=24, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            xaxis_title="10-Fold StratifiedGroupKFold Macro-F1 (18,291 Dev Rows)",
            yaxis_title="",
        )
        st.plotly_chart(fig_ab, use_container_width=True)

    with col_right:
        st.subheader(f"2. Sealed Locked-Test Ordinal Confusion Matrix ({slice_caption})")
        cm = active_eval["confusion_matrix"]
        short_labels = ["Insuff. Wt", "Normal Wt", "Overwt I", "Overwt II", "Obesity I", "Obesity II", "Obesity III"]
        fig_cm = go.Figure(
            data=go.Heatmap(
                z=cm["matrix"],
                x=short_labels,
                y=short_labels,
                colorscale="Blues",
                text=cm["matrix"],
                texttemplate="%{text}",
                textfont={"size": 12},
                hoverongaps=False,
                showscale=True,
            )
        )
        fig_cm.update_layout(
            height=400,
            margin=dict(l=10, r=10, t=12, b=10),
            xaxis_title="Predicted Ordinal BMI Category",
            yaxis=dict(title="Actual Ordinal BMI Category", autorange="reversed"),
        )
        st.plotly_chart(fig_cm, use_container_width=True)


# ---------------------------------------------------------------------------
# 2. COURSERA CATALOG REVIEW SENSITIVITY
# ---------------------------------------------------------------------------
elif selected_key == "coursera":
    df_lvl = pd.read_csv(MARTS_DIR / "coursera_level_audit.csv")
    df_courses = pd.read_csv(MARTS_DIR / "coursera_unique_courses.csv")

    st.title("Coursera Catalog Sensitivity — Pooled Keyword Rows vs. Unique Courses")
    st.caption(
        "Re-auditing CourseraDataset-Clean.csv (a3b9c18): 1,608 multi-keyword courses (+2,277 duplicate rows) and "
        "1,068 zero-review courses make the headline 5.07× Beginner/Advanced mean ratio collapse under deduplication and medians."
    )

    exclude_zeros = st.checkbox("Filter out 1,068 zero-review unique courses", value=False)
    if exclude_zeros:
        df_courses = df_courses[df_courses["review_count"] > 0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pooled Mean Ratio (n = 8,370)", "5.07×", "2,539.6 Beg. vs 500.5 Adv.", delta_color="off")
    c2.metric("Unique-Course Mean Ratio (n = 6,093)", "3.68×", "-27.4% after URL dedup", delta_color="inverse")
    c3.metric("Unique-Course Median Ratio", "1.13×", "127.0 Beg. vs 112.0 Adv.", delta_color="off")
    c4.metric("Zero-Review Unique Courses", "1,068", "17.5% unrated placeholders", delta_color="off")

    left, right = st.columns([1.08, 1.0], gap="large")
    with left:
        st.subheader("1. Mean vs. Median Review Volume Across Difficulty Levels")
        melted = df_lvl.melt(
            id_vars=["difficulty_level", "unique_courses", "pooled_rows"],
            value_vars=["pooled_mean_reviews", "unique_mean_reviews", "unique_median_reviews"],
            var_name="Estimator",
            value_name="Reviews per Course",
        )
        melted["Estimator"] = melted["Estimator"].map(
            {
                "pooled_mean_reviews": "Historical Pooled Mean (n = 8,370)",
                "unique_mean_reviews": "Deduplicated Unique Mean (n = 6,093)",
                "unique_median_reviews": "Deduplicated Unique Median (n = 6,093)",
            }
        )
        fig_bar = px.bar(
            melted,
            x="Reviews per Course",
            y="difficulty_level",
            color="Estimator",
            barmode="group",
            orientation="h",
            text="Reviews per Course",
            color_discrete_map={
                "Historical Pooled Mean (n = 8,370)": "#94A3B8",
                "Deduplicated Unique Mean (n = 6,093)": "#2563EB",
                "Deduplicated Unique Median (n = 6,093)": "#0D9488",
            },
            range_x=[0, 2900],
        )
        fig_bar.update_traces(texttemplate="%{text:,.1f}", textposition="outside")
        fig_bar.update_layout(
            height=390,
            margin=dict(l=10, r=24, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            yaxis=dict(
                categoryorder="array",
                categoryarray=["Advanced level", "Not specified", "Intermediate level", "Beginner level"],
                title="",
            ),
            xaxis_title="Reviews per Course (Engagement Proxy — Not Enrollments)",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with right:
        st.subheader("2. Unique-Course Review Distribution (Log10 Scale + IQR)")
        df_plot = df_courses.copy()
        df_plot["reviews_plus_one"] = df_plot["review_count"] + 1.0
        fig_box = px.box(
            df_plot,
            x="difficulty_level",
            y="reviews_plus_one",
            color="difficulty_level",
            log_y=True,
            category_orders={"difficulty_level": ["Beginner level", "Intermediate level", "Not specified", "Advanced level"]},
            color_discrete_sequence=["#2563EB", "#3B82F6", "#0D9488", "#6366F1"],
            points="outliers",
        )
        fig_box.update_layout(
            height=390,
            showlegend=False,
            margin=dict(l=10, r=10, t=12, b=10),
            xaxis_title="",
            yaxis_title="Review Count + 1 (Log Scale)",
        )
        st.plotly_chart(fig_box, use_container_width=True)


# ---------------------------------------------------------------------------
# 3. EMPLOYEE SENTIMENT HR COMPANION (SQL WAREHOUSE)
# ---------------------------------------------------------------------------
elif selected_key == "employee-sentiment":
    df_annual = query_sql(
        """
        SELECT period_label, unique_source_reviews, aspect_tag_rows, unique_review_avg_rating
        FROM employee_annual_summary
        ORDER BY period_label
        """
    )
    df_fam = query_sql(
        """
        SELECT job_family, unique_source_reviews, total_aspect_tags,
               positive_tags, neutral_tags, negative_tags,
               positive_share_pct, negative_share_pct, unique_review_avg_rating
        FROM employee_job_family_summary
        ORDER BY total_aspect_tags DESC
        """
    )

    st.title("Employee Sentiment HR Companion — Reconciled Grain & Suppressed Slices")
    st.caption(
        "SQLite mart companion to ABSA_glassdoor_tokopedia: separates 1,711 unique source reviews (4.27★) from "
        "6,136 repeated aspect-tag rows (4.14★) with complementary <10-review pooling enforced (zero raw reviews or PII)."
    )

    metric_mode = st.radio(
        "Annual Volume Metric",
        ["Unique Source Reviews (1,711)", "Repeated Aspect-Tag Rows (6,136)"],
        horizontal=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Source Reviews", f"{int(df_annual['unique_source_reviews'].sum()):,}", "Distinct dated records", delta_color="off")
    k2.metric("Repeated Aspect Tags", f"{int(df_annual['aspect_tag_rows'].sum()):,}", "Multi-aspect tag grain", delta_color="off")
    k3.metric("Unique-Review Mean", "4.27 ★", "+0.13 vs tag-weighted", delta_color="off")
    k4.metric("Tag-Weighted Mean", "4.14 ★", "Historical Excel headline", delta_color="off")

    left, right = st.columns([1.0, 1.05], gap="large")
    with left:
        st.subheader("1. Annual Volume (2016–2025, Partial/Pooled Flagged*)")
        y_col = "unique_source_reviews" if metric_mode.startswith("Unique") else "aspect_tag_rows"
        fig_ann = px.bar(
            df_annual,
            x="period_label",
            y=y_col,
            text=y_col,
            color_discrete_sequence=["#0D9488"],
            hover_data=["unique_review_avg_rating", "unique_source_reviews", "aspect_tag_rows"],
        )
        fig_ann.update_traces(texttemplate="%{text:,}", textposition="outside")
        fig_ann.update_layout(
            height=380,
            margin=dict(l=10, r=10, t=12, b=10),
            xaxis_title="Period (*2016–17 pooled n=28; 2018 & 2025 partial)",
            yaxis_title=metric_mode,
        )
        st.plotly_chart(fig_ann, use_container_width=True)

    with right:
        st.subheader("2. Job-Family Aspect Polarity (All Groups n ≥ 14)")
        fam_melt = df_fam.melt(
            id_vars=["job_family", "unique_source_reviews"],
            value_vars=["positive_tags", "neutral_tags", "negative_tags"],
            var_name="Polarity",
            value_name="Aspect Tags",
        )
        fam_melt["Polarity"] = fam_melt["Polarity"].map(
            {"positive_tags": "Positive", "neutral_tags": "Neutral", "negative_tags": "Negative"}
        )
        fig_fam = px.bar(
            fam_melt,
            x="Aspect Tags",
            y="job_family",
            color="Polarity",
            orientation="h",
            barmode="stack",
            color_discrete_map={"Positive": "#10B981", "Neutral": "#94A3B8", "Negative": "#EF4444"},
            category_orders={"job_family": list(df_fam["job_family"])},
        )
        fig_fam.update_layout(
            height=380,
            margin=dict(l=10, r=10, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            xaxis_title="Aspect-Tag Count (HR + CX + Finance pooled = 29 reviews)",
            yaxis_title="",
        )
        st.plotly_chart(fig_fam, use_container_width=True)


# ---------------------------------------------------------------------------
# 4. UNION SQUARE BUSINESS DIRECTORY (SQL WAREHOUSE)
# ---------------------------------------------------------------------------
elif selected_key == "union-square":
    df_cats = query_sql(
        """
        SELECT category, total_listings, listing_share_pct, mapped_listings, unlocated_listings,
               raw_distinct_types, trimmed_distinct_types, canonical_distinct_types
        FROM union_square_categories
        ORDER BY total_listings DESC
        """
    )
    df_zips = query_sql(
        """
        SELECT postcode, total_listings, mapped_listings, unlocated_listings
        FROM union_square_zips
        ORDER BY total_listings DESC, postcode ASC
        """
    )

    st.title("Union Square Business Directory — Volume vs. Type Variety & Coverage")
    st.caption(
        "Reconciling 880 nonspatial directory listings (875 mapped = 99.43%; 5 unlocated retained in totals). "
        "Zero business PII; snapshot counts and type variety do not measure per-area density or profitability."
    )

    selected_cats = st.multiselect(
        "Filter Categories",
        options=list(df_cats["category"]),
        default=list(df_cats["category"]),
    )
    df_view = df_cats[df_cats["category"].isin(selected_cats)] if selected_cats else df_cats

    k1, k2, k3, k4 = st.columns(4)
    tot = int(df_view["total_listings"].sum())
    mapped = int(df_view["mapped_listings"].sum())
    unloc = int(df_view["unlocated_listings"].sum())
    k1.metric("Nonspatial Listings", f"{tot:,}", "Selected categories", delta_color="off")
    k2.metric("Valid Mapped Coordinates", f"{mapped:,}", f"{(mapped / tot * 100):.2f}% mapped" if tot else "0%", delta_color="off")
    k3.metric("Unlocated Retained", f"{unloc:,}", "Kept in totals", delta_color="off")
    k4.metric("Type Normalization", f"{int(df_view['raw_distinct_types'].sum())} → {int(df_view['canonical_distinct_types'].sum())}", "Raw → Canonical types", delta_color="off")

    left, right = st.columns([1.1, 0.95], gap="large")
    with left:
        st.subheader("1. Establishment Volume vs. Canonical Type Variety")
        fig_us = go.Figure()
        fig_us.add_trace(
            go.Bar(
                name="Listings (Volume)",
                x=df_view["category"],
                y=df_view["total_listings"],
                marker_color="#3B82F6",
                text=df_view["total_listings"],
                textposition="outside",
                yaxis="y1",
                offsetgroup=1,
            )
        )
        fig_us.add_trace(
            go.Bar(
                name="Canonical Types (Variety)",
                x=df_view["category"],
                y=df_view["canonical_distinct_types"],
                marker_color="#8B5CF6",
                text=df_view["canonical_distinct_types"],
                textposition="outside",
                yaxis="y2",
                offsetgroup=2,
            )
        )
        fig_us.update_layout(
            barmode="group",
            height=380,
            margin=dict(l=10, r=20, t=20, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            yaxis=dict(title="Listings (Volume)", range=[0, max(420, int(df_view["total_listings"].max() * 1.18))]),
            yaxis2=dict(title="Canonical Types (Variety)", overlaying="y", side="right", range=[0, 12]),
        )
        st.plotly_chart(fig_us, use_container_width=True)

    with right:
        st.subheader("2. Category Normalization & ZIP Coverage")
        st.dataframe(
            df_view.rename(
                columns={
                    "category": "Category",
                    "total_listings": "Total",
                    "mapped_listings": "Mapped",
                    "unlocated_listings": "Unlocated",
                    "raw_distinct_types": "Raw",
                    "canonical_distinct_types": "Canonical",
                }
            )[["Category", "Total", "Mapped", "Unlocated", "Raw", "Canonical"]],
            use_container_width=True,
            hide_index=True,
        )
        st.caption("ZIP Breakdown (10003 + 10011 = 878 / 880 listings)")
        st.dataframe(
            df_zips.rename(
                columns={"postcode": "ZIP", "total_listings": "Total", "mapped_listings": "Mapped", "unlocated_listings": "Unlocated"}
            ),
            use_container_width=True,
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# 5. PEPSICO PRODUCT CATALOG (SQL WAREHOUSE)
# ---------------------------------------------------------------------------
elif selected_key == "pepsico":
    df_skus = query_sql(
        """
        SELECT canonical_key, display_category, ownership, earliest_launch_year, launch_cohort, snapshot_status
        FROM pepsico_canonical_skus
        """
    )
    df_grain = query_sql(
        """
        SELECT grain_definition, total_count, active_count, discontinued_count, active_share_pct
        FROM pepsico_grain_summary
        ORDER BY total_count ASC
        """
    )

    st.title("PepsiCo Product Catalog — Canonical 187 SKUs vs. Launch Cohorts")
    st.caption(
        "Auditing 223 historical Tableau rows into 187 canonical products (80.75% active) vs. 190 regional variants. "
        "Zero discontinuation end dates exist in the catalog, so launch cohorts cannot establish SKU survival or pruning."
    )

    owners = ["All Ownership Groups"] + sorted(df_skus["ownership"].dropna().unique().tolist())
    chosen_owner = st.selectbox("Filter by Ownership Group", owners)
    df_filt = df_skus if chosen_owner == "All Ownership Groups" else df_skus[df_skus["ownership"] == chosen_owner]

    total_skus = len(df_filt)
    active_skus = int((df_filt["snapshot_status"] == "Active").sum())
    disc_skus = int((df_filt["snapshot_status"] == "Discontinued").sum())
    active_pct = (active_skus / total_skus * 100.0) if total_skus else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Canonical SKUs", f"{total_skus:,}", f"{active_skus}A / {disc_skus}D", delta_color="off")
    k2.metric("Snapshot Active Share", f"{active_pct:.2f}%", "vs 80.27% raw Tableau rows", delta_color="off")
    k3.metric("Launch Span", "1863–2021", "Earliest year per SKU", delta_color="off")
    k4.metric("Recorded End Dates", "0", "No survival/pruning claims", delta_color="off")

    left, right = st.columns([1.05, 1.0], gap="large")
    with left:
        st.subheader("1. Launch-Decade Cohorts by Snapshot Status")
        cohort_order = (
            df_filt.groupby("launch_cohort")["earliest_launch_year"]
            .min()
            .sort_values()
            .index.tolist()
        )
        cohort_df = df_filt.groupby(["launch_cohort", "snapshot_status"]).size().reset_index(name="SKUs")
        fig_coh = px.bar(
            cohort_df,
            x="launch_cohort",
            y="SKUs",
            color="snapshot_status",
            barmode="stack",
            category_orders={"launch_cohort": cohort_order, "snapshot_status": ["Active", "Discontinued"]},
            color_discrete_map={"Active": "#3B82F6", "Discontinued": "#84CC16"},
        )
        fig_coh.update_layout(
            height=370,
            margin=dict(l=10, r=10, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=""),
            xaxis_title="Launch Cohort",
            yaxis_title="Canonical SKUs",
        )
        st.plotly_chart(fig_coh, use_container_width=True)

    with right:
        st.subheader("2. Top Categories by Snapshot Status (Linear Scale)")
        top_cats = df_filt["display_category"].value_counts().head(8).index.tolist()
        cat_df = (
            df_filt[df_filt["display_category"].isin(top_cats)]
            .groupby(["display_category", "snapshot_status"])
            .size()
            .reset_index(name="SKUs")
        )
        fig_cat = px.bar(
            cat_df,
            x="SKUs",
            y="display_category",
            color="snapshot_status",
            orientation="h",
            barmode="stack",
            category_orders={"display_category": top_cats, "snapshot_status": ["Active", "Discontinued"]},
            color_discrete_map={"Active": "#3B82F6", "Discontinued": "#84CC16"},
        )
        fig_cat.update_layout(
            height=370,
            margin=dict(l=10, r=10, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=""),
            xaxis_title="Canonical SKUs (Linear Scale)",
            yaxis_title="",
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with st.expander("Grain Reconciliation Table (187 Canonical vs. 190 Regional vs. 223 Raw)"):
        st.dataframe(df_grain, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# 6. FOODYUM GROCERY INVENTORY (SQL WAREHOUSE)
# ---------------------------------------------------------------------------
else:
    df_food = query_sql(
        """
        SELECT product_id, product_type, brand_clean, brand_was_placeholder,
               weight_grams, weight_had_suffix, price_usd, avg_units_sold,
               year_clean, year_provenance, stock_location
        FROM foodyum_products
        """
    )

    st.title("FoodYum Grocery Inventory — SQL Cleaning & Missing-Year Provenance Audit")
    st.caption(
        "PostgreSQL staged cleaning across 1,700 product SKUs: separates 170 assumed-2022 fallback rows from "
        "verified observed years, normalizes 25 placeholder dash brands to Unknown, and parses gram-suffix weights."
    )

    prov_filter = st.radio(
        "Year Provenance Slice",
        ["All 1,700 SKUs", "Observed Years Only (1,530)", "Assumed 2022 Fallback Only (170)"],
        horizontal=True,
    )
    if prov_filter.startswith("Observed"):
        df_sub = df_food[df_food["year_provenance"].str.startswith("Observed")]
    elif prov_filter.startswith("Assumed"):
        df_sub = df_food[df_food["year_provenance"].str.startswith("Assumed")]
    else:
        df_sub = df_food

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Cleaned Product Rows", f"{len(df_sub):,}", "Retained SKUs", delta_color="off")
    k2.metric("Assumed 2022 Fallback", f"{int(df_sub['year_provenance'].str.startswith('Assumed').sum()):,}", "10.0% unverified years", delta_color="off")
    k3.metric("Dash Brands → Unknown", f"{int(df_sub['brand_was_placeholder'].sum()):,}", "Placeholder cleanup", delta_color="off")
    k4.metric("Gram-Suffix Weights", f"{int(df_sub['weight_had_suffix'].sum()):,}", "Parsed to numeric grams", delta_color="off")

    left, right = st.columns([1.05, 1.0], gap="large")
    with left:
        st.subheader("1. SKUs by Category & Year Provenance")
        cat_order = df_sub["product_type"].value_counts().index.tolist()
        grp = df_sub.groupby(["product_type", "year_provenance"]).size().reset_index(name="SKUs")
        fig_fy = px.bar(
            grp,
            x="product_type",
            y="SKUs",
            color="year_provenance",
            barmode="stack",
            category_orders={"product_type": cat_order},
            color_discrete_sequence=["#EA9A5A", "#FACC15"],
        )
        fig_fy.update_layout(
            height=370,
            margin=dict(l=10, r=10, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=""),
            xaxis_title="Product Category",
            yaxis_title="Cleaned SKUs",
        )
        st.plotly_chart(fig_fy, use_container_width=True)

    with right:
        st.subheader("2. Category Pricing, Weight & Units Summary")
        summary = (
            df_sub.groupby("product_type", as_index=False)
            .agg(
                SKUs=("product_id", "count"),
                **{
                    "Avg Price ($)": ("price_usd", lambda s: round(s.mean(), 2)),
                    "Avg Wt (g)": ("weight_grams", lambda s: round(s.mean(), 1)),
                    "Avg Units": ("avg_units_sold", lambda s: round(s.mean(), 1)),
                },
            )
            .sort_values("SKUs", ascending=False)
            .rename(columns={"product_type": "Category"})
        )
        st.dataframe(summary, use_container_width=True, hide_index=True)
