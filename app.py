import html
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="POS Intelligence Dashboard",
    page_icon="📊",
    layout="wide"
)

PROJECT_ROOT = Path(__file__).resolve().parent

DATABASE_FILE = PROJECT_ROOT / "ptsp_intelligence.db"
SEGMENTS_FILE = PROJECT_ROOT / "data" / "processed" / "terminal_segments.csv"

DATABASE_FILE_ID = "1Wy0ZjqaX0kcqTgJwYJKPehSkCYcNbRkG"

if not DATABASE_FILE.exists():
    import gdown

    with st.spinner("Downloading dashboard database. Please wait..."):
        gdown.download(
            id=DATABASE_FILE_ID,
            output=str(DATABASE_FILE),
            quiet=False
        )
# Colour system (taken from the Payal-style variant)
CARD = "#131318"
TEXT = "#F1F5F9"
MUTED = "#8B8FA3"
BLUE = "#3B8BFF"
PALETTE = ["#D946EF", "#A855F7", "#6366F1", "#2DD4BF", "#38BDF8", "#F59E0B"]

SEGMENT_COLORS = {
    "High-Performing": "#22C55E",
    "Lower-Volume": "#3B8BFF",
    "Success-Rate Watchlist": "#F59E0B",
    "Inactive": "#64748B",
}


# --------------------------------------------------
# 2. DASHBOARD PRESENTATION
# --------------------------------------------------

