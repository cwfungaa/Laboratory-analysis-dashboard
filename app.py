import io
import re
from google import genai
from google.genai import types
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
    .block-container {
        padding-top: 3.5rem;
        padding-bottom: 2rem;
    }
    div[data-testid="metric-container"] {
        background-color: rgba(14, 165, 233, 0.06);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-left: 4px solid #0ea5e9;
        padding: 14px 18px;
        border-radius: 10px;
    }
    div[data-testid="metric-container"] label {
        font-size: 0.85rem !important;
        font-weight: 600 !important;
    }

    /* Clean Borderless Underline Tab Bar (No Rectangles) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 28px;
        background-color: transparent !important;
        padding: 0 4px;
        border: none !important;
        border-bottom: 1px solid rgba(148, 163, 184, 0.25) !important;
        border-radius: 0 !important;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        height: 48px;
        padding: 8px 4px 12px 4px;
        background-color: transparent !important;
        border: none !important;
        border-bottom: 3px solid transparent !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"] p {
        font-size: 1.05rem !important;
        font-weight: 600 !important;
        color: #94a3b8 !important;
        margin: 0 !important;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: transparent !important;
        border-bottom: 3px solid rgba(56, 189, 248, 0.45) !important;
    }
    .stTabs [data-baseweb="tab"]:hover p {
        color: #f8fafc !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: transparent !important;
        border: none !important;
        border-bottom: 3px solid #38bdf8 !important;
        box-shadow: none !important;
    }
    .stTabs [aria-selected="true"] p {
        color: #38bdf8 !important;
        font-weight: 700 !important;
    }
    /* Hide Streamlit's default red indicator */
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {
        display: none !important;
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


def format_time_24h(dt_val, with_icon=False):
    """Format timestamp into 24-hour clock time (HH:MM:SS), optionally prefixed with clock icon."""
    if pd.isna(dt_val):
        return "N/A"
    time_str = dt_val.strftime("%H:%M:%S")
    return f"🕒 @ {time_str}" if with_icon else time_str


def format_hour_window_24h(hour_24, with_icon=False):
    """Format 0-23 hour integer into unmistakable 24-hour time slot (e.g. '16:00–16:59')."""
    window_str = f"{hour_24:02d}:00–{hour_24:02d}:59"
    return f"🕒 {window_str}" if with_icon else window_str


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

    if COL_RESULT_NUM in df_raw.columns:
        df_raw[COL_RESULT_NUM] = pd.to_numeric(
            df_raw[COL_RESULT_NUM], errors="coerce"
        ).fillna(1)
    else:
        df_raw[COL_RESULT_NUM] = 1

    acn_numeric = pd.to_numeric(df_raw[COL_ACN], errors="coerce")
    df_raw["Assay_Category"] = acn_numeric.apply(
        lambda x: "Immunoassay (IM)"
        if pd.notna(x) and (10000 <= x <= 20000)
        else "Clinical Chemistry (CC)"
    )

    return df_raw


@st.cache_data(show_spinner=False)
def build_ai_dataset_context(df_all):
    """Build a compact, privacy-safe aggregate summary across all dates for Gemini comparisons."""
    valid = df_all.dropna(subset=["Arrival_Date"]).copy()
    valid["TAT_Min"] = (
        valid["ResultDateTime"] - valid["FirstScanDateTime"]
    ).dt.total_seconds() / 60
    valid["Arrival_Hour"] = valid["FirstScanDateTime"].dt.hour

    # 1. Daily summary across all dates
    daily_list = []
    for d, grp in valid.groupby("Arrival_Date"):
        uniq_ev = grp.groupby(["Unique_Tube_ID", COL_TEST_NAME])[
            COL_RESULT_NUM
        ].max()
        reruns = int((uniq_ev > 1).sum())
        tot_ev = int(len(uniq_ev))
        cc_n = int((grp["Assay_Category"] == "Clinical Chemistry (CC)").sum())
        im_n = int((grp["Assay_Category"] == "Immunoassay (IM)").sum())
        daily_list.append({
            "Date": str(d),
            "Total_Test_Rows": int(len(grp)),
            "Unique_Tubes": int(grp["Unique_Tube_ID"].nunique()),
            "CC_Tests": cc_n,
            "IM_Tests": im_n,
            "Rerun_Pairs": reruns,
            "Rerun_Rate_%": round(reruns / tot_ev * 100, 2) if tot_ev else 0.0,
            "Avg_TAT_Min": round(float(grp["TAT_Min"].mean()), 2)
            if grp["TAT_Min"].notna().any()
            else None,
        })
    daily_summary_csv = pd.DataFrame(daily_list).to_csv(index=False)

    # 2. Per-date + per-test metrics (volume, TAT, rerun rate)
    ev_all = (
        valid.groupby(
            ["Arrival_Date", COL_TEST_NAME, "Assay_Category", "Unique_Tube_ID"],
            as_index=False,
        )
        .agg(
            Max_Run=(COL_RESULT_NUM, "max"),
            Avg_TAT=("TAT_Min", "mean"),
        )
    )
    ev_all["Is_Rerun"] = ev_all["Max_Run"] > 1
    per_date_test = (
        ev_all.groupby(
            ["Arrival_Date", COL_TEST_NAME, "Assay_Category"], as_index=False
        )
        .agg(
            Unique_Samples=("Unique_Tube_ID", "count"),
            Rerun_Samples=("Is_Rerun", "sum"),
            Avg_TAT_Min=("Avg_TAT", "mean"),
        )
        .round(2)
    )
    per_date_test["Rerun_Rate_%"] = (
        per_date_test["Rerun_Samples"] / per_date_test["Unique_Samples"] * 100
    ).round(2)
    per_date_test_csv = per_date_test.to_csv(index=False)

    # 3. Per-date instrument & sample material breakdown
    inst_by_date = (
        valid.groupby(["Arrival_Date", COL_INSTRUMENT])["Unique_Tube_ID"]
        .nunique()
        .reset_index(name="Unique_Tubes")
        .to_csv(index=False)
    )
    mat_by_date = (
        valid.groupby(["Arrival_Date", COL_MATERIAL])["Unique_Tube_ID"]
        .nunique()
        .reset_index(name="Unique_Tubes")
        .to_csv(index=False)
    )

    return (
        f"=== DATASET DAILY OVERVIEW ===\n{daily_summary_csv}\n"
        f"=== PER-DATE & PER-TEST METRICS (VOLUME, RERUN RATE, TAT) ===\n{per_date_test_csv}\n"
        f"=== INSTRUMENT USAGE BY DATE (UNIQUE TUBES) ===\n{inst_by_date}\n"
        f"=== SAMPLE MATERIAL BY DATE (UNIQUE TUBES) ===\n{mat_by_date}"
    )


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
        "Upload your raw lab automation export in the left sidebar to inspect daily volumes, **test rerun rates**, CC/IM assay ratios, TAT performance, instrument workloads, and **AI comparisons**."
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
    is_peak_test = d == peak_test_date
    is_peak_sample = d == peak_sample_date

    star_prefix = "⭐ " if (is_peak_test or is_peak_sample) else ""

    if is_peak_test and is_peak_sample:
        tag_str = " [Peak Tests & Samples]"
    elif is_peak_test:
        tag_str = " [Peak Tests]"
    elif is_peak_sample:
        tag_str = " [Peak Samples]"
    else:
        tag_str = ""

    return f"{star_prefix}{d} ({t_cnt:,} tests | {s_cnt:,} tubes){tag_str}"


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

rerun_raw_df = df[df[COL_RESULT_NUM] > 1].copy()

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

daily_overview_display = daily_stats.reset_index().copy()
daily_overview_display["Peak Status"] = daily_overview_display[
    "Arrival_Date"
].apply(
    lambda d: "⭐ Peak Tests & Samples"
    if (d == peak_test_date and d == peak_sample_date)
    else (
        "⭐ Peak Tests"
        if d == peak_test_date
        else ("⭐ Peak Samples" if d == peak_sample_date else "")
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
st.title("🔬 Laboratory Data Analyzer")
st.caption(
    f"Showing operational analytics for **{selected_date}**  •  "
    f"Dataset Peak Tests: `{peak_test_date}` ({daily_stats.loc[peak_test_date, 'Test_Count']:,})  |  "
    f"Peak Tubes: `{peak_sample_date}` ({daily_stats.loc[peak_sample_date, 'Sample_Count']:,})"
)

with st.expander("📅 View All Dates Volume Overview"):
    st.dataframe(
        daily_overview_display,
        use_container_width=True,
        hide_index=True,
        height=220,
    )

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
    f"{avg_overall_tat:.1f} min" if pd.notna(avg_overall_tat) else "N/A",
)

st.markdown("<br>", unsafe_allow_html=True)

# =========================================================
# TABBED WORKSPACE
# =========================================================
(
    tab_overview,
    tab_reruns,
    tab_test_specific,
    tab_workflows,
    tab_hourly,
    tab_chatbot,
) = st.tabs([
    "🧬 Assay & Volume Overview",
    "🔄 Rerun Rate Analysis",
    "🧪 Test Specific Analysis",
    "⚙️ Test combination & Instrument selection",
    "📈 Hourly Arrival Pattern",
    "💬 AI Comparison Assistant",
])

# ---------------------------------------------------------
# TAB 1: ASSAY & VOLUME OVERVIEW
# ---------------------------------------------------------
with tab_overview:
    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.subheader(
            f"🧬 Clinical Chemistry (CC) vs. Immunoassay (IM) — {cc_to_im_split_str}"
        )
        fig_assay = px.pie(
            assay_summary_df,
            values="Total Tests",
            names="Assay Category",
            hole=0.48,
            color="Assay Category",
            color_discrete_map={
                "Clinical Chemistry (CC)": "#0284c7",
                "Immunoassay (IM)": "#f97316",
            },
            height=370,
            template="plotly_white",
        )
        fig_assay.update_traces(
            textposition="inside", textinfo="percent+label+value"
        )
        fig_assay.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_assay, use_container_width=True)
        with st.expander("View CC vs. IM Summary & Ratio Table"):
            st.dataframe(
                assay_summary_excel, use_container_width=True, hide_index=True
            )

        st.subheader("🩸 Sample Material Distribution")
        fig_mat = px.pie(
            sample_type_freq,
            values="Count",
            names="Sample Type",
            hole=0.48,
            color_discrete_sequence=px.colors.qualitative.Set2,
            height=370,
            template="plotly_white",
        )
        fig_mat.update_traces(textposition="inside", textinfo="percent+label")
        fig_mat.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_mat, use_container_width=True)
        with st.expander("View Sample Material Data Table"):
            st.dataframe(
                sample_type_freq, use_container_width=True, hide_index=True
            )

    with col2:
        st.subheader("⏱️ Top Tests by Volume, Assay Type & Avg TAT")
        top_tat = df_per_test_tat.head(15).iloc[::-1]
        max_tat_cnt = int(top_tat["Total Count"].max()) if not top_tat.empty else 1
        fig_tat = px.bar(
            top_tat,
            x="Total Count",
            y="Test Name",
            color="Assay Category",
            orientation="h",
            text=top_tat.apply(
                lambda r: f"{r['Total Count']} ({r['Avg Scan-to-Result TAT (Min)']}m)",
                axis=1,
            ),
            hover_data=["Assay Category", "Avg Scan-to-Result TAT (Min)"],
            color_discrete_map={
                "Clinical Chemistry (CC)": "#0284c7",
                "Immunoassay (IM)": "#f97316",
            },
            labels={
                "Test Name": "",
                "Avg Scan-to-Result TAT (Min)": "Avg TAT (min)",
            },
            height=480,
            template="plotly_white",
        )
        fig_tat.update_traces(textposition="outside", cliponaxis=False)
        fig_tat.update_xaxes(range=[0, max(max_tat_cnt * 1.22, 2)])
        fig_tat.update_layout(
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                title="",
            ),
            margin=dict(l=10, r=20, t=40, b=10),
        )
        st.plotly_chart(fig_tat, use_container_width=True)
        with st.expander("View All Test Volumes & TAT Table", expanded=True):
            st.dataframe(
                df_per_test_tat,
                use_container_width=True,
                hide_index=True,
                height=260,
            )

