import io
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# =========================================================
# PAGE CONFIG & CUSTOM CSS STYLING
# =========================================================
st.set_page_config(
    page_title="Lab Data Analyzer",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    /* Clean background & typography */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    /* Styled KPI Metric Cards */
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #0ea5e9;
        padding: 14px 18px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="metric-container"] label {
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        color: #475569 !important;
    }
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 18px;
        border-radius: 8px 8px 0 0;
        font-weight: 600;
    }
    </style>
""",
    unsafe_allow_html=True,
)


# =========================================================
# AUTHENTICATION
# =========================================================
def check_password():
    if st.session_state.get("authenticated"):
        return True

    col_left, col_center, col_right = st.columns([1, 1.2, 1])
    with col_center:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("## 🔬 Laboratory Data Analyzer")
        st.caption(
            "Please enter your authorized dashboard password to continue."
        )
        with st.form("login_form"):
            pwd = st.text_input("Dashboard Password", type="password")
            submitted = st.form_submit_button(
                "Unlock Dashboard", use_container_width=True, type="primary"
            )
            if submitted:
                if pwd == st.secrets["APP_PASSWORD"]:
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Incorrect password. Please try again.")
    return False


if not check_password():
    st.stop()

# =========================================================
# CONFIGURATION & DATA LOADING
# =========================================================
COL_SAMPLE_ID = "SampleID"
COL_TEST_NAME = "TestName"
COL_MATERIAL = "Material"
COL_ACN = "ACN"
COL_INSTRUMENT = "InstrumentName"
COL_RESULT_NUM = "ResultNumber"

COL_REG_DATE = "TestRegistrationDate"
COL_REG_TIME = "TestRegistrationTime"
COL_FIRST_SCAN_DATE = "FirstScanDate"
COL_FIRST_SCAN_TIME = "FirstScanTime"
COL_RESULT_DATE = "ResultDate"
COL_RESULT_TIME = "ResultTime"
COL_VAL_DATE = "ValidationDate"
COL_VAL_TIME = "ValidationTime"


def combine_date_time(date_series, time_series):
    """Safely combine Excel/CSV date and time columns into pandas datetime."""
    d_str = pd.to_datetime(date_series, errors="coerce").dt.strftime("%Y-%m-%d")
    t_str = time_series.astype(str).str.strip()
    combined = d_str + " " + t_str
    return pd.to_datetime(combined, errors="coerce")


@st.cache_data(show_spinner=False)
def load_and_parse_data(file_bytes, file_name):
    if file_name.endswith(".csv") or file_name.endswith(".txt"):
        df_raw = pd.read_csv(io.BytesIO(file_bytes), low_memory=False)
    else:
        df_raw = pd.read_excel(io.BytesIO(file_bytes))

    df_raw["RegistrationDateTime"] = combine_date_time(
        df_raw[COL_REG_DATE], df_raw[COL_REG_TIME]
    )
    df_raw["FirstScanDateTime"] = combine_date_time(
        df_raw[COL_FIRST_SCAN_DATE], df_raw[COL_FIRST_SCAN_TIME]
    )
    df_raw["ResultDateTime"] = combine_date_time(
        df_raw[COL_RESULT_DATE], df_raw[COL_RESULT_TIME]
    )
    df_raw["ValidationDateTime"] = combine_date_time(
        df_raw[COL_VAL_DATE], df_raw[COL_VAL_TIME]
    )

    df_raw["Arrival_Date"] = df_raw["FirstScanDateTime"].dt.date
    df_raw["Unique_Tube_ID"] = (
        df_raw["Arrival_Date"].astype(str)
        + "_"
        + df_raw[COL_SAMPLE_ID].astype(str)
    )

    # Parse ResultNumber safely (default to 1 if missing/non-numeric)
    if COL_RESULT_NUM in df_raw.columns:
        df_raw[COL_RESULT_NUM] = pd.to_numeric(
            df_raw[COL_RESULT_NUM], errors="coerce"
        ).fillna(1)
    else:
        df_raw[COL_RESULT_NUM] = 1

    # Classify Assay Type based on ACN (10000 to 20000 = IM, otherwise CC)
    acn_numeric = pd.to_numeric(df_raw[COL_ACN], errors="coerce")
    df_raw["Assay_Category"] = acn_numeric.apply(
        lambda x: "Immunoassay (IM)"
        if pd.notna(x) and (10000 <= x <= 20000)
        else "Clinical Chemistry (CC)"
    )

    return df_raw


# =========================================================
# SIDEBAR CONTROLS
# =========================================================
with st.sidebar:
    st.markdown("## 🔬 Lab Analyzer")
    st.caption("Automation Performance & Rerun Suite")
    st.divider()

    st.markdown("### 1. Upload Dataset")
    uploaded_file = st.file_uploader(
        "Upload Excel, CSV, or TXT export",
        type=["xlsx", "csv", "txt"],
        label_visibility="collapsed",
    )

# =========================================================
# EMPTY STATE (BEFORE FILE UPLOAD)
# =========================================================
if uploaded_file is None:
    st.title("🔬 Laboratory Data Analyzer Dashboard")
    st.markdown(
        "Upload your raw lab automation export in the left sidebar to inspect daily volumes, **test rerun rates**, CC/IM assay ratios, TAT performance, and instrument workloads."
    )
    st.info(
        "👈 **Get Started:** Drag and drop your `.xlsx`, `.csv`, or `.txt` file into the sidebar uploader."
    )

    with st.expander("ℹ️ Supported Columns & Logic Reference"):
        st.markdown(f"""
        * **Core Identifiers:** `{COL_SAMPLE_ID}`, `{COL_TEST_NAME}`, `{COL_MATERIAL}`, `{COL_ACN}`, `{COL_INSTRUMENT}`
        * **Rerun Tracking:** `{COL_RESULT_NUM}` (`1` = initial run, `> 1` = rerun). Rerun rates are calculated at the unique sample-test level (`Unique_Tube_ID` + `{COL_TEST_NAME}`).
        * **Timestamps:** `{COL_REG_DATE}` / `{COL_FIRST_SCAN_DATE}` / `{COL_RESULT_DATE}` / `{COL_VAL_DATE}` + corresponding Time columns.
        """)
    st.stop()

# =========================================================
# DATA PROCESSING & SIDEBAR DATE FILTERING
# =========================================================
with st.spinner("Loading and parsing dataset..."):
    df_raw = load_and_parse_data(uploaded_file.getvalue(), uploaded_file.name)

has_result_num_col = COL_RESULT_NUM in pd.read_csv(
    io.BytesIO(uploaded_file.getvalue()), nrows=1
).columns if (
    uploaded_file.name.endswith(".csv") or uploaded_file.name.endswith(".txt")
) else True

valid_df = df_raw.dropna(subset=["Arrival_Date"])
if valid_df.empty:
    st.error(
        "No valid arrival dates found in the uploaded file. Please check your date columns."
    )
    st.stop()

daily_stats = (
    valid_df.groupby("Arrival_Date")
    .agg(
        Test_Count=(COL_TEST_NAME, "count"),
        Sample_Count=("Unique_Tube_ID", "nunique"),
    )
    .sort_index(ascending=False)
)

peak_test_date = daily_stats["Test_Count"].idxmax()
peak_sample_date = daily_stats["Sample_Count"].idxmax()
sorted_dates = daily_stats.index.tolist()


def format_date_label(d):
    t_cnt = daily_stats.loc[d, "Test_Count"]
    s_cnt = daily_stats.loc[d, "Sample_Count"]
    tags = []
    if d == peak_test_date and d == peak_sample_date:
        tags.append("⭐ Peak Both")
    else:
        if d == peak_test_date:
            tags.append("🧪 Peak Tests")
        if d == peak_sample_date:
            tags.append("🧫 Peak Samples")
    tag_str = f" [{' | '.join(tags)}]" if tags else ""
    return f"{d} ({t_cnt:,} tests | {s_cnt:,} tubes){tag_str}"


with st.sidebar:
    st.markdown("### 2. Date Selection")
    peak_mode = st.radio(
        "Quick Jump:",
        options=["Peak Test Day", "Peak Sample Day", "Manual Select"],
        index=0,
    )

    if peak_mode == "Peak Test Day":
        default_date = peak_test_date
    elif peak_mode == "Peak Sample Day":
        default_date = peak_sample_date
    else:
        default_date = sorted_dates[0]

    selected_date = st.selectbox(
        "Analysis Date:",
        options=sorted_dates,
        index=sorted_dates.index(default_date),
        format_func=format_date_label,
    )

    st.divider()
    export_placeholder = st.empty()
    st.divider()
    if st.button("🔒 Lock / Log Out", use_container_width=True):
        st.session_state["authenticated"] = False
        st.rerun()

# Filter data for selected date
df = df_raw[df_raw["Arrival_Date"] == selected_date].copy()
df["TAT_Scan_to_Result"] = (
    df["ResultDateTime"] - df["FirstScanDateTime"]
).dt.total_seconds() / 60

# =========================================================
# CORE METRICS & RERUN CALCULATIONS
# =========================================================
total_tests = len(df)
cc_count = len(df[df["Assay_Category"] == "Clinical Chemistry (CC)"])
im_count = len(df[df["Assay_Category"] == "Immunoassay (IM)"])
cc_pct = (cc_count / total_tests * 100) if total_tests > 0 else 0.0
im_pct = (im_count / total_tests * 100) if total_tests > 0 else 0.0

cc_to_im_pct_ratio = (cc_count / im_count * 100) if im_count > 0 else None
cc_to_im_split_str = f"{cc_pct:.1f}% : {im_pct:.1f}%"
cc_to_im_rel_str = (
    f"{cc_to_im_pct_ratio:.1f}%" if cc_to_im_pct_ratio is not None else "N/A"
)

# --- RERUN RATE CALCULATIONS (SAMPLE-TEST LEVEL) ---
# Deduplicate by Unique_Tube_ID + TestName taking max ResultNumber
# Prevents inflated denominators when reruns generate extra rows
unique_test_events = df.groupby(
    ["Unique_Tube_ID", COL_TEST_NAME, "Assay_Category"], as_index=False
)[COL_RESULT_NUM].max()
unique_test_events["Is_Rerun"] = unique_test_events[COL_RESULT_NUM] > 1

rerun_summary_df = (
    unique_test_events.groupby([COL_TEST_NAME, "Assay_Category"], as_index=False)
    .agg(
        Unique_Samples_Tested=("Unique_Tube_ID", "count"),
        Rerun_Samples=("Is_Rerun", "sum"),
        Max_Run_Attempt=(COL_RESULT_NUM, "max"),
    )
    .rename(
        columns={
            COL_TEST_NAME: "Test Name",
            "Assay_Category": "Assay Category",
        }
    )
)
rerun_summary_df["Single_Run_Samples"] = (
    rerun_summary_df["Unique_Samples_Tested"]
    - rerun_summary_df["Rerun_Samples"]
)
rerun_summary_df["Rerun Rate (%)"] = (
    (
        rerun_summary_df["Rerun_Samples"]
        / rerun_summary_df["Unique_Samples_Tested"]
    )
    * 100
).round(2)
rerun_summary_df = rerun_summary_df[
    [
        "Test Name",
        "Assay Category",
        "Unique_Samples_Tested",
        "Single_Run_Samples",
        "Rerun_Samples",
        "Rerun Rate (%)",
        "Max_Run_Attempt",
    ]
].sort_values(
    by=["Rerun Rate (%)", "Rerun_Samples", "Unique_Samples_Tested"],
    ascending=[False, False, False],
)

total_unique_test_events = int(rerun_summary_df["Unique_Samples_Tested"].sum())
total_rerun_events = int(rerun_summary_df["Rerun_Samples"].sum())
overall_rerun_rate = (
    round((total_rerun_events / total_unique_test_events * 100), 2)
    if total_unique_test_events > 0
    else 0.0
)

# Raw rows where ResultNumber > 1
rerun_raw_df = df[df[COL_RESULT_NUM] > 1].copy()

# Per-Test TAT & Assay Category
df_per_test_tat = (
    df.groupby([COL_TEST_NAME, "Assay_Category"])["TAT_Scan_to_Result"]
    .agg(["count", "mean"])
    .round(2)
    .reset_index()
)
df_per_test_tat.columns = [
    "Test Name",
    "Assay Category",
    "Total Count",
    "Avg Scan-to-Result TAT (Min)",
]
df_per_test_tat = df_per_test_tat.sort_values("Total Count", ascending=False)

# Assay Category Summary (CC vs IM)
assay_summary_df = (
    df.groupby("Assay_Category")
    .agg(
        Test_Count=(COL_TEST_NAME, "count"),
        Unique_Samples=("Unique_Tube_ID", "nunique"),
        Avg_TAT_Min=("TAT_Scan_to_Result", "mean"),
    )
    .round(2)
    .reset_index()
)
assay_summary_df["Share of Total Tests (%)"] = (
    ((assay_summary_df["Test_Count"] / total_tests) * 100).round(2)
    if total_tests > 0
    else 0.0
)
assay_summary_df.columns = [
    "Assay Category",
    "Total Tests",
    "Unique Samples",
    "Avg TAT (Min)",
    "Share of Total Tests (%)",
]

ratio_rows = pd.DataFrame([
    {
        "Assay Category": "CC : IM Split (%)",
        "Total Tests": f"{cc_count} : {im_count}",
        "Unique Samples": "-",
        "Avg TAT (Min)": "-",
        "Share of Total Tests (%)": cc_to_im_split_str,
    },
    {
        "Assay Category": "CC to IM Ratio (CC / IM %)",
        "Total Tests": "-",
        "Unique Samples": "-",
        "Avg TAT (Min)": "-",
        "Share of Total Tests (%)": cc_to_im_rel_str,
    },
])
assay_summary_excel = pd.concat(
    [assay_summary_df, ratio_rows], ignore_index=True
)

# Sample-Level Aggregation
sample_level_df = (
    df.groupby("Unique_Tube_ID")
    .agg(
        Sample_Type=(COL_MATERIAL, "first"),
        Test_Combination=(
            COL_TEST_NAME,
            lambda x: " + ".join(sorted(set(x.dropna().astype(str)))),
        ),
        Instruments_Used=(
            COL_INSTRUMENT,
            lambda x: " + ".join(sorted(set(x.dropna().astype(str)))),
        ),
        Assay_Combination=(
            "Assay_Category",
            lambda x: " + ".join(sorted(set(x.dropna().astype(str)))),
        ),
    )
    .reset_index()
)

test_combo_totals = (
    sample_level_df["Test_Combination"].value_counts().reset_index()
)
test_combo_totals.columns = ["Test_Combination", "Total_Freq"]

test_combo_freq = (
    sample_level_df.groupby(["Test_Combination", "Instruments_Used"])
    .size()
    .reset_index(name="Frequency")
)
test_combo_freq = test_combo_freq.merge(
    test_combo_totals, on="Test_Combination"
)
test_combo_freq = test_combo_freq.sort_values(
    by=["Total_Freq", "Frequency"], ascending=[False, False]
)
test_combo_freq = test_combo_freq[
    ["Test_Combination", "Instruments_Used", "Frequency"]
]
test_combo_freq.columns = [
    "Test Combination",
    "Instrument Combination",
    "Frequency",
]

inst_combo_freq = (
    sample_level_df["Instruments_Used"].value_counts().reset_index()
)
inst_combo_freq.columns = ["Instrument Combination", "Sample Count"]

sample_type_freq = sample_level_df["Sample_Type"].value_counts().reset_index()
sample_type_freq.columns = ["Sample Type", "Count"]

# Daily Overview Table
daily_overview_display = daily_stats.reset_index().copy()
daily_overview_display["Peak Status"] = daily_overview_display[
    "Arrival_Date"
].apply(
    lambda d: "⭐ Peak Tests & Samples"
    if (d == peak_test_date and d == peak_sample_date)
    else (
        "🧪 Peak Tests"
        if d == peak_test_date
        else ("🧫 Peak Samples" if d == peak_sample_date else "")
    )
)
daily_overview_display.columns = [
    "Date",
    "Total Tests",
    "Total Samples",
    "Peak Status",
]

# =========================================================
# HEADER & TOP KPI RIBBON
# =========================================================
header_col1, header_col2 = st.columns([2.5, 1.5])
with header_col1:
    st.title("🔬 Laboratory Data Analyzer")
    st.caption(
        f"Showing operational analytics for **{selected_date}**  •  "
        f"Dataset Peak Tests: `{peak_test_date}` ({daily_stats.loc[peak_test_date, 'Test_Count']:,})  |  "
        f"Peak Tubes: `{peak_sample_date}` ({daily_stats.loc[peak_sample_date, 'Sample_Count']:,})"
    )

with header_col2:
    with st.expander("📅 All Dates Volume Overview"):
        st.dataframe(
            daily_overview_display,
            use_container_width=True,
            hide_index=True,
            height=200,
        )

# 8-Column KPI Strip (including Rerun Rate)
k1, k2, k3, k4, k5, k6, k7, k8 = st.columns(8)
avg_overall_tat = df["TAT_Scan_to_Result"].mean()

if selected_date == peak_test_date and selected_date == peak_sample_date:
    date_badge = "Peak Both"
elif selected_date == peak_test_date:
    date_badge = "Peak Tests"
elif selected_date == peak_sample_date:
    date_badge = "Peak Tubes"
else:
    date_badge = "Standard Day"

k1.metric("Selected Date", f"{selected_date}", date_badge)
k2.metric("Total Test Rows", f"{total_tests:,}")
k3.metric("Unique Tubes", f"{len(sample_level_df):,}")
k4.metric(
    "Overall Rerun Rate",
    f"{overall_rerun_rate:.2f}%",
    f"{total_rerun_events:,} reruns",
    delta_color="inverse",
)
k5.metric("Clinical Chem (CC)", f"{cc_count:,}", f"{cc_pct:.1f}%")
k6.metric("Immunoassay (IM)", f"{im_count:,}", f"{im_pct:.1f}%")
k7.metric("CC : IM Split", cc_to_im_split_str, f"Ratio: {cc_to_im_rel_str}")
k8.metric(
    "Avg Scan-Result TAT",
    f"{avg_overall_tat:.1f}m" if pd.notna(avg_overall_tat) else "N/A",
)

st.markdown("<br>", unsafe_allow_html=True)

# =========================================================
# TABBED WORKSPACE
# =========================================================
tab_reruns, tab_overview, tab_first_scan, tab_workflows, tab_hourly = st.tabs([
    "🔄 Rerun Rate Analysis",
    "🧬 Assay & Volume Overview",
    "🕒 First Scan Time Explorer",
    "⚙️ Test & Instrument Workflows",
    "📈 Hourly Arrival Pattern",
])

# ---------------------------------------------------------
# TAB 1: RERUN RATE ANALYSIS (NEW FEATURE)
# ---------------------------------------------------------
with tab_reruns:
    st.subheader(f"🔄 Test Rerun Rate Breakdown ({selected_date})")
    st.caption(
        "Calculated at the unique sample-test level: samples where `ResultNumber > 1` divided by total unique samples tested for each assay."
    )

    # Top Rerun Summary Metrics
    r_col1, r_col2, r_col3, r_col4 = st.columns(4)
    tests_with_reruns = rerun_summary_df[rerun_summary_df["Rerun_Samples"] > 0]
    top_rerun_test = (
        tests_with_reruns.iloc[0]["Test Name"]
        if not tests_with_reruns.empty
        else "None"
    )
    top_rerun_pct = (
        f"{tests_with_reruns.iloc[0]['Rerun Rate (%)']:.2f}%"
        if not tests_with_reruns.empty
        else "0.00%"
    )
    most_frequent_rerun_test = (
        tests_with_reruns.sort_values("Rerun_Samples", ascending=False).iloc[0][
            "Test Name"
        ]
        if not tests_with_reruns.empty
        else "None"
    )
    most_frequent_rerun_cnt = (
        f"{int(tests_with_reruns['Rerun_Samples'].max()):,} samples"
        if not tests_with_reruns.empty
        else "0 samples"
    )

    r_col1.metric(
        "Unique Sample-Test Pairs", f"{total_unique_test_events:,}"
    )
    r_col2.metric(
        "Total Rerun Pairs (ResultNumber > 1)",
        f"{total_rerun_events:,}",
        f"{overall_rerun_rate:.2f}% overall",
        delta_color="inverse",
    )
    r_col3.metric(
        "Highest Rerun Rate Assay",
        top_rerun_test,
        top_rerun_pct,
        delta_color="inverse",
    )
    r_col4.metric(
        "Highest Rerun Volume Assay",
        most_frequent_rerun_test,
        most_frequent_rerun_cnt,
        delta_color="inverse",
    )

    st.markdown("---")

    # Filter controls for Rerun Table & Chart
    f_col1, f_col2, f_col3 = st.columns([1.2, 1.2, 1.6])
    with f_col1:
        rerun_cat_filter = st.selectbox(
            "Filter by Assay Category:",
            ["All Categories", "Clinical Chemistry (CC)", "Immunoassay (IM)"],
            key="rerun_cat",
        )
    with f_col2:
        min_samples_filter = st.number_input(
            "Min. Samples Tested (filter low-N noise):",
            min_value=1,
            value=1,
            step=5,
        )
    with f_col3:
        only_show_reruns = st.checkbox(
            "Show only tests with at least 1 rerun (Rerun Rate > 0%)",
            value=False,
        )

    filtered_rerun_df = rerun_summary_df.copy()
    if rerun_cat_filter != "All Categories":
        filtered_rerun_df = filtered_rerun_df[
            filtered_rerun_df["Assay Category"] == rerun_cat_filter
        ]
    filtered_rerun_df = filtered_rerun_df[
        filtered_rerun_df["Unique_Samples_Tested"] >= min_samples_filter
    ]
    if only_show_reruns:
        filtered_rerun_df = filtered_rerun_df[
            filtered_rerun_df["Rerun_Samples"] > 0
        ]

    chart_r_col, table_r_col = st.columns([1, 1.3], gap="large")

    with chart_r_col:
        st.markdown("#### Top Assays by Rerun Rate (%)")
        top_reruns_chart = (
            filtered_rerun_df[filtered_rerun_df["Rerun Rate (%)"] > 0]
            .head(15)
            .iloc[::-1]
        )
        if not top_reruns_chart.empty:
            fig_rerun = px.bar(
                top_reruns_chart,
                x="Rerun Rate (%)",
                y="Test Name",
                color="Assay Category
