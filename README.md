# BI & Analytics Dashboard Suite (Metabase SQL + Streamlit / Plotly)

![Metabase](https://img.shields.io/badge/BI-Metabase_SQL-509EE3?logo=metabase&logoColor=white)
![Streamlit](https://img.shields.io/badge/Python_BI-Streamlit_%2B_Plotly-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/Warehouse-SQLite3_Marts-003B57?logo=sqlite&logoColor=white)
![Privacy](https://img.shields.io/badge/Data-Sanitized_Aggregates_Only-2E7D32)

Production-style Business Intelligence and ML evaluation dashboards built in **Metabase (native SQL)** and **Streamlit + Plotly (Python)** over **9 strictly sanitized aggregate CSV marts**. Every dashboard reconciles denominator drift, grain ambiguity, privacy suppression, or data-leakage caveats audited across six analytical projects.

---

## Dashboard Catalog

| # | Dashboard | BI Stack | Source Analysis | Reconciled Headline Metrics |
|---|---|---|---|---|
| **1** | **Employee Sentiment HR Companion** | Metabase SQL | [ABSA_glassdoor_tokopedia](https://github.com/yuslama/ABSA_glassdoor_tokopedia) | `1,711` unique reviews (`4.27★`) vs. `6,136` aspect tags (`4.14★`, `-0.12` tag bias); complementary `<10`-review pooling (`2016–17*` `n=28`; Small Families `n=29`) |
| **2** | **Union Square Business Directory** | Metabase SQL | [union-business-SQL](https://github.com/yuslama/union-business-SQL) | `880` nonspatial listings (`875` mapped `99.43%`, `5` unlocated retained); `Food & Drink` leads volume (`357`), `Retail` leads variety (`12` raw / `10` canonical types) |
| **3** | **PepsiCo Product Catalog** | Metabase SQL + Tableau Public | [Tableau Public View](https://public.tableau.com/app/profile/moh.yuslam.asyrofi/viz/PepsiCoProductPortfolio/Dashboard1) | `187` canonical SKUs (`151A/36D = 80.75%`) vs. `190` regional (`81.05%`) & `223` raw Tableau rows (`80.27%`); `1863–2021` launch cohorts (`0` end dates) |
| **4** | **FoodYum Grocery Inventory** | Metabase SQL | [grocery-sales-SQL](https://github.com/yuslama/grocery-sales-SQL) | `1,700` cleaned SKUs separating `170` assumed-`2022` fallback rows from observed years + `25` dash brands mapped to `Unknown` |
| **5** | **Obesity 7-Class ML Audit** | Streamlit + Plotly | [obesity-risk-prediction-PyCaret](https://github.com/yuslama/obesity-risk-prediction-PyCaret) | `0.9054` sealed locked-test macro-F1 (`4,574` rows, `91.36%` acc) vs. historical `91.36%` un-grouped PyCaret CV; `-0.1618` `Weight`/`Height` ablation; `84.05%` adjacent BMI errors |
| **6** | **Coursera Review Sensitivity** | Streamlit + Plotly | [coursera-analysis-EDA](https://github.com/yuslama/coursera-analysis-EDA) | `9,595` raw → `8,370` pooled → `6,093` unique courses; Beginner/Advanced ratio drops `5.07×` (pooled mean) → `3.68×` (unique mean) → `1.13×` (unique median); `1,068` zero-review sentinels |

---

## Visual Showcase

### Metabase SQL BI Dashboards

#### 1. Employee Sentiment HR Companion
![Employee Sentiment HR Companion Metabase Dashboard](screenshots/employee-sentiment-metabase.png)

#### 2. Union Square Business Directory
![Union Square Business Directory Metabase Dashboard](screenshots/union-square-metabase.png)

#### 3. PepsiCo Product Catalog
![PepsiCo Product Catalog Metabase Dashboard](screenshots/pepsico-metabase.png)

#### 4. FoodYum Grocery Inventory
![FoodYum Grocery Inventory Metabase Dashboard](screenshots/foodyum-metabase.png)

---

### Streamlit + Plotly Python Analytics Suite

#### 5. Obesity 7-Class ML Leakage & Biometric Ablation Audit
![Obesity 7-Class ML Audit Streamlit Dashboard](screenshots/obesity-streamlit-audit.png)

#### 6. Coursera Catalog Deduplication & Review Sensitivity
![Coursera Catalog Sensitivity Streamlit Dashboard](screenshots/coursera-streamlit-sensitivity.png)

---

## Architecture

```mermaid
flowchart LR
  MARTS["9 Sanitized CSV Marts<br/>(csv-marts/*.csv)"] --> WH["metabase/build_warehouse.py<br/>(SQLite3 Warehouse)"]
  WH --> ST["streamlit_app/app.py<br/>(All 6 Interactive Dashboards · ?view=...&embed=true)"]
  MARTS --> ST
  JSON["data/obesity_11b_summary.json<br/>(Aggregated ML Metrics)"] --> ST
  WH --> MB["Metabase Native SQL<br/>(metabase/sql/*.sql + provision_metabase.py)"]
  MARTS -.-> EXT["Plug-and-Play Import<br/>(Looker Studio / Power BI / Tableau)"]
```

---

## Repository Structure

```text
bi-analytics-dashboards/
├── csv-marts/                         # 9 strictly sanitized aggregate CSV marts (zero PII)
│   ├── coursera_level_audit.csv
│   ├── coursera_unique_courses.csv
│   ├── employee_annual_summary.csv
│   ├── employee_job_family_summary.csv
│   ├── foodyum_products.csv
│   ├── pepsico_canonical_skus.csv
│   ├── pepsico_grain_summary.csv
│   ├── union_square_categories.csv
│   └── union_square_zips.csv
├── data/
│   └── obesity_11b_summary.json       # Aggregated grouped-CV, ablation & locked-test JSON
├── metabase/
│   ├── build_warehouse.py             # Builds local SQLite warehouse from csv-marts/
│   ├── provision_metabase.py          # REST API provisioner for all 4 Metabase dashboards
│   └── sql/                           # Native SQL queries backing every Metabase card
│       ├── 01_employee_sentiment.sql
│       ├── 02_union_square_directory.sql
│       ├── 03_pepsico_catalog.sql
│       └── 04_foodyum_inventory.sql
├── streamlit_app/
│   ├── app.py                         # Interactive 6-dashboard Streamlit + Plotly suite (?view=<id>&embed=true)
│   └── requirements.txt
├── screenshots/                       # Rendered PNG captures of all 6 dashboards
├── tests/
│   └── test_bi_suite.py               # Mart reconciliation, <10 suppression & SQL tests
└── requirements.txt                   # Root requirements for Streamlit Community Cloud
```

---

## Quickstart & Reproducibility

### 1. Run Automated Verification Tests (Zero External Dependencies)
```bash
python3 -m unittest discover -s tests -v
```

### 2. Run the Interactive 6-Dashboard Streamlit + Plotly Suite Locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app/app.py
```
> **Deploy free on Streamlit Community Cloud:** Connect this repository in [share.streamlit.io](https://share.streamlit.io/) and set the main file path to `streamlit_app/app.py`. Deep-link any dashboard via `?view=obesity`, `?view=coursera`, `?view=employee-sentiment`, `?view=union-square`, `?view=pepsico`, or `?view=foodyum` (append `&embed=true` for clean modal embedding).

### 3. Build the Local SQLite Warehouse & Provision Metabase Dashboards
```bash
# Step 1: Build analytics_warehouse.sqlite from csv-marts/
python3 metabase/build_warehouse.py

# Step 2: Start Metabase locally (Docker or JAR on port 3000)
# e.g. java -jar metabase.jar

# Step 3: Provision all 4 SQL dashboards via the Metabase REST API
METABASE_URL=http://127.0.0.1:3000 \
  METABASE_ADMIN_EMAIL=analyst@local.test \
  METABASE_ADMIN_PASSWORD='<choose-local-password>' \
  python3 metabase/provision_metabase.py
```

---

## Privacy, Provenance & Scope Boundaries

- **Employee Sentiment (`employee_*.csv`):** Contains **aggregate counts and averages only**—raw Glassdoor review text, individual `(Date, Job Title)` rows, and original Excel `.xlsx` workbooks are permanently withheld. Complementary `<10`-review suppression pools `2016–17*` (`n=28`) and `Small Families (HR, CX, Finance)*` (`n=29`) so sub-threshold slices cannot be back-calculated from grand totals.
- **Union Square (`union_square_*.csv`):** Aggregated by category and ZIP code with zero business names, phone numbers, or street addresses. Snapshot counts and type variety do **not** measure per-area density, foot traffic, or profitability.
- **PepsiCo (`pepsico_*.csv`):** Snapshot status with **unknown snapshot date** and **`0` discontinuation end dates**; launch-decade charts do not measure SKU survival rates or management pruning intent.
- **Obesity ML (`obesity_11b_summary.json`):** Educational ML benchmark over synthetic Kaggle S4E2 + SMOTE-heavy UCI tables; **not** a clinical or diagnostic tool.
- **Coursera (`coursera_*.csv`):** Course URLs are anonymized to `COURSE-XXXX` hashes; review counts are an unnormalized engagement proxy, never learner enrollment or completion demand.