st.markdown(
    """
    <style>
        /* ---- Blue canvas with a framed near-black dashboard ---- */
        .stApp {
            background:
                radial-gradient(900px 600px at 15% 0%, rgba(59,130,246,0.55), transparent 60%),
                linear-gradient(135deg, #0A1A5C 0%, #1D4ED8 55%, #7FB2F5 100%);
            background-attachment: fixed;
        }

        header[data-testid="stHeader"] { background: transparent; }

        .block-container {
            max-width: 1400px;
            margin-top: 1rem;
            margin-bottom: 1.5rem;
            padding: 1.4rem 1.6rem 2.2rem 1.6rem;
            background: #08080C;
            border: 5px solid rgba(147,180,240,0.55);
            border-radius: 34px;
            box-shadow: 0 30px 80px rgba(0,0,0,0.45);
        }

        h1, h2, h3, h4, p, label, span, div {
            font-family: "Inter", "Segoe UI", Arial, sans-serif;
        }

        h2, h3 {
            font-size: 1.3rem !important;
            font-weight: 700 !important;
            letter-spacing: -0.015em;
            color: #F1F5F9 !important;
            padding-top: 0.35rem;
            padding-bottom: 0.5rem;
        }

        hr {
            margin-top: 1.6rem;
            margin-bottom: 1.6rem;
            border-color: rgba(255,255,255,0.07);
        }

        /* ---- Sidebar ---- */
        [data-testid="stSidebar"] {
            background: #0B0B10;
            border-right: 1px solid rgba(255,255,255,0.06);
        }
        [data-testid="stSidebar"] * { color: #CBD5E1; }

        /* ---- Banner ---- */
        .banner {
            position: relative; overflow: hidden;
            border-radius: 26px; padding: 26px 30px; margin-bottom: 1.6rem;
            display: flex; justify-content: space-between; align-items: center;
            gap: 16px; flex-wrap: wrap;
            background:
                radial-gradient(520px 240px at 60% 30%, rgba(255,255,255,0.28), transparent 62%),
                repeating-radial-gradient(ellipse at 38% 150%,
                    rgba(255,255,255,0.10) 0 2px, transparent 2px 24px),
                linear-gradient(120deg, #1D4ED8 0%, #2F6FE4 42%, #5B9DF5 72%, #2B4FC2 100%);
            box-shadow: inset 0 0 0 1px rgba(255,255,255,0.12);
        }
        .banner-title {
            font-size: 2.2rem; font-weight: 800; color: #fff;
            letter-spacing: -0.03em; line-height: 1.15;
        }
        .banner-sub { color: rgba(255,255,255,0.75); font-size: 1rem; margin-top: 4px; }
        .chip {
            background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.22);
            color: #fff; border-radius: 999px; padding: 9px 18px; font-size: 0.88rem;
            font-weight: 600; backdrop-filter: blur(8px);
        }

        /* ---- Dark cards (charts / tables) ---- */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #131318;
            border: 1px solid rgba(255,255,255,0.05) !important;
            border-radius: 24px !important;
            padding: 0.7rem 0.9rem;
        }

        /* ---- KPI cards ---- */
        .kpi {
            width: 100%; min-height: 138px; box-sizing: border-box;
            padding: 18px 20px; margin-bottom: 1rem;
            border-radius: 20px; position: relative; overflow: hidden;
            background:
                radial-gradient(260px 120px at 100% 0%, var(--accent-soft), transparent 70%),
                #131318;
            border: 1px solid rgba(255,255,255,0.06);
            box-shadow: 0 10px 28px rgba(0,0,0,0.35);
        }
        .kpi::before {
            content: ""; position: absolute; left: 0; top: 18px; bottom: 18px; width: 4px;
            border-radius: 0 4px 4px 0; background: var(--accent);
        }
        .kpi-label { font-size: 0.86rem; font-weight: 600; color: #8B8FA3; }
        .kpi-value { font-size: 2rem; font-weight: 800; color: #F8FAFC;
                     line-height: 1.25; margin-top: 8px; letter-spacing: -0.02em; }
        .kpi-exact { font-size: 0.76rem; color: #8B8FA3; margin-top: 8px; }

        /* ---- Tables ---- */
        .glass-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
        .glass-table th {
            text-align: left; color: #8B8FA3; font-weight: 600; font-size: 0.74rem;
            padding: 10px 12px; border-bottom: 1px solid rgba(255,255,255,0.09);
            text-transform: uppercase; letter-spacing: 0.05em; white-space: nowrap;
        }
        .glass-table td {
            padding: 11px 12px; color: #E5E7EB;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }
        .glass-table tr:hover td { background: rgba(255,255,255,0.03); }
        .glass-table .num { text-align: right; font-variant-numeric: tabular-nums; }
        .table-wrap { overflow-x: auto; }
        .pill {
            display: inline-block; padding: 2px 11px; border-radius: 99px;
            font-size: 0.72rem; font-weight: 700; border: 1px solid; white-space: nowrap;
        }
        .up { color: #22C55E; } .mid { color: #F59E0B; } .down { color: #F87171; }

        /* ---- Controls ---- */
        .stButton > button {
            border: none; border-radius: 14px; color: #fff; font-weight: 600;
            background: linear-gradient(180deg, #4F7DF3 0%, #2F5BE0 100%);
            box-shadow: 0 8px 22px rgba(47,91,224,0.35);
        }
        .stButton > button:hover { filter: brightness(1.1); color: #fff; border: none; }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# 3. DATABASE CONNECTION AND DATA LOADING
# --------------------------------------------------

@st.cache_data
def load_terminal_segments(file_path, modified_time):
    segments = pd.read_csv(file_path)
    return segments[["terminal_id", "segment"]]


def get_database_dates(connection):
    return pd.read_sql_query(
        """
        SELECT
            DATE(MIN(transaction_date)) AS min_date,
            DATE(MAX(transaction_date)) AS max_date
        FROM transactions
        """,
        connection,
    ).iloc[0]


def get_filter_options(connection):
    states = pd.read_sql_query(
        """
        SELECT DISTINCT state
        FROM merchants
        WHERE state IS NOT NULL
        ORDER BY state
        """,
        connection,
    )["state"].tolist()

    transaction_types = pd.read_sql_query(
        """
        SELECT DISTINCT transaction_type
        FROM transactions
        ORDER BY transaction_type
        """,
        connection,
    )["transaction_type"].tolist()

    segments = [
        "High-Performing",
        "Lower-Volume",
        "Success-Rate Watchlist",
        "Inactive",
    ]

    return states, transaction_types, segments


# --------------------------------------------------
# 4. FILTERING
# --------------------------------------------------

def build_filters(state, transaction_type, status, segment, date_range):
    conditions = ["DATE(t.transaction_date) BETWEEN ? AND ?"]
    parameters = [str(date_range[0]), str(date_range[1])]

    if state != "All":
        conditions.append("m.state = ?")
        parameters.append(state)

    if transaction_type != "All":
        conditions.append("t.transaction_type = ?")
        parameters.append(transaction_type)

    if status != "All":
        conditions.append("t.transaction_status = ?")
        parameters.append(status)

    if segment != "All":
        conditions.append("sm.segment = ?")
        parameters.append(segment)

    where_clause = " WHERE " + " AND ".join(conditions)
    return where_clause, parameters


# --------------------------------------------------
# 5. SQL DATA EXTRACTION
# --------------------------------------------------

FROM_JOINS = """
        FROM transactions t
        LEFT JOIN merchants m
            ON t.merchant_id = m.merchant_id
        LEFT JOIN terminal_segment_map sm
            ON t.terminal_id = sm.terminal_id
"""

SUCCESS_SUM = "SUM(CASE WHEN t.transaction_status = 'SUCCESS' THEN 1 ELSE 0 END)"


def run_query(connection, query, parameters):
    return pd.read_sql_query(query, connection, params=parameters)


def get_kpis(connection, where_clause, parameters):
    query = f"""
        SELECT
            COUNT(*) AS total_transactions,
            ROUND(COALESCE(SUM(t.transaction_amount), 0), 2) AS total_transaction_value,
            {SUCCESS_SUM} AS successful_transactions,
            SUM(CASE WHEN t.transaction_status = 'FAILED' THEN 1 ELSE 0 END)
                AS failed_transactions,
            ROUND(100.0 * {SUCCESS_SUM} / NULLIF(COUNT(*), 0), 2) AS success_rate,
            COUNT(DISTINCT t.terminal_id) AS active_terminals,
            COUNT(DISTINCT t.merchant_id) AS active_merchants
        {FROM_JOINS}
        {where_clause}
    """
    return run_query(connection, query, parameters).iloc[0]


def get_daily_performance(connection, where_clause, parameters):
    query = f"""
        SELECT
            DATE(t.transaction_date) AS transaction_date,
            COUNT(*) AS transaction_volume,
            ROUND(SUM(t.transaction_amount), 2) AS transaction_value,
            {SUCCESS_SUM} AS successful_transactions,
            COUNT(DISTINCT t.terminal_id) AS active_terminals,
            COUNT(DISTINCT t.merchant_id) AS active_merchants
        {FROM_JOINS}
        {where_clause}
        GROUP BY DATE(t.transaction_date)
        ORDER BY transaction_date
    """
    daily = run_query(connection, query, parameters)
    daily["failed_transactions"] = (
        daily["transaction_volume"] - daily["successful_transactions"]
    )
    daily["success_rate"] = (
        100.0 * daily["successful_transactions"] / daily["transaction_volume"]
    )
    return daily


def get_type_performance(connection, where_clause, parameters):
    query = f"""
        SELECT
            t.transaction_type,
            COUNT(*) AS transaction_volume,
            ROUND(SUM(t.transaction_amount), 2) AS transaction_value,
            ROUND(100.0 * {SUCCESS_SUM} / COUNT(*), 2) AS success_rate
        {FROM_JOINS}
        {where_clause}
        GROUP BY t.transaction_type
        ORDER BY transaction_volume DESC
    """
    return run_query(connection, query, parameters)


def get_state_performance(connection, where_clause, parameters):
    query = f"""
        SELECT
            m.state,
            COUNT(*) AS transaction_volume,
            ROUND(SUM(t.transaction_amount), 2) AS transaction_value,
            ROUND(100.0 * {SUCCESS_SUM} / COUNT(*), 2) AS success_rate
        {FROM_JOINS}
        {where_clause}
        GROUP BY m.state
        ORDER BY transaction_volume DESC
    """
    return run_query(connection, query, parameters)


def get_segment_performance(connection, where_clause, parameters):
    query = f"""
        SELECT
            sm.segment,
            COUNT(DISTINCT t.terminal_id) AS terminals,
            COUNT(*) AS transaction_volume,
            ROUND(SUM(t.transaction_amount), 2) AS transaction_value
        {FROM_JOINS}
        {where_clause}
        GROUP BY sm.segment
        ORDER BY transaction_volume DESC
    """
    return run_query(connection, query, parameters)


def get_top_entities(connection, where_clause, parameters, group_by, rank_by):
    """Top 10 by Terminal / Merchant / State, ranked by Volume or Value."""
    order = "transaction_volume" if rank_by == "Volume" else "transaction_value"

    if group_by == "Terminal":
        select = """
            t.terminal_id, m.merchant_name, m.state, sm.segment,
        """
        group = "t.terminal_id, m.merchant_name, m.state, sm.segment"
        extra_where = ""
    elif group_by == "Merchant":
        select = """
            t.merchant_id, m.merchant_name, m.state,
            COUNT(DISTINCT t.terminal_id) AS terminals,
        """
        group = "t.merchant_id, m.merchant_name, m.state"
        extra_where = ""
    else:  # State
        select = """
            m.state,
            COUNT(DISTINCT t.merchant_id) AS merchants,
            COUNT(DISTINCT t.terminal_id) AS terminals,
        """
        group = "m.state"
        extra_where = " AND m.state IS NOT NULL"

    query = f"""
        SELECT
            {select}
            COUNT(*) AS transaction_volume,
            ROUND(SUM(t.transaction_amount), 2) AS transaction_value,
            ROUND(100.0 * {SUCCESS_SUM} / COUNT(*), 2) AS success_rate
        {FROM_JOINS}
        {where_clause}{extra_where}
        GROUP BY {group}
        ORDER BY {order} DESC
        LIMIT 10
    """
    return run_query(connection, query, parameters)


# --------------------------------------------------
# 6. DISPLAY HELPERS
# --------------------------------------------------

def compact_number(value):
    value = float(value or 0)

    if abs(value) >= 1_000_000_000:
        result = f"{value / 1_000_000_000:.2f}"
        return result.rstrip("0").rstrip(".") + "bn"

    if abs(value) >= 1_000_000:
        result = f"{value / 1_000_000:.2f}"
        return result.rstrip("0").rstrip(".") + "m"

    if abs(value) >= 1_000:
        result = f"{value / 1_000:.2f}"
        return result.rstrip("0").rstrip(".") + "k"

    return f"{value:,.0f}"


def compact_currency(value):
    return f"\u20A6{compact_number(value)}"


def html_block(markup):
    """Collapse indentation so Markdown never treats the HTML as a code block."""
    return "".join(line.strip() for line in markup.splitlines())


def hex_to_rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def render_kpi(column, label, main_value, exact_value, accent="#3B8BFF"):

    card = f"""
    <div class="kpi" style="--accent:{accent};--accent-soft:{hex_to_rgba(accent, 0.22)}">
        <div class="kpi-label">{html.escape(label)}</div>
        <div class="kpi-value">{main_value}</div>
        <div class="kpi-exact">{exact_value}</div>
    </div>
    """

    with column:
        st.markdown(html_block(card), unsafe_allow_html=True)


def html_table(df):
    """Dark, themed table. Formats columns by name (value, rate, volume...)."""
    if df.empty:
        st.info("No data for the selected filters.")
        return

    head, body = "", ""
    numeric = {c: pd.api.types.is_numeric_dtype(df[c]) for c in df.columns}

    for c in df.columns:
        head += (
            f'<th class="{"num" if numeric[c] else ""}">'
            f'{html.escape(c.replace("_", " ").title())}</th>'
        )

    for _, row in df.iterrows():
        cells = ""
        for c in df.columns:
            v = row[c]
            name = c.lower()

            if pd.isna(v):
                cells += f'<td class="{"num" if numeric[c] else ""}">-</td>'
            elif name == "segment":
                color = SEGMENT_COLORS.get(str(v), MUTED)
                cells += (
                    f'<td><span class="pill" style="color:{color};border-color:{color}66;'
                    f'background:{hex_to_rgba(color, 0.12)}">{html.escape(str(v))}</span></td>'
                )
            elif numeric[c] and "rate" in name:
                css = "up" if v >= 95 else ("mid" if v >= 85 else "down")
                cells += f'<td class="num {css}"><b>{v:.2f}%</b></td>'
            elif numeric[c] and "value" in name:
                cells += f'<td class="num">\u20A6{v:,.2f}</td>'
            elif numeric[c]:
                cells += f'<td class="num">{v:,.0f}</td>'
            else:
                cells += f"<td>{html.escape(str(v))}</td>"
        body += f"<tr>{cells}</tr>"

    st.markdown(
        html_block(
            f'<div class="table-wrap"><table class="glass-table"><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>"
        ),
        unsafe_allow_html=True,
    )


def style_chart(chart, x_title=None, y_title=None, height=390):

    chart.update_layout(
        template="plotly_dark",
        height=height,
        margin=dict(l=35, r=25, t=75, b=45),
        title=dict(
            font=dict(family="Inter, Arial, sans-serif", size=18, color=TEXT),
            x=0.03,
            xanchor="left",
            y=0.96
        ),
        font=dict(family="Inter, Arial, sans-serif", size=12, color=MUTED),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            title_text="",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color=MUTED)
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#334155",
            font=dict(family="Inter, Arial, sans-serif", size=12, color="#FFFFFF")
        ),
        hovermode="closest"
    )

    chart.update_xaxes(
        title=dict(text=x_title, font=dict(size=12, color=MUTED)),
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor="rgba(255,255,255,0.10)",
        tickfont=dict(size=11, color=MUTED)
    )

    chart.update_yaxes(
        title=dict(text=y_title, font=dict(size=12, color=MUTED)),
        showgrid=True,
        gridcolor="rgba(255,255,255,0.06)",
        gridwidth=1,
        zeroline=False,
        showline=False,
        tickfont=dict(size=11, color=MUTED)
    )

    return chart


# --------------------------------------------------
# 7. DASHBOARD
# --------------------------------------------------

def main():

    if not DATABASE_FILE.exists():
        st.error(f"Database not found: {DATABASE_FILE}")
        st.stop()

    if not SEGMENTS_FILE.exists():
        st.error(f"Terminal segmentation file not found: {SEGMENTS_FILE}")
        st.stop()

    segments_df = load_terminal_segments(
        str(SEGMENTS_FILE),
        SEGMENTS_FILE.stat().st_mtime
    )

    with sqlite3.connect(DATABASE_FILE) as connection:

        # Create a temporary mapping table for terminal segments.
        connection.execute(
            """
            CREATE TEMP TABLE terminal_segment_map (
                terminal_id TEXT PRIMARY KEY,
                segment TEXT
            )
            """
        )

        connection.executemany(
            """
            INSERT INTO terminal_segment_map
            (terminal_id, segment)
            VALUES (?, ?)
            """,
            segments_df.itertuples(index=False, name=None)
        )

        date_info = get_database_dates(connection)

        states, transaction_types, segment_options = (
            get_filter_options(connection)
        )

        # --------------------------------------------------
        # SIDEBAR FILTERS
        # --------------------------------------------------

        st.sidebar.header("Dashboard Filters")

        selected_state = st.sidebar.selectbox("State", ["All"] + states)

        selected_type = st.sidebar.selectbox(
            "Transaction Type", ["All"] + transaction_types
        )

        selected_status = st.sidebar.selectbox(
            "Transaction Status", ["All", "SUCCESS", "FAILED"]
        )

        selected_segment = st.sidebar.selectbox(
            "Terminal Segment", ["All"] + segment_options
        )

        min_date = pd.to_datetime(date_info["min_date"]).date()
        max_date = pd.to_datetime(date_info["max_date"]).date()

        selected_dates = st.sidebar.date_input(
            "Transaction Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

        # --------------------------------------------------
        # TITLE BANNER
        # --------------------------------------------------

        date_chip = ""
        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
            date_chip = (
                f'<span class="chip">{selected_dates[0]:%d %b %Y} – '
                f"{selected_dates[1]:%d %b %Y}</span>"
            )

        st.markdown(
            html_block(
                f"""
                <div class="banner">
                    <div>
                        <div class="banner-title">POS Intelligence Dashboard</div>
                        <div class="banner-sub">Transaction performance, terminal activity
                        and business intelligence</div>
                    </div>
                    {date_chip}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        if not isinstance(selected_dates, (tuple, list)):
            st.warning("Please select a valid date range.")
            st.stop()

        if len(selected_dates) != 2:
            st.info("Select both a start date and an end date.")
            st.stop()

        if selected_dates[0] > selected_dates[1]:
            st.error("The start date cannot be after the end date.")
            st.stop()

        where_clause, parameters = build_filters(
            selected_state,
            selected_type,
            selected_status,
            selected_segment,
            selected_dates
        )

        # --------------------------------------------------
        # REGISTERED TERMINAL POPULATION
        # --------------------------------------------------

        total_registered = len(segments_df)

        total_active_registered = int(
            (segments_df["segment"] != "Inactive").sum()
        )

        total_inactive_registered = int(
            (segments_df["segment"] == "Inactive").sum()
        )

        st.subheader("Registered Terminal Population")

        population_col1, population_col2, population_col3 = st.columns(3)

        render_kpi(
            population_col1,
            "Total Registered Terminals",
            compact_number(total_registered),
            f"Exact: {total_registered:,}",
            accent="#6366F1"
        )

        render_kpi(
            population_col2,
            "Active Registered Terminals",
            compact_number(total_active_registered),
            f"Exact: {total_active_registered:,}",
            accent="#22C55E"
        )

        render_kpi(
            population_col3,
            "Inactive Registered Terminals",
            compact_number(total_inactive_registered),
            f"Exact: {total_inactive_registered:,}",
            accent="#F59E0B"
        )

        st.divider()

        # --------------------------------------------------
        # FILTERED TRANSACTION PERFORMANCE
        # --------------------------------------------------

        kpis = get_kpis(connection, where_clause, parameters)

        total_transactions = int(kpis["total_transactions"] or 0)
        total_transaction_value = float(kpis["total_transaction_value"] or 0)
        successful_transactions = int(kpis["successful_transactions"] or 0)
        failed_transactions = int(kpis["failed_transactions"] or 0)
        active_terminals = int(kpis["active_terminals"] or 0)
        active_merchants = int(kpis["active_merchants"] or 0)
        success_rate = float(kpis["success_rate"] or 0)

        st.subheader("Filtered Transaction Performance")

        col1, col2, col3, col4 = st.columns(4)

        render_kpi(
            col1, "Transaction Volume",
            compact_number(total_transactions),
            f"Exact: {total_transactions:,}",
            accent="#3B8BFF"
        )

        render_kpi(
            col2, "Transaction Value",
            compact_currency(total_transaction_value),
            f"Exact: \u20A6{total_transaction_value:,.2f}",
            accent="#A855F7"
        )

        render_kpi(
            col3, "Success Rate",
            f"{success_rate:.2f}%",
            f"{successful_transactions:,} successful transactions",
            accent="#22C55E"
        )

        render_kpi(
            col4, "Transacting Terminals",
            compact_number(active_terminals),
            f"Exact: {active_terminals:,}",
            accent="#2DD4BF"
        )

        col5, col6, col7 = st.columns(3)

        render_kpi(
            col5, "Successful Transactions",
            compact_number(successful_transactions),
            f"Exact: {successful_transactions:,}",
            accent="#34D399"
        )

        render_kpi(
            col6, "Failed Transactions",
            compact_number(failed_transactions),
            f"Exact: {failed_transactions:,}",
            accent="#F87171"
        )

        render_kpi(
            col7, "Active Merchants",
            compact_number(active_merchants),
            f"Exact: {active_merchants:,}",
            accent="#D946EF"
        )

        st.divider()

        # --------------------------------------------------
        # DAILY PERFORMANCE
        # --------------------------------------------------

        st.subheader("Daily Transaction Performance")

        daily_df = get_daily_performance(connection, where_clause, parameters)

        with st.container(border=True):

            if not daily_df.empty:

                daily_chart = px.line(
                    daily_df,
                    x="transaction_date",
                    y="transaction_volume",
                    markers=True,
                    title="Daily Transaction Volume",
                    labels={
                        "transaction_date": "Transaction Date",
                        "transaction_volume": "Transaction Volume"
                    }
                )

                daily_chart.update_traces(
                    line=dict(width=3, color=BLUE, shape="spline", smoothing=0.7),
                    marker=dict(size=7, color="#F8FAFC", line=dict(color=BLUE, width=2)),
                    fill="tozeroy",
                    fillcolor="rgba(59,139,255,0.14)",
                    hovertemplate=(
                        "Date: %{x}<br>"
                        "Transactions: %{y:,.0f}"
                        "<extra></extra>"
                    )
                )

                daily_chart = style_chart(
                    daily_chart,
                    x_title="Transaction Date",
                    y_title="Transaction Volume",
                    height=410
                )

                st.plotly_chart(daily_chart, use_container_width=True)

            else:
                st.info("No daily transaction data for the selected filters.")

        st.divider()

        # --------------------------------------------------
        # TRANSACTION TYPE AND STATE PERFORMANCE
        # --------------------------------------------------

        col1, col2 = st.columns(2, gap="large")

        with col1:

            st.subheader("Transaction Type Performance")

            type_df = get_type_performance(connection, where_clause, parameters)

            with st.container(border=True):

                if not type_df.empty:

                    type_chart = px.bar(
                        type_df,
                        x="transaction_type",
                        y="transaction_volume",
                        color="transaction_type",
                        color_discrete_sequence=PALETTE,
                        title="Volume by Transaction Type",
                        text_auto=True,
                        labels={
                            "transaction_type": "Transaction Type",
                            "transaction_volume": "Transaction Volume"
                        }
                    )

                    type_chart.update_traces(
                        textposition="outside",
                        textfont=dict(color="#E5E7EB"),
                        cliponaxis=False,
                        hovertemplate=(
                            "Type: %{x}<br>"
                            "Transactions: %{y:,.0f}"
                            "<extra></extra>"
                        )
                    )

                    type_chart = style_chart(
                        type_chart,
                        x_title="Transaction Type",
                        y_title="Transaction Volume",
                        height=420
                    )
                    type_chart.update_layout(showlegend=False, bargap=0.35)

                    st.plotly_chart(type_chart, use_container_width=True)

                    html_table(type_df)

                else:
                    st.info("No transaction type data available.")

        with col2:

            st.subheader("State Performance")

            state_df = get_state_performance(connection, where_clause, parameters)

            with st.container(border=True):

                if not state_df.empty:

                    state_chart = px.bar(
                        state_df.head(10),
                        x="state",
                        y="transaction_volume",
                        title="Top 10 States by Transaction Volume",
                        text_auto=True,
                        labels={
                            "state": "State",
                            "transaction_volume": "Transaction Volume"
                        }
                    )

                    state_chart.update_traces(
                        marker_color=BLUE,
                        textposition="outside",
                        textfont=dict(color="#E5E7EB"),
                        cliponaxis=False,
                        hovertemplate=(
                            "State: %{x}<br>"
                            "Transactions: %{y:,.0f}"
                            "<extra></extra>"
                        )
                    )

                    state_chart = style_chart(
                        state_chart,
                        x_title="State",
                        y_title="Transaction Volume",
                        height=420
                    )
                    state_chart.update_layout(bargap=0.35)

                    st.plotly_chart(state_chart, use_container_width=True)

                    html_table(state_df)

                else:
                    st.info("No state data available.")

        st.divider()

        # --------------------------------------------------
        # TERMINAL SEGMENTATION
        # --------------------------------------------------

        st.subheader("Terminal Segmentation")

        segment_distribution = (
            segments_df["segment"]
            .value_counts()
            .rename_axis("segment")
            .reset_index(name="terminal_count")
        )

        col1, col2 = st.columns(2, gap="large")

        with col1:

            with st.container(border=True):

                segment_chart = px.pie(
                    segment_distribution,
                    names="segment",
                    values="terminal_count",
                    title="Registered Terminals by Segment",
                    hole=0.62,
                    color="segment",
                    color_discrete_map=SEGMENT_COLORS
                )

                segment_chart.update_traces(
                    textposition="outside",
                    textinfo="percent",
                    marker=dict(line=dict(color=CARD, width=3)),
                    hovertemplate=(
                        "Segment: %{label}<br>"
                        "Terminals: %{value:,}<br>"
                        "Share: %{percent}"
                        "<extra></extra>"
                    )
                )

                segment_chart = style_chart(segment_chart, height=430)
                segment_chart.update_layout(
                    legend=dict(orientation="h", yanchor="top", y=-0.02,
                                xanchor="center", x=0.5)
                )
                segment_chart.add_annotation(
                    text=f"<b>{compact_number(total_registered)}</b><br>terminals",
                    x=0.5, y=0.5, showarrow=False,
                    font=dict(size=20, color=TEXT, family="Inter, Arial, sans-serif"),
                )

                st.plotly_chart(segment_chart, use_container_width=True)

        with col2:

            segment_df = get_segment_performance(connection, where_clause, parameters)

            st.subheader("Segment Transaction Performance")

            with st.container(border=True):
                html_table(segment_df)

        st.divider()

        # --------------------------------------------------
        # TOP 10 PERFORMANCE
        # --------------------------------------------------

        st.subheader("Top 10 Performance")

        # Grouping by State makes no sense when a single state is selected.
        group_options = ["Terminal", "Merchant"]
        if selected_state == "All":
            group_options.append("State")

        ctl1, ctl2, _ = st.columns([1, 1.3, 2], gap="large")

        with ctl1:
            rank_by = st.radio("Rank by", ["Volume", "Value"], horizontal=True)

        with ctl2:
            group_by = st.radio("Group by", group_options, horizontal=True)

        top_df = get_top_entities(
            connection, where_clause, parameters, group_by, rank_by
        )

        
        with st.container(border=True):
            html_table(top_df)

        # --------------------------------------------------
        # BUSINESS INSIGHTS & KEY FINDINGS
        # --------------------------------------------------

        st.divider()
        st.subheader("Business Insights & Key Findings")

        st.caption(
            "Automatically generated insights based on the selected "
            "dashboard filters."
        )

        # Retrieve filtered performance data
        insight_kpis = get_kpis(
            connection, where_clause, parameters
        )

        insight_types = get_type_performance(
            connection, where_clause, parameters
        )

        insight_states = get_state_performance(
            connection, where_clause, parameters
        )

        insight_daily = get_daily_performance(
            connection, where_clause, parameters
        )

        total_volume = int(insight_kpis["total_transactions"] or 0)
        successful_count = int(
            insight_kpis["successful_transactions"] or 0
        )
        failed_count = int(
            insight_kpis["failed_transactions"] or 0
        )
        success_rate_value = float(
            insight_kpis["success_rate"] or 0
        )

        failure_rate_value = (
            100 * failed_count / total_volume
            if total_volume else 0
        )

        # --------------------------------------------------
        # 1. EXECUTIVE PERFORMANCE SUMMARY
        # --------------------------------------------------

        st.markdown("#### Executive Performance Summary")

        insight_col1, insight_col2, insight_col3 = st.columns(3)

        with insight_col1:
            st.metric(
                "Transactions Analysed",
                f"{total_volume:,}"
            )

        with insight_col2:
            st.metric(
                "Successful Transactions",
                f"{successful_count:,}"
            )

        with insight_col3:
            st.metric(
                "Failed Transactions",
                f"{failed_count:,}"
            )

        if total_volume == 0:
            st.info(
                "No transactions were found for the selected filters. "
                "Adjust the dashboard filters to generate business insights."
            )

        else:

            # --------------------------------------------------
            # 2. TRANSACTION TYPE INSIGHT
            # --------------------------------------------------

                       # --------------------------------------------------
            # EXECUTIVE INSIGHT CARDS
            # --------------------------------------------------

            insight_card1, insight_card2, insight_card3, insight_card4 = (
                st.columns(4, gap="medium")
            )

            # Leading transaction type
            with insight_card1:
                with st.container(border=True):
                    if not insight_types.empty:
                        top_type = insight_types.iloc[0]

                        st.metric(
                            "Leading Transaction Type",
                            str(top_type["transaction_type"]).replace(
                                "_", " "
                            ).title()
                        )

                        st.caption(
                            f"{int(top_type['transaction_volume']):,} "
                            "transactions"
                        )
                    else:
                        st.metric("Leading Transaction Type", "N/A")

            # Top-performing state
            with insight_card2:
                with st.container(border=True):
                    if not insight_states.empty:
                        top_state = insight_states.iloc[0]

                        st.metric(
                            "Top-Performing State",
                            top_state["state"]
                        )

                        st.caption(
                            f"{int(top_state['transaction_volume']):,} "
                            "transactions"
                        )
                    else:
                        st.metric("Top-Performing State", "N/A")

            # Busiest day
            with insight_card3:
                with st.container(border=True):
                    if not insight_daily.empty:
                        card_daily = insight_daily.copy()

                        card_daily["weekday"] = (
                            pd.to_datetime(
                                card_daily["transaction_date"]
                            ).dt.day_name()
                        )

                        card_weekdays = (
                            card_daily.groupby("weekday")[
                                "transaction_volume"
                            ]
                            .sum()
                            .sort_values(ascending=False)
                        )

                        if not card_weekdays.empty:
                            st.metric(
                                "Busiest Transaction Day",
                                card_weekdays.index[0]
                            )

                            st.caption(
                                f"{int(card_weekdays.iloc[0]):,} "
                                "transactions"
                            )
                        else:
                            st.metric("Busiest Transaction Day", "N/A")
                    else:
                        st.metric("Busiest Transaction Day", "N/A")

            # Failure rate
            with insight_card4:
                with st.container(border=True):
                    st.metric(
                        "Transaction Failure Rate",
                        f"{failure_rate_value:.2f}%"
                    )

                    st.caption(
                        f"{failed_count:,} failed transactions"
                    )

            # --------------------------------------------------
            # 3. STATE PERFORMANCE INSIGHT
            # --------------------------------------------------

            st.markdown("#### Geographic Performance")

            if not insight_states.empty:

                leading_state = insight_states.iloc[0]

                leading_state_name = leading_state["state"]
                leading_state_volume = int(
                    leading_state["transaction_volume"]
                )

                leading_state_share = (
                    leading_state_volume / total_volume
                ) * 100

                st.write(
                    f"**{leading_state_name}** leads the selected "
                    f"geographic transaction performance with "
                    f"**{leading_state_volume:,} transactions**, "
                    f"representing **{leading_state_share:.2f}%** "
                    f"of total filtered volume."
                )

                if len(insight_states) > 1:

                    second_state = insight_states.iloc[1]

                    second_state_volume = int(
                        second_state["transaction_volume"]
                    )

                    if second_state_volume > 0:

                        state_ratio = (
                            leading_state_volume / second_state_volume
                        )

                        st.caption(
                            f"{leading_state_name} records approximately "
                            f"{state_ratio:.2f} times the transaction "
                            f"volume of {second_state['state']}."
                        )

            # --------------------------------------------------
            # 4. WEEKDAY ACTIVITY INSIGHT
            # --------------------------------------------------

            st.markdown("#### Transaction Activity Pattern")

            if not insight_daily.empty:

                weekday_order = [
                    "Monday",
                    "Tuesday",
                    "Wednesday",
                    "Thursday",
                    "Friday",
                    "Saturday",
                    "Sunday"
                ]

                weekday_data = insight_daily.copy()

                weekday_data["weekday"] = (
                    pd.to_datetime(
                        weekday_data["transaction_date"]
                    ).dt.day_name()
                )

                weekday_summary = (
                    weekday_data.groupby("weekday")[
                        "transaction_volume"
                    ]
                    .sum()
                    .reindex(weekday_order)
                    .dropna()
                    .sort_values(ascending=False)
                )

                if not weekday_summary.empty:

                    busiest_day = weekday_summary.index[0]
                    busiest_volume = int(weekday_summary.iloc[0])

                    st.write(
                        f"**{busiest_day}** is the busiest weekday "
                        f"in the selected period, recording "
                        f"**{busiest_volume:,} transactions**."
                    )

            # --------------------------------------------------
            # 5. FAILURE ANALYSIS
            # --------------------------------------------------

            st.markdown("#### Transaction Failure Analysis")

            failure_col1, failure_col2 = st.columns(2)

            with failure_col1:
                st.metric(
                    "Success Rate",
                    f"{success_rate_value:.2f}%"
                )

            with failure_col2:
                st.metric(
                    "Failure Rate",
                    f"{failure_rate_value:.2f}%"
                )

            if failed_count > 0:

                failure_query = f"""
                    SELECT
                        t.response_code,
                        t.response_description,
                        COUNT(*) AS failed_volume
                    {FROM_JOINS}
                    {where_clause}
                    AND t.transaction_status = ?
                    GROUP BY
                        t.response_code,
                        t.response_description
                    ORDER BY failed_volume DESC
                    LIMIT 5
                """

                failure_reasons = run_query(
                    connection,
                    failure_query,
                    parameters + ["FAILED"]
                )

                if not failure_reasons.empty:

                    main_failure = failure_reasons.iloc[0]

                    failure_share = (
                        main_failure["failed_volume"] / failed_count
                    ) * 100

                    st.write(
                        f"The most frequent failure reason is "
                        f"**{main_failure['response_description']}** "
                        f"(response code {main_failure['response_code']}), "
                        f"accounting for **{failure_share:.2f}%** "
                        f"of failed transactions."
                    )

                    with st.expander("View leading failure reasons"):
                        html_table(failure_reasons)

            else:
                st.info(
                    "No failed transactions are present under the "
                    "current filters. Failure analysis is unavailable."
                )

            # --------------------------------------------------
            # 6. BUSINESS RECOMMENDATIONS
            # --------------------------------------------------

            st.divider()
            st.markdown("#### Recommended Business Actions")

            recommendations = []

            if failed_count > 0:

                if failure_rate_value >= 6:
                    recommendations.append(
                        "**Operations:** Investigate the failure rate "
                        f"of {failure_rate_value:.2f}% and prioritise "
                        "the most frequent response codes."
                    )

                else:
                    recommendations.append(
                        "**Operations:** Monitor failed transactions "
                        "and track recurring response codes to prevent "
                        "a deterioration in success rate."
                    )

            if not insight_states.empty and total_volume > 0:

                recommendations.append(
                    f"**Sales:** Review merchant and terminal coverage "
                    f"in {insight_states.iloc[0]['state']} and identify "
                    "opportunities to sustain transaction activity."
                )

            if not insight_types.empty:

                recommendations.append(
                    f"**Business Development:** Monitor the "
                    f"{insight_types.iloc[0]['transaction_type']} "
                    "product category, which currently leads transaction "
                    "volume, while identifying opportunities to grow "
                    "other product categories."
                )

            if not insight_daily.empty and not weekday_summary.empty:

                recommendations.append(
                    f"**Operations:** Review staffing, monitoring and "
                    f"support coverage around {busiest_day}, the busiest "
                    "day in the selected period."
                )

            for recommendation in recommendations:
                st.markdown(f"- {recommendation}")

        st.caption(
            "Data source: synthetic PTSP transaction dataset. "
            "Simulation period: November 2026."
        )


if __name__ == "__main__":
    main()
