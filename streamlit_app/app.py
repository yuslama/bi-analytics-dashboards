"""Interactive Python Analytics & ML Evaluation Suite (Streamlit + Plotly).

Reads strictly sanitized aggregate CSV marts and JSON audit outputs bundled in this repository.
Ready for local execution (`streamlit run streamlit_app/app.py`) or Streamlit Community Cloud.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="BI & ML Evaluation Suite — Yuslam Asyrofi",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MARTS_DIR = REPO_ROOT / "csv-marts"
OBESITY_JSON = REPO_ROOT / "data" / "obesity_11b_summary.json"

params = st.query_params
default_view = params.get("view", "obesity")
VIEWS = {
    "obesity": "Obesity ML Audit (Grouped CV & Ablation)",
    "coursera": "Coursera Review Sensitivity & Deduplication",
}
default_idx = 1 if default_view == "coursera" else 0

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
    st.markdown("### 📊 Python Analytics Suite")
    selected_label = st.radio("Select Workbook", list(VIEWS.values()), index=default_idx)
    st.divider()
    if selected_label == VIEWS["obesity"]:
        st.caption("**Dataset:** Kaggle S4E2 (`20,758`) + UCI (`2,111`)")
        st.caption("**Protocol:** Exact-feature grouped split (`570a800`)")
        st.caption("**Scope:** Educational ML benchmark only (non-clinical)")
        source_slice = st.selectbox(
            "Locked-Test Slice",
            ["Combined Holdout (n = 4,574)", "Kaggle S4E2 Only (n = 4,157)", "Original UCI Only (n = 417)"],
        )
    else:
        st.caption("**Dataset:** `CourseraDataset-Clean.csv` (`a3b9c18`)")
        st.caption("**Raw → Clean → Unique:** `9,595` → `8,370` → `6,093`")
        st.caption("**Metric Note:** Reviews are an engagement proxy, not enrollments")
        exclude_zeros = st.checkbox("Filter out 1,068 zero-review courses", value=False)

if selected_label == VIEWS["obesity"]:
    data = json.loads(OBESITY_JSON.read_text(encoding="utf-8"))
    locked = data["locked_test_evaluation"]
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

    st.title("Obesity 7-Class Classification — Leakage & Biometric Ablation Audit")
    st.caption(
        "Reconciling historical un-grouped PyCaret 10-fold CV (91.36% accuracy on 22,869 pooled rows) "
        "against a sealed exact-feature-grouped holdout (4,574 rows / 4,570 groups) · Educational benchmark only."
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "Locked-Test Macro-F1",
        f"{active_eval['macro_f1']:.4f}",
        f"{active_eval['accuracy'] * 100:.2f}% acc ({slice_caption})",
        delta_color="off",
    )
    k2.metric(
        "No Weight/Height Ablation",
        f"{xgb_no_wh:.4f}",
        f"{xgb_drop:+.4f} macro-F1 drop on Dev CV",
        delta_color="inverse",
    )
    k3.metric(
        "Adjacent BMI Cutoff Errors",
        f"{adj['adjacent_share_of_errors_pct']:.2f}%",
        f"{adj['adjacent_errors']} / {adj['total_errors']} neighboring bands",
        delta_color="off",
    )
    k4.metric(
        "Atomic Feature Groups",
        f"{prov['modeling_unique_feature_groups']:,}",
        f"-{prov['quarantined_conflicting_label_rows']} conflicting rows quarantined",
        delta_color="off",
    )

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
        df_ab = pd.DataFrame(ab_rows)
        fig_ab = px.bar(
            df_ab,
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
            range_x=[0, 1.04],
        )
        fig_ab.update_traces(texttemplate="%{text:.4f}", textposition="outside")
        fig_ab.update_layout(
            height=400,
            margin=dict(l=10, r=24, t=12, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            xaxis_title="10-Fold StratifiedGroupKFold Macro-F1 (18,291 Dev Rows)",
            yaxis_title="",
        )
        st.plotly_chart(fig_ab, use_container_width=True)

    with col_right:
        st.subheader(f"2. Sealed Locked-Test Ordinal Confusion Matrix ({slice_caption})")
        cm = active_eval["confusion_matrix"]
        short_labels = [
            "Insuff. Wt",
            "Normal Wt",
            "Overwt I",
            "Overwt II",
            "Obesity I",
            "Obesity II",
            "Obesity III",
        ]
        z = cm["matrix"]
        fig_cm = go.Figure(
            data=go.Heatmap(
                z=z,
                x=short_labels,
                y=short_labels,
                colorscale="Blues",
                text=z,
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

else:
    df_lvl = pd.read_csv(MARTS_DIR / "coursera_level_audit.csv")
    df_courses = pd.read_csv(MARTS_DIR / "coursera_unique_courses.csv")

    if exclude_zeros:
        df_courses = df_courses[df_courses["review_count"] > 0]

    st.title("Coursera Catalog Sensitivity — Pooled Keyword Rows vs. Unique Courses")
    st.caption(
        "Re-auditing CourseraDataset-Clean.csv (a3b9c18): 1,608 multi-keyword courses (+2,277 duplicate rows) and "
        "1,068 zero-review courses make the headline 5.07× Beginner/Advanced mean ratio collapse under deduplication and medians."
    )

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
        label_map = {
            "pooled_mean_reviews": "Historical Pooled Mean (n = 8,370)",
            "unique_mean_reviews": "Deduplicated Unique Mean (n = 6,093)",
            "unique_median_reviews": "Deduplicated Unique Median (n = 6,093)",
        }
        melted["Estimator"] = melted["Estimator"].map(label_map)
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
            category_orders={
                "difficulty_level": ["Beginner level", "Intermediate level", "Not specified", "Advanced level"]
            },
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