# ---------------------------------------------------------
# TAB 2: RERUN RATE ANALYSIS
# ---------------------------------------------------------
with tab_reruns:
    st.subheader(f"🔄 Test Rerun Rate Breakdown ({selected_date})")
    st.caption(
        "Calculated at the unique sample-test level: samples where `ResultNumber > 1` divided by total unique samples tested for each assay."
    )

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
            max_rerun_pct_chart = float(top_reruns_chart["Rerun Rate (%)"].max())
            fig_rerun = px.bar(
                top_reruns_chart,
                x="Rerun Rate (%)",
                y="Test Name",
                color="Assay Category",
                orientation="h",
                text=top_reruns_chart.apply(
                    lambda r: f"{r['Rerun Rate (%)']:.1f}% ({int(r['Rerun_Samples'])}/{int(r['Unique_Samples_Tested'])})",
                    axis=1,
                ),
                color_discrete_map={
                    "Clinical Chemistry (CC)": "#0284c7",
                    "Immunoassay (IM)": "#f97316",
                },
                labels={"Test Name": "", "Rerun Rate (%)": "Rerun Rate (%)"},
                height=460,
                template="plotly_white",
            )
            fig_rerun.update_traces(textposition="outside", cliponaxis=False)
            fig_rerun.update_xaxes(range=[0, max(max_rerun_pct_chart * 1.25, 2)])
            fig_rerun.update_layout(
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1,
                    title="",
                ),
                margin=dict(l=10, r=20, t=40, b=10),
            )
            st.plotly_chart(fig_rerun, use_container_width=True)
        else:
            st.success(
                "🎉 No reruns recorded for the selected filters on this date!"
            )

    with table_r_col:
        st.markdown("#### Per-Test Rerun Rate Table")
        max_rate_val = (
            float(filtered_rerun_df["Rerun Rate (%)"].max())
            if not filtered_rerun_df.empty
            else 10.0
        )
        st.dataframe(
            filtered_rerun_df,
            use_container_width=True,
            hide_index=True,
            height=460,
            column_config={
                "Unique_Samples_Tested": st.column_config.NumberColumn(
                    "Total Samples", format="%d"
                ),
                "Single_Run_Samples": st.column_config.NumberColumn(
                    "1st-Pass OK", format="%d"
                ),
                "Rerun_Samples": st.column_config.NumberColumn(
                    "Rerun Samples", format="%d"
                ),
                "Max_Run_Attempt": st.column_config.NumberColumn(
                    "Max Result#", format="%d"
                ),
                "Rerun Rate (%)": st.column_config.ProgressColumn(
                    "Rerun Rate (%)",
                    format="%.2f%%",
                    min_value=0,
                    max_value=max(max_rate_val, 5.0),
                ),
            },
        )

    with st.expander(
        f"🔍 Inspect Raw Rerun Records (`ResultNumber > 1` — {len(rerun_raw_df):,} rows)",
        expanded=False,
    ):
        if not rerun_raw_df.empty:
            rerun_display_cols = [
                c
                for c in [
                    COL_SAMPLE_ID,
                    COL_TEST_NAME,
                    "Assay_Category",
                    COL_RESULT_NUM,
                    COL_INSTRUMENT,
                    COL_MATERIAL,
                    "FirstScanDateTime",
                    "ResultDateTime",
                    "TAT_Scan_to_Result",
                ]
                if c in rerun_raw_df.columns
            ]
            st.dataframe(
                rerun_raw_df[rerun_display_cols].sort_values(
                    by=[COL_TEST_NAME, COL_SAMPLE_ID, COL_RESULT_NUM]
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No rows with `ResultNumber > 1` found on this date.")

# ---------------------------------------------------------
# TAB 3: TEST SPECIFIC ANALYSIS
# ---------------------------------------------------------
with tab_test_specific:
    st.subheader(f"🧪 Test Specific Analysis ({selected_date})")

    test_counts_on_date = df[COL_TEST_NAME].dropna().astype(str).value_counts()
    available_tests = sorted(test_counts_on_date.index.tolist())

    col_t_select, col_t_summary = st.columns([1.2, 2.8])
    with col_t_select:
        selected_test = st.selectbox(
            "🧪 Select Test to Inspect:",
            options=["All Tests (Overview)"] + available_tests,
            index=0,
            format_func=lambda t: t
            if t == "All Tests (Overview)"
            else f"{t} ({test_counts_on_date[t]:,} rows)",
        )

    test_log_export = None
    if selected_test != "All Tests (Overview)":
        df_test = (
            df[df[COL_TEST_NAME].astype(str) == selected_test]
            .dropna(subset=["FirstScanDateTime"])
            .sort_values("FirstScanDateTime")
            .copy()
        )

        if not df_test.empty:
            first_scan_earliest = format_time_24h(
                df_test["FirstScanDateTime"].min(), with_icon=True
            )
            first_scan_latest = format_time_24h(
                df_test["FirstScanDateTime"].max(), with_icon=True
            )
            df_test["Scan_Hour"] = df_test["FirstScanDateTime"].dt.hour
            hour_counts_series = df_test["Scan_Hour"].value_counts()
            peak_hour = int(hour_counts_series.idxmax())
            peak_hour_count = int(hour_counts_series.max())
            peak_hour_label = format_hour_window_24h(
                peak_hour, with_icon=True
            )
            avg_test_tat = df_test["TAT_Scan_to_Result"].mean()

            with col_t_summary:
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Test Volume", f"{len(df_test):,}")
                m2.metric(
                    "Earliest First Scan (24h)",
                    first_scan_earliest,
                    "Time of day",
                )
                m3.metric(
                    "Peak First Scan Slot (24h)",
                    peak_hour_label,
                    f"{peak_hour_count:,} tests",
                )
                m4.metric(
                    "Latest First Scan (24h)",
                    first_scan_latest,
                    "Time of day",
                )
                m5.metric(
                    "Avg Duration (TAT)",
                    f"{avg_test_tat:.1f} min"
                    if pd.notna(avg_test_tat)
                    else "N/A",
                    "Elapsed time",
                )

            chart_c1, chart_c2 = st.columns(2)

            with chart_c1:
                hr_test_counts = (
                    df_test["Scan_Hour"]
                    .value_counts()
                    .reindex(range(24), fill_value=0)
                )
                hr_short_labels = [f"{h:02d}:00" for h in range(24)]
                hr_full_windows = [format_hour_window_24h(h) for h in range(24)]
                max_hr_val = (
                    int(hr_test_counts.max()) if not hr_test_counts.empty else 1
                )

                fig_test_hr = px.bar(
                    x=hr_short_labels,
                    y=hr_test_counts.values,
                    text=hr_test_counts.values,
                    custom_data=[hr_full_windows],
                    labels={
                        "x": "Time of Day (24h Clock)",
                        "y": "Number of Tests",
                    },
                    title=f"Hourly First Scan Distribution — {selected_test}",
                    color_discrete_sequence=["#0284c7"],
                    height=370,
                    template="plotly_white",
                )
                fig_test_hr.update_traces(
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>Time Window:</b> %{customdata[0]}<br><b>Tests:</b> %{y:,}<extra></extra>",
                )
                fig_test_hr.update_xaxes(
                    tickmode="array",
                    tickvals=[f"{h:02d}:00" for h in range(0, 24, 2)],
                    tickangle=0,
                )
                fig_test_hr.update_yaxes(
                    range=[0, max(max_hr_val * 1.18, 2)],
                )
                fig_test_hr.update_layout(
                    margin=dict(l=10, r=10, t=50, b=10),
                )
                st.plotly_chart(fig_test_hr, use_container_width=True)

            with chart_c2:
                df_test["Instrument_Label"] = (
                    df_test[COL_INSTRUMENT].fillna("Unassigned").astype(str)
                )
                df_test["FirstScanTime_Str"] = df_test[
                    "FirstScanDateTime"
                ].apply(format_time_24h)
                df_test["ResultTime_Str"] = df_test["ResultDateTime"].apply(
                    format_time_24h
                )

                fig_test_scatter = px.scatter(
                    df_test,
                    x="FirstScanDateTime",
                    y="Instrument_Label",
                    color="Instrument_Label",
                    hover_data={
                        COL_SAMPLE_ID: True,
                        COL_RESULT_NUM: True,
                        "FirstScanTime_Str": True,
                        "ResultTime_Str": True,
                        "TAT_Scan_to_Result": ":.1f",
                        "FirstScanDateTime": False,
                        "Instrument_Label": False,
                    },
                    labels={
                        "FirstScanDateTime": "First Scan Time (24h Clock)",
                        "Instrument_Label": "Instrument",
                        "FirstScanTime_Str": "First Scan @ (24h)",
                        "ResultTime_Str": "Result @ (24h)",
                        "TAT_Scan_to_Result": "Duration / TAT (Min)",
                    },
                    title=f"Exact First Scan Timeline by Instrument — {selected_test}",
                    height=370,
                    template="plotly_white",
                )
                fig_test_scatter.update_xaxes(tickformat="%H:%M")
                fig_test_scatter.update_traces(
                    marker=dict(size=9, opacity=0.75)
                )
                fig_test_scatter.update_layout(
                    showlegend=False, margin=dict(l=10, r=10, t=50, b=10)
                )
                st.plotly_chart(fig_test_scatter, use_container_width=True)

            with st.expander(
                f"📋 View All Timestamps for {selected_test} ({len(df_test):,} rows)",
                expanded=True,
            ):
                test_log_export = pd.DataFrame({
                    "SampleID": df_test[COL_SAMPLE_ID],
                    "TestName": df_test[COL_TEST_NAME],
                    "ResultNumber": df_test[COL_RESULT_NUM],
                    "Material": df_test[COL_MATERIAL],
                    "Instrument": df_test[COL_INSTRUMENT],
                    "FirstScanDate": df_test["FirstScanDateTime"].dt.strftime(
                        "%Y-%m-%d"
                    ),
                    "FirstScanTime (24h)": df_test["FirstScanDateTime"].apply(
                        format_time_24h
                    ),
                    "ResultTime (24h)": df_test["ResultDateTime"].apply(
                        format_time_24h
                    ),
                    "ValidationTime (24h)": df_test[
                        "ValidationDateTime"
                    ].apply(format_time_24h),
                    "Duration: Scan-to-Result TAT (Min)": df_test[
                        "TAT_Scan_to_Result"
                    ].round(2),
                })
                st.dataframe(
                    test_log_export, use_container_width=True, hide_index=True
                )
        else:
            st.warning(
                f"No valid First Scan timestamps found for `{selected_test}` on `{selected_date}`."
            )
    else:
        with col_t_summary:
            st.info(
                "👈 Select a specific test from the dropdown on the left to inspect its earliest first scan, peak first scan slot, latest first scan (24h clock), hourly distribution, and sample-level timestamps."
            )

# ---------------------------------------------------------
# TAB 4: TEST COMBINATION & INSTRUMENT SELECTION
# ---------------------------------------------------------
with tab_workflows:
    wf_col1, wf_col2 = st.columns([1.2, 1], gap="large")

    with wf_col1:
        st.subheader("🧪 Top Test & Instrument Combinations")
        top_combos = test_combo_freq.head(12).iloc[::-1]
        fig_combos = px.bar(
            top_combos,
            x="Frequency",
            y="Test Combination",
            color="Instrument Combination",
            orientation="h",
            text="Frequency",
            labels={"Frequency": "Sample Count", "Test Combination": ""},
            height=450,
            template="plotly_white",
        )
        fig_combos.update_layout(
            barmode="stack",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                title="",
            ),
            margin=dict(l=10, r=10, t=40, b=10),
        )
        st.plotly_chart(fig_combos, use_container_width=True)
        with st.expander("View Test & Instrument Data Table", expanded=True):
            st.dataframe(
                test_combo_freq,
                use_container_width=True,
                hide_index=True,
                height=260,
            )

    with wf_col2:
        st.subheader("⚙️ Overall Instrument Usage")
        top_inst = inst_combo_freq.head(12).iloc[::-1]
        max_inst_cnt = int(top_inst["Sample Count"].max()) if not top_inst.empty else 1
        fig_inst = px.bar(
            top_inst,
            x="Sample Count",
            y="Instrument Combination",
            orientation="h",
            text="Sample Count",
            color="Sample Count",
            color_continuous_scale="Teal",
            labels={"Instrument Combination": ""},
            height=450,
            template="plotly_white",
        )
        fig_inst.update_traces(textposition="outside", cliponaxis=False)
        fig_inst.update_xaxes(range=[0, max(max_inst_cnt * 1.15, 2)])
        fig_inst.update_layout(
            coloraxis_showscale=False, margin=dict(l=10, r=20, t=40, b=10)
        )
        st.plotly_chart(fig_inst, use_container_width=True)
        with st.expander("View Instrument Usage Data Table", expanded=True):
            st.dataframe(
                inst_combo_freq,
                use_container_width=True,
                hide_index=True,
                height=260,
            )

# ---------------------------------------------------------
# TAB 5: HOURLY ARRIVAL PATTERN
# ---------------------------------------------------------
with tab_hourly:
    st.subheader(
        f"📈 Hourly Arrival Pattern — Tubes vs. CC & IM Tests ({selected_date})"
    )
    df["Arrival_Hour"] = df["FirstScanDateTime"].dt.hour
    unique_tubes_df = df.drop_duplicates(subset=["Unique_Tube_ID"]).copy()

    hr_tubes = (
        unique_tubes_df["Arrival_Hour"]
        .value_counts()
        .reindex(range(24), fill_value=0)
    )
    hr_cc = (
        df[df["Assay_Category"] == "Clinical Chemistry (CC)"]["Arrival_Hour"]
        .value_counts()
        .reindex(range(24), fill_value=0)
    )
    hr_im = (
        df[df["Assay_Category"] == "Immunoassay (IM)"]["Arrival_Hour"]
        .value_counts()
        .reindex(range(24), fill_value=0)
    )
    hours_labels = [f"{h:02d}:00" for h in range(24)]
    tick_2h = [f"{h:02d}:00" for h in range(0, 24, 2)]
    hours_windows_table = [format_hour_window_24h(h) for h in range(24)]

    fig_hourly = make_subplots(specs=[[{"secondary_y": True}]])

    fig_hourly.add_trace(
        go.Scatter(
            x=hours_labels,
            y=hr_tubes.values,
            name="Total Tubes",
            mode="lines+markers",
            line=dict(color="#0d9488", width=3),
            marker=dict(size=8),
        ),
        secondary_y=False,
    )
    fig_hourly.add_trace(
        go.Scatter(
            x=hours_labels,
            y=hr_cc.values,
            name="Clinical Chemistry (CC) Tests",
            mode="lines+markers",
            line=dict(color="#0284c7", width=2.5, dash="dash"),
            marker=dict(size=7, symbol="square"),
        ),
        secondary_y=True,
    )
    fig_hourly.add_trace(
        go.Scatter(
            x=hours_labels,
            y=hr_im.values,
            name="Immunoassay (IM) Tests",
            mode="lines+markers",
            line=dict(color="#f97316", width=2.5, dash="dot"),
            marker=dict(size=7, symbol="diamond"),
        ),
        secondary_y=True,
    )

    fig_hourly.update_layout(
        hovermode="x unified",
        template="plotly_white",
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        ),
        margin=dict(l=10, r=10, t=30, b=10),
        height=430,
    )
    fig_hourly.update_xaxes(
        title_text="Time of Day (24h Clock)",
        tickmode="array",
        tickvals=tick_2h,
        tickangle=0,
    )
    fig_hourly.update_yaxes(
        title_text="Number of Tubes",
        title_font=dict(color="#0d9488"),
        secondary_y=False,
    )
    fig_hourly.update_yaxes(
        title_text="Number of Tests (CC & IM)",
        title_font=dict(color="#0284c7"),
        secondary_y=True,
    )

    st.plotly_chart(fig_hourly, use_container_width=True)

    # --- SECOND GRAPH: HOURLY ARRIVAL BY SAMPLE TYPE ---
    st.markdown("---")
    st.subheader(f"🩸 Hourly Arrival Pattern by Sample Type ({selected_date})")

    unique_tubes_df["Sample_Type_Clean"] = (
        unique_tubes_df[COL_MATERIAL].fillna("Unknown").astype(str)
    )
    sample_types_list = (
        unique_tubes_df["Sample_Type_Clean"].value_counts().index.tolist()
    )

    hr_mat_pivot = (
        unique_tubes_df.groupby(["Arrival_Hour", "Sample_Type_Clean"])
        .size()
        .unstack(fill_value=0)
        .reindex(range(24), fill_value=0)
    )

    fig_hourly_mat = go.Figure()
    palette = px.colors.qualitative.Set2 + px.colors.qualitative.Bold

    for idx, mat_name in enumerate(sample_types_list):
        if mat_name in hr_mat_pivot.columns:
            fig_hourly_mat.add_trace(
                go.Scatter(
                    x=hours_labels,
                    y=hr_mat_pivot[mat_name].values,
                    name=mat_name,
                    mode="lines+markers",
                    line=dict(
                        color=palette[idx % len(palette)],
                        width=2.5,
                    ),
                    marker=dict(size=7),
                )
            )

    fig_hourly_mat.update_layout(
        hovermode="x unified",
        template="plotly_white",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            title="",
        ),
        margin=dict(l=10, r=10, t=35, b=10),
        height=430,
    )
    fig_hourly_mat.update_xaxes(
        title_text="Time of Day (24h Clock)",
        tickmode="array",
        tickvals=tick_2h,
        tickangle=0,
    )
    fig_hourly_mat.update_yaxes(title_text="Number of Tubes")

    st.plotly_chart(fig_hourly_mat, use_container_width=True)

    with st.expander("📋 View Hourly Sample Type Arrival Table"):
        mat_table_display = hr_mat_pivot[sample_types_list].copy()
        mat_table_display.index = hours_windows_table
        mat_table_display.index.name = "Time-of-Day Window (24h)"
        mat_table_display["Total Tubes"] = mat_table_display.sum(axis=1)
        st.dataframe(
            mat_table_display.reset_index(),
            use_container_width=True,
            hide_index=True,
        )

