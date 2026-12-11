import io
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# =========================================================
# PAGE CONFIG & AUTOMATIC THEME TOGGLE
# =========================================================
st.set_page_config(
    page_title="Lab Data Analyzer",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize theme state (defaults to Dark Mode)
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True

with st.sidebar:
    st.session_state["dark_mode"] = st.toggle(
        "🌙 Dark Mode" if st.session_state["dark_mode"] else "☀️ Light Mode",
        value=st.session_state["dark_mode"],
        key="theme_toggle_widget",
    )

is_dark = st.session_state["dark_mode"]

# High-resolution transparent PNG download settings for all charts
PLOTLY_CONFIG = {
    "toImageButtonOptions": {
        "format": "png",
        "scale": 3,
    }
}

# Automatically assign UI, Table & Plotly chart colors based on Dark vs. Light mode
if is_dark:
    app_bg = "#0e1117"
    sidebar_bg = "#161b22"
    widget_bg = "#1e293b"
    widget_border = "#334155"
    text_primary = "#f8fafc"
    text_muted = "#94a3b8"
    code_bg = "#1e293b"
    code_text = "#38bdf8"
    tab_hover_text = "#f8fafc"
    tab_active_color = "#38bdf8"
    metric_bg = "rgba(14, 165, 233, 0.08)"

    # Dark Mode Table Tokens
    table_bg = "#161b22"
    table_header_bg = "#1e293b"
    table_row_hover = "#263042"
    table_border = "#334155"

    # Dark Mode Chart Settings
    chart_card_bg = "transparent"
    chart_card_border = "none"
    plotly_template = "plotly_dark"
    chart_font_color = "#f8fafc"
    chart_grid_color = "rgba(148, 163, 184, 0.15)"
else:
    app_bg = "#f1f5f9"              # Soft cool slate canvas
    sidebar_bg = "#e2e8f0"          # Distinct soft slate sidebar
    widget_bg = "#ffffff"           # Crisp white inputs, dropdowns, & uploaders
    widget_border = "#cbd5e1"
    text_primary = "#0f172a"        # Deep navy-slate ink
    text_muted = "#475569"          # Muted slate
    code_bg = "#e0f2fe"             # Soft ice-blue pill for inline `code`
    code_text = "#0369a1"           # High-contrast deep blue text
    tab_hover_text = "#0284c7"
    tab_active_color = "#0284c7"
    metric_bg = "#ffffff"           # Crisp elevated metric cards

    # Light Mode Table Tokens
    table_bg = "#ffffff"
    table_header_bg = "#e2e8f0"
    table_row_hover = "#f1f5f9"
    table_border = "#cbd5e1"

    # Light Mode Chart Settings
    chart_card_bg = "#f8fafc"
    chart_card_border = "1px solid #cbd5e1"
    plotly_template = "plotly_white"
    chart_font_color = "#0f172a"
    chart_grid_color = "#e2e8f0"


def apply_chart_theme(fig, show_legend=None):
    """Automatically adapts chart colors to active mode with transparent PNG export."""
    layout_kwargs = dict(
        template=plotly_template,
        paper_bgcolor="rgba(0,0,0,0)",  # Transparent on PNG export
        plot_bgcolor="rgba(0,0,0,0)",   # Transparent on PNG export
        font=dict(color=chart_font_color),
        title=dict(font=dict(color=chart_font_color)),
        legend=dict(
            font=dict(color=chart_font_color, size=12),
            title=dict(font=dict(color=chart_font_color)),
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    if show_legend is not None:
        layout_kwargs["showlegend"] = show_legend
    fig.update_layout(**layout_kwargs)
    fig.update_traces(
        textfont=dict(color=chart_font_color),
        selector=dict(type="bar"),
    )
    fig.update_xaxes(
        gridcolor=chart_grid_color,
        zerolinecolor=chart_grid_color,
        tickfont=dict(color=chart_font_color),
        title_font=dict(color=chart_font_color),
    )
    fig.update_yaxes(
        gridcolor=chart_grid_color,
        zerolinecolor=chart_grid_color,
        tickfont=dict(color=chart_font_color),
        title_font=dict(color=chart_font_color),
    )
    return fig


st.markdown(
    f"""
    <style>
    /* Override Streamlit Native Theme & Glide Data Grid (st.dataframe) Variables */
    :root, .stApp, div[data-testid="stDataFrame"], .dvn-scroller {{
        --background-color: {app_bg};
        --secondary-background-color: {widget_bg};
        --text-color: {text_primary};
        --font: "Source Sans Pro", sans-serif;

        /* Glide Data Grid Table Variables */
        --gdg-bg-cell: {table_bg} !important;
        --gdg-bg-cell-medium: {table_row_hover} !important;
        --gdg-bg-header: {table_header_bg} !important;
        --gdg-bg-header-has-focus: {table_header_bg} !important;
        --gdg-bg-header-hovered: {table_row_hover} !important;
        --gdg-bg-bubble: {code_bg} !important;
        --gdg-bg-bubble-selected: {code_bg} !important;
        --gdg-bg-search-result: {code_bg} !important;
        --gdg-text-dark: {text_primary} !important;
        --gdg-text-medium: {text_muted} !important;
        --gdg-text-light: {text_muted} !important;
        --gdg-text-header: {text_primary} !important;
        --gdg-text-group-header: {text_primary} !important;
        --gdg-text-bubble: {code_text} !important;
        --gdg-border-color: {table_border} !important;
        --gdg-horizontal-border-color: {table_border} !important;
        --gdg-accent-color: #0ea5e9 !important;
        --gdg-accent-light: rgba(14, 165, 233, 0.15) !important;
    }}

    /* Global App, Header & Sidebar Surfaces */
    .stApp {{
        background-color: {app_bg} !important;
        color: {text_primary} !important;
    }}
    header[data-testid="stHeader"] {{
        background-color: {app_bg} !important;
        color: {text_primary} !important;
    }}
    header[data-testid="stHeader"] * {{
        color: {text_primary} !important;
    }}
    section[data-testid="stSidebar"] {{
        background-color: {sidebar_bg} !important;
        border-right: 1px solid {widget_border};
    }}

    /* Headings & Standard Body Text */
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp p, .stApp label, .stApp li {{
        color: {text_primary};
    }}

    /* Inline Code Badges (`2026-10-05`, etc.) */
    .stApp code {{
        background-color: {code_bg} !important;
        color: {code_text} !important;
        border: 1px solid {widget_border};
        padding: 2px 6px;
        border-radius: 5px;
        font-weight: 600;
    }}

    /* Interactive DataFrames & Static Tables */
    div[data-testid="stDataFrame"] {{
        background-color: {table_bg} !important;
        border: 1px solid {table_border} !important;
        border-radius: 10px !important;
        overflow: hidden;
    }}
    div[data-testid="stDataFrame"] > div {{
        background-color: {table_bg} !important;
    }}
    /* DataFrame Toolbar (Search / Download CSV / Fullscreen icons) */
    div[data-testid="stElementToolbar"] {{
        background-color: {table_header_bg} !important;
        border: 1px solid {table_border} !important;
        border-radius: 8px;
    }}
    div[data-testid="stElementToolbar"] button,
    div[data-testid="stElementToolbar"] svg {{
        color: {text_primary} !important;
        fill: {text_primary} !important;
    }}

    /* Markdown Tables (Comparison Bot) & Static HTML Tables */
    .stApp table, div[data-testid="stTable"] table {{
        background-color: {table_bg} !important;
        color: {text_primary} !important;
        border-collapse: collapse !important;
        width: 100%;
        border-radius: 8px;
        overflow: hidden;
        border: 1px solid {table_border} !important;
    }}
    .stApp thead tr, .stApp th {{
        background-color: {table_header_bg} !important;
        color: {text_primary} !important;
        border: 1px solid {table_border} !important;
        font-weight: 700 !important;
        padding: 8px 12px !important;
    }}
    .stApp tbody tr {{
        background-color: {table_bg} !important;
    }}
    .stApp tbody tr:nth-child(even) {{
        background-color: {table_row_hover} !important;
    }}
    .stApp tbody td {{
        color: {text_primary} !important;
        border: 1px solid {table_border} !important;
        padding: 7px 12px !important;
    }}

    /* Metric Cards & Delta Badges */
    div[data-testid="stMetric"] {{
        background-color: {metric_bg};
        border: 1px solid {widget_border};
        border-left: 4px solid #0ea5e9;
        padding: 14px 18px;
        border-radius: 10px;
        box-shadow: {"none" if is_dark else "0 1px 3px rgba(15, 23, 42, 0.06)"};
    }}
    div[data-testid="stMetricLabel"] p {{
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        color: {text_muted} !important;
    }}
    div[data-testid="stMetricValue"] div {{
        color: {text_primary} !important;
    }}
    div[data-testid="stMetricDelta"] > div {{
        background-color: {"rgba(16, 185, 129, 0.18)" if is_dark else "#dcfce7"} !important;
        color: {"#34d399" if is_dark else "#15803d"} !important;
        padding: 2px 8px;
        border-radius: 999px;
        font-weight: 600;
    }}
    div[data-testid="stMetricDelta"] svg {{
        fill: currentColor !important;
    }}
    div[data-testid="stMetricDelta"]:has(svg[data-testid="stMetricDeltaIcon-Up"]) > div {{
        background-color: {"rgba(16, 185, 129, 0.18)" if is_dark else "#dcfce7"} !important;
        color: {"#34d399" if is_dark else "#15803d"} !important;
    }}
    div[data-testid="stMetricDelta"]:has(svg[data-testid="stMetricDeltaIcon-Down"]) > div {{
        background-color: {"rgba(244, 63, 94, 0.18)" if is_dark else "#fee2e2"} !important;
        color: {"#fb7185" if is_dark else "#b91c1c"} !important;
    }}

    /* Sidebar & Form Widgets */
    section[data-testid="stFileUploaderDropzone"] {{
        background-color: {widget_bg} !important;
        border: 1px dashed {widget_border} !important;
        color: {text_primary} !important;
    }}
    section[data-testid="stFileUploaderDropzone"] * {{
        color: {text_primary} !important;
    }}
    div[data-testid="stFileUploaderFile"] {{
        background-color: {widget_bg} !important;
        border: 1px solid {widget_border} !important;
        border-radius: 8px;
        padding: 6px 10px;
    }}
    div[data-testid="stFileUploaderFile"] * {{
        color: {text_primary} !important;
    }}

    /* Selectboxes & Text Inputs */
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {{
        background-color: {widget_bg} !important;
        border-color: {widget_border} !important;
        color: {text_primary} !important;
    }}
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div {{
        color: {text_primary} !important;
    }}

    /* Number Input Controls */
    div[data-testid="stNumberInput"] > div {{
        background-color: {widget_bg} !important;
        border-color: {widget_border} !important;
        color: {text_primary} !important;
    }}
    div[data-testid="stNumberInput"] input {{
        color: {text_primary} !important;
    }}

    /* Secondary & Primary Buttons */
    button[data-testid="stBaseButton-secondary"] {{
        background-color: {widget_bg} !important;
        color: {text_primary} !important;
        border: 1px solid {widget_border} !important;
    }}
    button[data-testid="stBaseButton-secondary"]:hover {{
        border-color: #0ea5e9 !important;
        color: #0284c7 !important;
    }}
    button[data-testid="stBaseButton-primary"] * {{
        color: #ffffff !important;
    }}

    /* Toggle Switch Track Visibility */
    label[data-baseweb="checkbox"] > div:first-child {{
        background-color: {"#38bdf8" if is_dark else "#94a3b8"} !important;
    }}

    /* Expanders & Chat Containers */
    details[data-testid="stExpander"] {{
        background-color: {widget_bg} !important;
        border: 1px solid {widget_border} !important;
        border-radius: 10px;
    }}
    details[data-testid="stExpander"] summary * {{
        color: {text_primary} !important;
    }}
    div[data-testid="stChatMessage"] {{
        background-color: {widget_bg} !important;
        border: 1px solid {widget_border} !important;
        border-radius: 10px;
    }}

    /* Chart Container Styling */
    div[data-testid="stPlotlyChart"] {{
        background-color: {chart_card_bg};
        border: {chart_card_border};
        border-radius: 12px;
        padding: 8px;
    }}

    .block-container {{
        padding-top: 3.5rem;
        padding-bottom: 2rem;
    }}

    /* Clean Borderless Underline Tab Bar */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 24px;
        background-color: transparent !important;
        padding: 0 4px;
        border: none !important;
        border-bottom: 1px solid {widget_border} !important;
        border-radius: 0 !important;
        flex-wrap: wrap;
    }}
    .stTabs [data-baseweb="tab"] {{
        height: 48px;
        padding: 8px 4px 12px 4px;
        background-color: transparent !important;
        border: none !important;
        border-bottom: 3px solid transparent !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        transition: all 0.2s ease;
    }}
    .stTabs [data-baseweb="tab"] p {{
        font-size: 1.02rem !important;
        font-weight: 600 !important;
        color: {text_muted} !important;
        margin: 0 !important;
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        background-color: transparent !important;
        border-bottom: 3px solid rgba(56, 189, 248, 0.5) !important;
    }}
    .stTabs [data-baseweb="tab"]:hover p {{
        color: {tab_hover_text} !important;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: transparent !important;
        border: none !important;
        border-bottom: 3px solid {tab_active_color} !important;
        box-shadow: none !important;
    }}
    .stTabs [aria-selected="true"] p {{
        color: {tab_active_color} !important;
        font-weight: 700 !important;
    }}
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {{
        display: none !important;
    }}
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


def df_to_markdown(df):
    """Convert DataFrame to Markdown table without requiring optional 'tabulate' package."""
    cols = [str(c) for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    rows = [
        "| " + " | ".join(str(val) for val in row) + " |"
        for row in df.values
    ]
    return "\n".join([header, sep] + rows)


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


# =========================================================
# OFFLINE LOCAL COMPARISON ENGINE (ZERO EXTERNAL API)
# =========================================================
def compute_date_kpis(df_sub, date_label):
    """Compute standardized KPI dictionary for a single date slice."""
    tot_rows = len(df_sub)
    uniq_tubes = int(df_sub["Unique_Tube_ID"].nunique())
    cc_n = int((df_sub["Assay_Category"] == "Clinical Chemistry (CC)").sum())
    im_n = int((df_sub["Assay_Category"] == "Immunoassay (IM)").sum())
    cc_pct_val = round(cc_n / tot_rows * 100, 1) if tot_rows else 0.0
    im_pct_val = round(im_n / tot_rows * 100, 1) if tot_rows else 0.0

    ev = df_sub.groupby(["Unique_Tube_ID", COL_TEST_NAME])[
        COL_RESULT_NUM
    ].max()
    tot_pairs = int(len(ev))
    rerun_pairs = int((ev > 1).sum())
    rerun_pct = round(rerun_pairs / tot_pairs * 100, 2) if tot_pairs else 0.0

    tat_series = (
        df_sub["ResultDateTime"] - df_sub["FirstScanDateTime"]
    ).dt.total_seconds() / 60
    avg_tat = (
        round(float(tat_series.mean()), 2) if tat_series.notna().any() else 0.0
    )

    return {
        "Date": str(date_label),
        "Total_Tests": tot_rows,
        "Unique_Tubes": uniq_tubes,
        "CC_Tests": cc_n,
        "IM_Tests": im_n,
        "CC_IM_Split": f"{cc_pct_val}% : {im_pct_val}%",
        "Rerun_Pairs": rerun_pairs,
        "Rerun_Rate_%": rerun_pct,
        "Avg_TAT_Min": avg_tat,
    }


def run_offline_comparison_bot(
    query, df_all, df_day, selected_date, peak_test_date, peak_sample_date
):
    """Parse natural-language comparison queries locally using pandas."""
    q_raw = query.strip()
    q_lower = q_raw.lower()

    valid_all = df_all.dropna(subset=["Arrival_Date"]).copy()
    all_dates_str = sorted([str(d) for d in valid_all["Arrival_Date"].unique()])

    # 1. Detect target date(s) mentioned in query
    mentioned_dates = [d for d in all_dates_str if d in q_raw]
    if "peak test" in q_lower and str(peak_test_date) not in mentioned_dates:
        mentioned_dates.append(str(peak_test_date))
    if (
        "peak sample" in q_lower or "peak tube" in q_lower
    ) and str(peak_sample_date) not in mentioned_dates:
        mentioned_dates.append(str(peak_sample_date))

    # --- MODE A: DATE-TO-DATE COMPARISON ---
    if len(mentioned_dates) >= 2 and (
        "compare" in q_lower
        or "vs" in q_lower
        or "versus" in q_lower
        or "between" in q_lower
        or "day" in q_lower
        or "date" in q_lower
    ):
        d1_str, d2_str = mentioned_dates[0], mentioned_dates[1]
        df_d1 = valid_all[valid_all["Arrival_Date"].astype(str) == d1_str]
        df_d2 = valid_all[valid_all["Arrival_Date"].astype(str) == d2_str]

        k1 = compute_date_kpis(df_d1, d1_str)
        k2 = compute_date_kpis(df_d2, d2_str)

        comp_rows = [
            {
                "Metric": "Total Test Rows",
                d1_str: f"{k1['Total_Tests']:,}",
                d2_str: f"{k2['Total_Tests']:,}",
                "Difference (D1 - D2)": f"{k1['Total_Tests'] - k2['Total_Tests']:+,}",
            },
            {
                "Metric": "Unique Sample Tubes",
                d1_str: f"{k1['Unique_Tubes']:,}",
                d2_str: f"{k2['Unique_Tubes']:,}",
                "Difference (D1 - D2)": f"{k1['Unique_Tubes'] - k2['Unique_Tubes']:+,}",
            },
            {
                "Metric": "Clinical Chemistry (CC)",
                d1_str: f"{k1['CC_Tests']:,}",
                d2_str: f"{k2['CC_Tests']:,}",
                "Difference (D1 - D2)": f"{k1['CC_Tests'] - k2['CC_Tests']:+,}",
            },
            {
                "Metric": "Immunoassay (IM)",
                d1_str: f"{k1['IM_Tests']:,}",
                d2_str: f"{k2['IM_Tests']:,}",
                "Difference (D1 - D2)": f"{k1['IM_Tests'] - k2['IM_Tests']:+,}",
            },
            {
                "Metric": "CC : IM Split (%)",
                d1_str: k1["CC_IM_Split"],
                d2_str: k2["CC_IM_Split"],
                "Difference (D1 - D2)": "—",
            },
            {
                "Metric": "Rerun Sample-Test Pairs",
                d1_str: f"{k1['Rerun_Pairs']:,}",
                d2_str: f"{k2['Rerun_Pairs']:,}",
                "Difference (D1 - D2)": f"{k1['Rerun_Pairs'] - k2['Rerun_Pairs']:+,}",
            },
            {
                "Metric": "Overall Rerun Rate (%)",
                d1_str: f"{k1['Rerun_Rate_%']:.2f}%",
                d2_str: f"{k2['Rerun_Rate_%']:.2f}%",
                "Difference (D1 - D2)": f"{k1['Rerun_Rate_%'] - k2['Rerun_Rate_%']:+.2f}%",
            },
            {
                "Metric": "Avg Scan-to-Result TAT (min)",
                d1_str: f"{k1['Avg_TAT_Min']:.2f} min",
                d2_str: f"{k2['Avg_TAT_Min']:.2f} min",
                "Difference (D1 - D2)": f"{k1['Avg_TAT_Min'] - k2['Avg_TAT_Min']:+.2f} min",
            },
        ]
        comp_df = pd.DataFrame(comp_rows)
        return (
            f"### 📅 Date Comparison: `{d1_str}` vs. `{d2_str}`\n"
            + df_to_markdown(comp_df)
        )

    # Determine active date slice for test/instrument queries
    active_date_str = (
        mentioned_dates[0] if len(mentioned_dates) == 1 else str(selected_date)
    )
    df_scope = (
        valid_all[valid_all["Arrival_Date"].astype(str) == active_date_str].copy()
        if len(mentioned_dates) == 1
        else df_day.copy()
    )
    df_scope["TAT_Scan_to_Result"] = (
        df_scope["ResultDateTime"] - df_scope["FirstScanDateTime"]
    ).dt.total_seconds() / 60

    # --- MODE B: TEST-TO-TEST COMPARISON ---
    available_tests = sorted(
        df_scope[COL_TEST_NAME].dropna().astype(str).unique().tolist(),
        key=len,
        reverse=True,
    )
    matched_tests = []
    q_padded = f" {re.sub(r'[^a-zA-Z0-9_+\\-]', ' ', q_lower)} "
    for t in available_tests:
        t_clean = re.sub(r"[^a-zA-Z0-9_+\-]", " ", t.lower()).strip()
        if t_clean and f" {t_clean} " in q_padded and t not in matched_tests:
            matched_tests.append(t)

    if matched_tests:
        test_rows = []
        for t_name in matched_tests:
            sub = df_scope[df_scope[COL_TEST_NAME].astype(str) == t_name]
            if sub.empty:
                continue
            uniq_ev = sub.groupby("Unique_Tube_ID")[COL_RESULT_NUM].max()
            n_samples = int(len(uniq_ev))
            n_reruns = int((uniq_ev > 1).sum())
            rerun_rt = round(n_reruns / n_samples * 100, 2) if n_samples else 0.0
            avg_tat = (
                round(float(sub["TAT_Scan_to_Result"].mean()), 2)
                if sub["TAT_Scan_to_Result"].notna().any()
                else 0.0
            )
            cat_label = sub["Assay_Category"].iloc[0]
            earliest_t = format_time_24h(sub["FirstScanDateTime"].min())
            latest_t = format_time_24h(sub["FirstScanDateTime"].max())
            peak_hr = int(sub["FirstScanDateTime"].dt.hour.mode().iloc[0])

            test_rows.append({
                "Test Name": t_name,
                "Category": "CC" if "CC" in cat_label else "IM",
                "Unique Samples": n_samples,
                "Rerun Samples": n_reruns,
                "Rerun Rate (%)": f"{rerun_rt:.2f}%",
                "Avg TAT (min)": f"{avg_tat:.2f} min",
                "Earliest Scan (24h)": earliest_t,
                "Peak Slot (24h)": format_hour_window_24h(peak_hr),
                "Latest Scan (24h)": latest_t,
                "_raw_samples": n_samples,
                "_raw_rerun": rerun_rt,
                "_raw_tat": avg_tat,
            })

        if test_rows:
            res_df = pd.DataFrame(test_rows)
            display_cols = [
                "Test Name",
                "Category",
                "Unique Samples",
                "Rerun Samples",
                "Rerun Rate (%)",
                "Avg TAT (min)",
                "Earliest Scan (24h)",
                "Peak Slot (24h)",
                "Latest Scan (24h)",
            ]
            msg = f"### 🧪 Test Comparison on `{active_date_str}`\n" + df_to_markdown(
                res_df[display_cols]
            )

            if len(test_rows) == 2:
                t1, t2 = test_rows[0], test_rows[1]
                diff_samples = t1["_raw_samples"] - t2["_raw_samples"]
                diff_rerun = t1["_raw_rerun"] - t2["_raw_rerun"]
                diff_tat = t1["_raw_tat"] - t2["_raw_tat"]
                msg += (
                    f"\n\n**Direct Delta (`{t1['Test Name']}` vs. `{t2['Test Name']}`):** "
                    f"Volume: `{diff_samples:+,}` samples | "
                    f"Rerun Rate: `{diff_rerun:+.2f}%` | "
                    f"Avg TAT: `{diff_tat:+.2f} min`"
                )
            return msg

    # --- MODE C: TOP / RANKING QUERIES (RERUN, TAT, VOLUME, INSTRUMENT, SAMPLE TYPE) ---
    top_n_match = re.search(r"\btop\s+(\d+)\b", q_lower)
    top_n = int(top_n_match.group(1)) if top_n_match else 5
    top_n = min(max(top_n, 1), 25)

    if "rerun" in q_lower:
        ev = df_scope.groupby(
            [COL_TEST_NAME, "Assay_Category", "Unique_Tube_ID"], as_index=False
        )[COL_RESULT_NUM].max()
        ev["Is_Rerun"] = ev[COL_RESULT_NUM] > 1
        r_sum = (
            ev.groupby([COL_TEST_NAME, "Assay_Category"], as_index=False)
            .agg(
                Unique_Samples=("Unique_Tube_ID", "count"),
                Rerun_Samples=("Is_Rerun", "sum"),
            )
            .rename(columns={COL_TEST_NAME: "Test Name"})
        )
        r_sum["Rerun Rate (%)"] = (
            r_sum["Rerun_Samples"] / r_sum["Unique_Samples"] * 100
        ).round(2)
        r_sum = r_sum.sort_values(
            by=["Rerun Rate (%)", "Rerun_Samples"], ascending=[False, False]
        ).head(top_n)
        return (
            f"### 🔄 Top {top_n} Assays by Rerun Rate on `{active_date_str}`\n"
            + df_to_markdown(r_sum)
        )

    if (
        "tat" in q_lower
        or "slow" in q_lower
        or "fast" in q_lower
        or "duration" in q_lower
    ):
        tat_sum = (
            df_scope.groupby([COL_TEST_NAME, "Assay_Category"], as_index=False)[
                "TAT_Scan_to_Result"
            ]
            .agg(Sample_Count="count", Avg_TAT_Min="mean")
            .round(2)
            .rename(columns={COL_TEST_NAME: "Test Name"})
        )
        if "fast" in q_lower or "shortest" in q_lower:
            tat_sum = (
                tat_sum[tat_sum["Sample_Count"] >= 5]
                .sort_values("Avg_TAT_Min", ascending=True)
                .head(top_n)
            )
            title = f"⚡ Top {top_n} Fastest Assays (Min. 5 samples) on `{active_date_str}`"
        else:
            tat_sum = tat_sum.sort_values("Avg_TAT_Min", ascending=False).head(
                top_n
            )
            title = f"⏱️ Top {top_n} Longest TAT Assays on `{active_date_str}`"
        return f"### {title}\n" + df_to_markdown(tat_sum)

    if "instrument" in q_lower or "analyzer" in q_lower:
        inst_sum = (
            df_scope.groupby(COL_INSTRUMENT, as_index=False)
            .agg(
                Unique_Tubes=("Unique_Tube_ID", "nunique"),
                Total_Tests=(COL_TEST_NAME, "count"),
            )
            .sort_values("Unique_Tubes", ascending=False)
        )
        return (
            f"### ⚙️ Instrument Workload Comparison on `{active_date_str}`\n"
            + df_to_markdown(inst_sum)
        )

    if "sample type" in q_lower or "material" in q_lower:
        mat_sum = (
            df_scope.groupby(COL_MATERIAL, as_index=False)
            .agg(
                Unique_Tubes=("Unique_Tube_ID", "nunique"),
                Total_Tests=(COL_TEST_NAME, "count"),
            )
            .sort_values("Unique_Tubes", ascending=False)
        )
        return (
            f"### 🩸 Sample Type Comparison on `{active_date_str}`\n"
            + df_to_markdown(mat_sum)
        )

    if "volume" in q_lower or "test" in q_lower:
        vol_sum = (
            df_scope.groupby([COL_TEST_NAME, "Assay_Category"], as_index=False)
            .agg(
                Unique_Samples=("Unique_Tube_ID", "nunique"),
                Total_Test_Rows=(COL_TEST_NAME, "count"),
            )
            .sort_values("Unique_Samples", ascending=False)
            .head(top_n)
        )
        return (
            f"### 📊 Top {top_n} Tests by Volume on `{active_date_str}`\n"
            + df_to_markdown(vol_sum)
        )

    # --- FALLBACK HELP PROMPT ---
    sample_tests = (
        available_tests[:3] if len(available_tests) >= 3 else available_tests
    )
    t_example = (
        f"Compare {sample_tests[0]} vs {sample_tests[1]}"
        if len(sample_tests) >= 2
        else "Compare GLU vs TSH"
    )
    d_example = (
        f"Compare {all_dates_str[0]} vs {all_dates_str[-1]}"
        if len(all_dates_str) >= 2
        else "Compare Peak Test Day vs Peak Sample Day"
    )
    return (
        "I didn't recognize a specific test name or date pair in that question. Try asking:\n"
        f"- **Compare two tests:** `{t_example}`\n"
        f"- **Compare two dates:** `{d_example}`\n"
        "- **Rankings:** `Top 5 rerun tests`, `Top 5 slowest TAT tests`, `Compare instruments`, or `Compare sample types`"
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
        "Upload your raw lab automation export in the left sidebar to inspect daily volumes, **test rerun rates**, CC/IM assay ratios, TAT performance, instrument workloads, and **instant offline comparisons**."
    )
    st.info(
        "👈 **Get Started:** Drag and drop your `.xlsx`, `.csv`, or `.txt` file into the sidebar uploader."
    )

    with st.expander("ℹ️ Supported Columns & Logic Reference"):
        st.markdown(f"""
- **Core Identifiers:** `{COL_SAMPLE_ID}`, `{COL_TEST_NAME}`, `{COL_MATERIAL}`, `{COL_ACN}`, `{COL_INSTRUMENT}`
- **Rerun Tracking:** `{COL_RESULT_NUM}` (`1` = initial run, `> 1` = rerun). Rerun rates are calculated at the unique sample-test level (`Unique_Tube_ID` + `{COL_TEST_NAME}`).
- **Timestamps:** `{COL_REG_DATE}` / `{COL_FIRST_SCAN_DATE}` / `{COL_RESULT_DATE}` / `{COL_VAL_DATE}` + corresponding Time columns.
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

# --- INSTRUMENT USAGE + TESTS BEHIND EACH INSTRUMENT ---
df_inst_clean = df.copy()
df_inst_clean["Inst_Clean"] = (
    df_inst_clean[COL_INSTRUMENT].fillna("Unassigned").astype(str)
)

tube_inst_map = sample_level_df[["Unique_Tube_ID", "Instruments_Used"]]
df_with_inst_combo = df_inst_clean.merge(
    tube_inst_map, on="Unique_Tube_ID", how="left"
)

inst_test_breakdown = (
    df_with_inst_combo.groupby(["Instruments_Used", COL_TEST_NAME])
    .size()
    .reset_index(name="Test_Runs")
    .sort_values(
        by=["Instruments_Used", "Test_Runs"], ascending=[True, False]
    )
)

inst_summary_records = []
for inst_combo_val, cnt_samples in (
    sample_level_df["Instruments_Used"].value_counts().items()
):
    sub_tests = inst_test_breakdown[
        inst_test_breakdown["Instruments_Used"] == inst_combo_val
    ]
    total_runs_on_inst = int(sub_tests["Test_Runs"].sum())
    distinct_tests_cnt = int(len(sub_tests))
    all_tests_str = ", ".join(
        f"{r[COL_TEST_NAME]} ({int(r['Test_Runs'])})"
        for _, r in sub_tests.iterrows()
    )
    top_tests_hover = ", ".join(
        f"{r[COL_TEST_NAME]} ({int(r['Test_Runs'])})"
        for _, r in sub_tests.head(8).iterrows()
    )
    if len(sub_tests) > 8:
        top_tests_hover += f" + {len(sub_tests) - 8} more"

    inst_summary_records.append({
        "Instrument Combination": inst_combo_val,
        "Sample Count": int(cnt_samples),
        "Total Test Runs": total_runs_on_inst,
        "Distinct Assays": distinct_tests_cnt,
        "Tests Performed (Count)": all_tests_str,
        "Top_Tests_Hover": top_tests_hover,
    })

inst_combo_freq = pd.DataFrame(inst_summary_records)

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
# TABBED WORKSPACE (7 DEDICATED TABS)
# =========================================================
(
    tab_overview,
    tab_reruns,
    tab_test_specific,
    tab_test_combos,
    tab_instruments,
    tab_hourly,
    tab_chatbot,
) = st.tabs([
    "🧬 Assay & Volume Overview",
    "🔄 Rerun Rate Analysis",
    "🧪 Test Specific Analysis",
    "🧩 Test Combinations",
    "⚙️ Instrument Selection",
    "📈 Hourly Arrival Pattern",
    "💬 Instant Comparison Bot",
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
            template=plotly_template,
        )
        fig_assay.update_traces(
            textposition="inside", textinfo="percent+label+value"
        )
        fig_assay.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        apply_chart_theme(fig_assay)
        st.plotly_chart(
            fig_assay, use_container_width=True, theme=None, config=PLOTLY_CONFIG
        )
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
            template=plotly_template,
        )
        fig_mat.update_traces(textposition="inside", textinfo="percent+label")
        fig_mat.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        apply_chart_theme(fig_mat)
        st.plotly_chart(
            fig_mat, use_container_width=True, theme=None, config=PLOTLY_CONFIG
        )
        with st.expander("View Sample Material Data Table"):
            st.dataframe(
                sample_type_freq, use_container_width=True, hide_index=True
            )

    with col2:
        st.subheader("⏱️ Top Tests by Volume, Assay Type & Avg TAT")
        top_tat = df_per_test_tat.head(15).iloc[::-1]
        max_tat_cnt = (
            int(top_tat["Total Count"].max()) if not top_tat.empty else 1
        )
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
            template=plotly_template,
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
        apply_chart_theme(fig_tat)
        st.plotly_chart(
            fig_tat, use_container_width=True, theme=None, config=PLOTLY_CONFIG
        )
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
                template=plotly_template,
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
            apply_chart_theme(fig_rerun)
            st.plotly_chart(
                fig_rerun, use_container_width=True, theme=None, config=PLOTLY_CONFIG
            )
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
                    template=plotly_template,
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
                apply_chart_theme(fig_test_hr)
                st.plotly_chart(
                    fig_test_hr, use_container_width=True, theme=None, config=PLOTLY_CONFIG
                )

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
                    template=plotly_template,
                )
                fig_test_scatter.update_xaxes(tickformat="%H:%M")
                fig_test_scatter.update_traces(
                    marker=dict(size=9, opacity=0.75)
                )
                fig_test_scatter.update_layout(
                    margin=dict(l=10, r=10, t=50, b=10)
                )
                apply_chart_theme(fig_test_scatter, show_legend=False)
                st.plotly_chart(
                    fig_test_scatter, use_container_width=True, theme=None, config=PLOTLY_CONFIG
                )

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
# TAB 4: TEST COMBINATIONS (DEDICATED TAB WITH COLOR CODING)
# ---------------------------------------------------------
with tab_test_combos:
    st.subheader(f"🧩 Test Combinations & Routing ({selected_date})")

    unique_inst_combos = (
        test_combo_freq["Instrument Combination"].unique().tolist()
    )
    badge_text = "#f8fafc" if is_dark else "#0f172a"
    inst_palette = [
        ("#0284c7", "rgba(2, 132, 199, 0.22)", badge_text),    # Sky Blue
        ("#0d9488", "rgba(13, 148, 136, 0.22)", badge_text),  # Teal
        ("#f97316", "rgba(249, 115, 22, 0.22)", badge_text),  # Orange
        ("#8b5cf6", "rgba(139, 92, 246, 0.22)", badge_text),  # Violet
        ("#ec4899", "rgba(236, 72, 153, 0.22)", badge_text),  # Pink
        ("#eab308", "rgba(234, 179, 8, 0.22)", badge_text),   # Amber
        ("#10b981", "rgba(16, 185, 129, 0.22)", badge_text),  # Emerald
        ("#6366f1", "rgba(99, 102, 241, 0.22)", badge_text),  # Indigo
    ]
    chart_color_map = {
        inst: inst_palette[i % len(inst_palette)][0]
        for i, inst in enumerate(unique_inst_combos)
    }
    table_style_map = {
        inst: (
            inst_palette[i % len(inst_palette)][1],
            inst_palette[i % len(inst_palette)][2],
        )
        for i, inst in enumerate(unique_inst_combos)
    }

    tc_kpi1, tc_kpi2, tc_kpi3 = st.columns(3)
    top_test_combo_row = (
        test_combo_freq.iloc[0] if not test_combo_freq.empty else None
    )
    distinct_test_combos = int(
        sample_level_df["Test_Combination"].nunique()
    )

    tc_kpi1.metric(
        "🏆 Top Test Combination",
        top_test_combo_row["Test Combination"]
        if top_test_combo_row is not None
        else "N/A",
        f"{top_test_combo_row['Frequency']:,} samples ({top_test_combo_row['Instrument Combination']})"
        if top_test_combo_row is not None
        else "",
    )
    tc_kpi2.metric(
        "🔢 Distinct Test Combinations",
        f"{distinct_test_combos:,}",
        f"Across {len(sample_level_df):,} unique tubes",
    )
    tc_kpi3.metric(
        "📊 Top Combo Share of Tubes",
        f"{(top_test_combo_row['Frequency'] / len(sample_level_df) * 100):.1f}%"
        if (top_test_combo_row is not None and len(sample_level_df) > 0)
        else "0.0%",
        "Single largest test panel",
    )

    st.markdown("---")

    combo_c1, combo_c2 = st.columns([1.2, 1.05], gap="large")
    with combo_c1:
        st.markdown("#### Top 15 Test Combinations by Sample Count")
        top_combos = test_combo_freq.head(15).iloc[::-1]
        fig_combos = px.bar(
            top_combos,
            x="Frequency",
            y="Test Combination",
            color="Instrument Combination",
            color_discrete_map=chart_color_map,
            orientation="h",
            text="Frequency",
            labels={"Frequency": "Sample Count", "Test Combination": ""},
            height=480,
            template=plotly_template,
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
        apply_chart_theme(fig_combos)
        st.plotly_chart(
            fig_combos, use_container_width=True, theme=None, config=PLOTLY_CONFIG
        )

    with combo_c2:
        st.markdown("#### Complete Test Combination Table")

        def style_instrument_col(val):
            bg_color, txt_color = table_style_map.get(
                val, ("rgba(148, 163, 184, 0.2)", badge_text)
            )
            return f"background-color: {bg_color}; color: {txt_color}; font-weight: 700;"

        styled_test_combo_df = test_combo_freq.style.map(
            style_instrument_col, subset=["Instrument Combination"]
        )

        st.dataframe(
            styled_test_combo_df,
            use_container_width=True,
            hide_index=True,
            height=480,
            column_config={
                "Frequency": st.column_config.NumberColumn(
                    "Sample Count", format="%d"
                ),
            },
        )

# ---------------------------------------------------------
# TAB 5: INSTRUMENT SELECTION & WORKLOAD (DEDICATED TAB)
# ---------------------------------------------------------
with tab_instruments:
    st.subheader(
        f"⚙️ Instrument Selection, Workload & Assays ({selected_date})"
    )

    if not inst_combo_freq.empty:
        top_by_samples = inst_combo_freq.sort_values(
            "Sample Count", ascending=False
        ).iloc[0]
        top_by_tests = inst_combo_freq.sort_values(
            "Total Test Runs", ascending=False
        ).iloc[0]
        most_diverse_inst = inst_combo_freq.sort_values(
            "Distinct Assays", ascending=False
        ).iloc[0]

        w_kpi1, w_kpi2, w_kpi3, w_kpi4 = st.columns(4)
        w_kpi1.metric(
            "🏆 Highest Sample Workload",
            top_by_samples["Instrument Combination"],
            f"{top_by_samples['Sample Count']:,} samples ({top_by_samples['Total Test Runs']:,} tests)",
        )
        w_kpi2.metric(
            "⚡ Highest Test Run Workload",
            top_by_tests["Instrument Combination"],
            f"{top_by_tests['Total Test Runs']:,} test runs ({top_by_tests['Distinct Assays']} assays)",
        )
        w_kpi3.metric(
            "🧬 Broadest Assay Menu",
            most_diverse_inst["Instrument Combination"],
            f"{most_diverse_inst['Distinct Assays']} distinct assays",
        )
        w_kpi4.metric(
            "⚙️ Active Instrument Paths",
            f"{len(inst_combo_freq):,}",
            f"{total_tests:,} total runs across {len(sample_level_df):,} tubes",
        )
        st.markdown("---")

    inst_left, inst_right = st.columns([1.15, 1], gap="large")

    with inst_left:
        top_inst = inst_combo_freq.head(12).iloc[::-1]
        max_inst_cnt = (
            int(top_inst["Sample Count"].max()) if not top_inst.empty else 1
        )
        fig_inst = px.bar(
            top_inst,
            x="Sample Count",
            y="Instrument Combination",
            orientation="h",
            text=top_inst.apply(
                lambda r: f"{r['Sample Count']:,} samples | {r['Total Test Runs']:,} tests",
                axis=1,
            ),
            color="Sample Count",
            color_continuous_scale="Teal",
            custom_data=[
                "Total Test Runs",
                "Distinct Assays",
                "Top_Tests_Hover",
            ],
            labels={"Instrument Combination": ""},
            height=410,
            template=plotly_template,
        )
        fig_inst.update_traces(
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "<b>Instrument(s):</b> %{y}<br>"
                "<b>Samples:</b> %{x:,}<br>"
                "<b>Total Test Runs:</b> %{customdata[0]:,} (%{customdata[1]} assays)<br>"
                "<b>Top Tests:</b> %{customdata[2]}<extra></extra>"
            ),
        )
        fig_inst.update_xaxes(range=[0, max(max_inst_cnt * 1.38, 2)])
        fig_inst.update_layout(
            title="Samples & Test Runs by Instrument",
            coloraxis_showscale=False,
            margin=dict(l=10, r=20, t=40, b=10),
        )
        apply_chart_theme(fig_inst)
        st.plotly_chart(
            fig_inst, use_container_width=True, theme=None, config=PLOTLY_CONFIG
        )

    with inst_right:
        if not inst_combo_freq.empty:
            selected_inst_combo = st.selectbox(
                "🔍 Select Instrument to View Exact Tests Performed:",
                options=inst_combo_freq["Instrument Combination"].tolist(),
                index=0,
                key="inst_drilldown_select",
            )
            sel_inst_row = inst_combo_freq[
                inst_combo_freq["Instrument Combination"]
                == selected_inst_combo
            ].iloc[0]
            st.caption(
                f"**{selected_inst_combo}** processed **{sel_inst_row['Sample Count']:,} samples** "
                f"and **{sel_inst_row['Total Test Runs']:,} total test runs** across **{sel_inst_row['Distinct Assays']} distinct assays**:"
            )

            inst_specific_tests = (
                inst_test_breakdown[
                    inst_test_breakdown["Instruments_Used"]
                    == selected_inst_combo
                ]
                .copy()
                .rename(
                    columns={
                        COL_TEST_NAME: "Test Name",
                        "Test_Runs": "Test Runs",
                    }
                )
            )
            tot_runs_sel = int(inst_specific_tests["Test Runs"].sum())
            inst_specific_tests["Share (%)"] = (
                (inst_specific_tests["Test Runs"] / tot_runs_sel * 100).round(2)
                if tot_runs_sel > 0
                else 0.0
            )
            st.dataframe(
                inst_specific_tests[["Test Name", "Test Runs", "Share (%)"]],
                use_container_width=True,
                hide_index=True,
                height=345,
                column_config={
                    "Test Runs": st.column_config.NumberColumn(
                        "Test Runs", format="%d"
                    ),
                    "Share (%)": st.column_config.ProgressColumn(
                        "Share of Instrument (%)",
                        format="%.1f%%",
                        min_value=0,
                        max_value=100,
                    ),
                },
            )

# ---------------------------------------------------------
# TAB 6: HOURLY ARRIVAL PATTERN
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
        template=plotly_template,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        ),
        margin=dict(l=10, r=10, t=30, b=10),
        height=430,
    )
    apply_chart_theme(fig_hourly)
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

    st.plotly_chart(
        fig_hourly, use_container_width=True, theme=None, config=PLOTLY_CONFIG
    )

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
        template=plotly_template,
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
    apply_chart_theme(fig_hourly_mat)
    fig_hourly_mat.update_xaxes(
        title_text="Time of Day (24h Clock)",
        tickmode="array",
        tickvals=tick_2h,
        tickangle=0,
    )
    fig_hourly_mat.update_yaxes(title_text="Number of Tubes")

    st.plotly_chart(
        fig_hourly_mat, use_container_width=True, theme=None, config=PLOTLY_CONFIG
    )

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
# TAB 7: OFFLINE INSTANT COMPARISON BOT (NO API KEY NEEDED)
# ---------------------------------------------------------
with tab_chatbot:
    st.subheader("💬 Offline Lab Data Comparison Bot")
    st.caption(
        f"100% local & offline — compares tests, dates, rerun rates, TATs, and instruments directly in Python. Active date: **{selected_date}**."
    )

    if "offline_chat_history" not in st.session_state:
        st.session_state["offline_chat_history"] = [
            {
                "role": "assistant",
                "content": (
                    f"Ready! All calculations run **100% locally** on your uploaded file ({len(sorted_dates)} dates). "
                    "Use the quick buttons below or type any comparison query (e.g., `Compare GLU vs TSH` or `Compare 2026-10-05 vs 2026-10-06`)."
                ),
            }
        ]

    avail_tests_chat = sorted(
        df[COL_TEST_NAME].dropna().astype(str).unique().tolist()
    )
    picker_c1, picker_c2, picker_c3 = st.columns([1.2, 1.2, 1])
    with picker_c1:
        comp_test_a = st.selectbox(
            "Quick Test A:",
            avail_tests_chat,
            index=0 if avail_tests_chat else None,
            key="comp_test_a",
        )
    with picker_c2:
        comp_test_b = st.selectbox(
            "Quick Test B:",
            avail_tests_chat,
            index=1 if len(avail_tests_chat) > 1 else 0,
            key="comp_test_b",
        )
    with picker_c3:
        st.markdown("<br>", unsafe_allow_html=True)
        compare_selected_btn = st.button(
            "⚖️ Compare Selected Tests",
            use_container_width=True,
            type="primary",
        )

    q_col1, q_col2, q_col3, q_col4 = st.columns([1.3, 1.3, 1.3, 0.6])
    quick_prompt = None
    if compare_selected_btn and comp_test_a and comp_test_b:
        quick_prompt = (
            f"Compare {comp_test_a} vs {comp_test_b} on {selected_date}"
        )
    if q_col1.button(
        "📅 Compare Peak Test vs. Peak Sample Day",
        use_container_width=True,
    ):
        quick_prompt = (
            f"Compare {peak_test_date} vs {peak_sample_date}"
            if peak_test_date != peak_sample_date
            else f"Compare {sorted_dates[0]} vs {sorted_dates[-1]}"
        )
    if q_col2.button(
        f"🔄 Top 5 Rerun Tests ({selected_date})",
        use_container_width=True,
    ):
        quick_prompt = f"Top 5 rerun tests on {selected_date}"
    if q_col3.button(
        f"⏱️ Top 5 Slowest TAT Tests ({selected_date})",
        use_container_width=True,
    ):
        quick_prompt = f"Top 5 slowest TAT tests on {selected_date}"
    if q_col4.button("🗑️ Clear", use_container_width=True):
        st.session_state["offline_chat_history"] = []
        st.rerun()

    st.markdown("---")

    chat_container = st.container(height=400)
    with chat_container:
        for msg in st.session_state["offline_chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    with st.form("offline_chat_form", clear_on_submit=True):
        inp_col, btn_col = st.columns([5, 1])
        user_question = inp_col.text_input(
            "Type a comparison query...",
            placeholder=f"e.g., Compare GLU vs CREA or Compare {sorted_dates[0]} vs {sorted_dates[-1]}",
            label_visibility="collapsed",
        )
        send_clicked = btn_col.form_submit_button(
            "Compare ⚡", use_container_width=True, type="primary"
        )

    active_prompt = quick_prompt or (
        user_question.strip()
        if send_clicked and user_question.strip()
        else None
    )

    if active_prompt:
        st.session_state["offline_chat_history"].append({
            "role": "user",
            "content": active_prompt,
        })
        reply = run_offline_comparison_bot(
            active_prompt,
            df_raw,
            df,
            selected_date,
            peak_test_date,
            peak_sample_date,
        )
        st.session_state["offline_chat_history"].append({
            "role": "assistant",
            "content": reply,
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
    inst_combo_freq.drop(columns=["Top_Tests_Hover"], errors="ignore").to_excel(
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