# ---------------------------------------------------------
# TAB 6: AI COMPARISON ASSISTANT (GEMINI)
# ---------------------------------------------------------
with tab_chatbot:
    st.subheader("💬 AI Lab Data Comparison Assistant")
    st.caption(
        f"Ask questions to compare dates, tests, rerun rates, TAT durations, instruments, or sample types across your uploaded dataset. Currently viewing **{selected_date}**."
    )

    api_key = st.secrets.get("GEMINI_API_KEY")
    if not api_key:
        st.warning(
            "⚠️ `GEMINI_API_KEY` not found in Streamlit Secrets. Add `GEMINI_API_KEY = \"your-key\"` in your app's **Settings → Secrets** to enable the AI Assistant."
        )
    else:
        if "lab_chat_history" not in st.session_state:
            st.session_state["lab_chat_history"] = [
                {
                    "role": "assistant",
                    "content": (
                        f"Hello! I have analyzed your full lab dataset ({len(sorted_dates)} dates, "
                        f"Peak Test Day: **{peak_test_date}**, Peak Sample Day: **{peak_sample_date}**). "
                        f"Ask me to compare any tests, dates, rerun rates, TATs, or instruments!"
                    ),
                }
            ]

        # Quick Suggested Comparison Prompts
        st.markdown("**⚡ Quick Comparison Prompts:**")
        q_col1, q_col2, q_col3, q_col4 = st.columns([1.3, 1.3, 1.3, 0.6])
        quick_prompt = None
        if q_col1.button(
            "📊 Compare Peak Test vs. Peak Sample Day",
            use_container_width=True,
        ):
            quick_prompt = f"Create a side-by-side comparison table comparing Peak Test Day ({peak_test_date}) and Peak Sample Day ({peak_sample_date}) across total tests, unique tubes, CC/IM split, rerun rate, and average TAT."
        if q_col2.button(
            f"🔄 Top 5 Rerun Tests on {selected_date}",
            use_container_width=True,
        ):
            quick_prompt = f"On {selected_date}, list and compare the top 5 tests with the highest rerun rates (showing unique samples, rerun count, rerun rate %, and average TAT)."
        if q_col3.button(
            f"⏱️ Slowest vs. Fastest Tests ({selected_date})",
            use_container_width=True,
        ):
            quick_prompt = f"Compare the 5 tests with the longest average TAT vs. the 5 tests with the shortest average TAT on {selected_date} (with at least 10 samples)."
        if q_col4.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state["lab_chat_history"] = []
            st.rerun()

        st.markdown("---")

        # Render Chat History
        chat_container = st.container(height=420)
        with chat_container:
            for msg in st.session_state["lab_chat_history"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        # User Question Input Form
        with st.form("ai_chat_form", clear_on_submit=True):
            inp_col, btn_col = st.columns([5, 1])
            user_question = inp_col.text_input(
                "Ask a comparison question...",
                placeholder=f"e.g., Compare rerun rate and TAT between GLU and TSH on {selected_date}",
                label_visibility="collapsed",
            )
            send_clicked = btn_col.form_submit_button(
                "Ask AI ✨", use_container_width=True, type="primary"
            )

        active_prompt = quick_prompt or (
            user_question.strip() if send_clicked and user_question.strip() else None
        )

        if active_prompt:
            st.session_state["lab_chat_history"].append({
                "role": "user",
                "content": active_prompt,
            })

            with chat_container:
                with st.chat_message("user"):
                    st.markdown(active_prompt)

                with st.chat_message("assistant"):
                    with st.spinner("Analyzing lab metrics and building comparison..."):
                        try:
                            dataset_context = build_ai_dataset_context(df_raw)
                            system_instruction = (
                                "You are an expert Clinical Laboratory Automation Data Analyst. "
                                "Answer questions accurately using ONLY the provided dataset statistics. "
                                "When comparing tests, dates, instruments, or sample types, present clear Markdown tables "
                                "with exact numbers, percentages, and differences/deltas. "
                                "Use 24-hour clock format for times and 'min' for TAT durations. "
                                f"Currently selected dashboard date: {selected_date}. "
                                f"Peak Test Day: {peak_test_date}. Peak Sample Day: {peak_sample_date}.\n\n"
                                f"{dataset_context}"
                            )

                            client = genai.Client(api_key=api_key)
                            # Pass recent conversation turns for follow-up context
                            recent_turns = "\n".join([
                                f"{m['role'].upper()}: {m['content']}"
                                for m in st.session_state["lab_chat_history"][-6:]
                            ])

                            response = client.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=recent_turns,
                                config=types.GenerateContentConfig(
                                    system_instruction=system_instruction,
                                    temperature=0.2,
                                ),
                            )
                            answer_text = (
                                response.text
                                or "I could not generate a response for that query."
                            )
                        except Exception as e:
                            answer_text = f"⚠️ Error querying Gemini API: `{e}`"

                        st.markdown(answer_text)
                        st.session_state["lab_chat_history"].append({
                            "role": "assistant",
                            "content": answer_text,
                        })
            st.rerun()

# =========================================================
# SIDEBAR EXCEL EXPORT GENERATOR
# =========================================================
output = io.BytesIO()
with pd.ExcelWriter(output, engine="openpyxl") as writer:
    assay_summary_excel.to_excel(
        writer, sheet_name="Assay Summary (CC vs IM)", index=False
    )
    rerun_summary_df.to_excel(
        writer, sheet_name="Rerun Rate Summary", index=False
    )
    df_per_test_tat.to_excel(
        writer, sheet_name="Test TAT Details", index=False
    )
    test_combo_freq.to_excel(
        writer, sheet_name="Test & Inst Combos", index=False
    )
    inst_combo_freq.to_excel(
        writer, sheet_name="Overall Inst Combos", index=False
    )
    daily_overview_display.to_excel(
        writer, sheet_name="Daily Volume Overview", index=False
    )
    if not rerun_raw_df.empty:
        rerun_raw_df.drop(
            columns=["Unique_Tube_ID", "Arrival_Date", "Arrival_Hour"],
            errors="ignore",
        ).to_excel(writer, sheet_name="Rerun Raw Records", index=False)
    if test_log_export is not None:
        safe_sheet = re.sub(
            r"[\\/*?:\[\]]", "_", f"TestAnalysis_{selected_test}"
        )[:31]
        test_log_export.to_excel(writer, sheet_name=safe_sheet, index=False)
    df.drop(
        columns=["Unique_Tube_ID", "Arrival_Date", "Arrival_Hour"],
        errors="ignore",
    ).to_excel(writer, sheet_name="Raw Selected Date Data", index=False)

excel_data = output.getvalue()

with export_placeholder.container():
    st.markdown("### 3. Export Report")
    st.download_button(
        label=f"📥 Download Excel ({selected_date})",
        data=excel_data,
        file_name=f"Lab_Report_{selected_date}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
        type="primary",
    )
