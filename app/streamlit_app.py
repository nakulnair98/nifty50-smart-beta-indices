from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="NIFTY 50 Smart-Beta Indices", layout="wide")

DATA = Path(__file__).parent / "data"
INDICES = ["Equal Weight", "Inverse Vol", "Min Variance"]
ALL = INDICES + ["NIFTY 50"]
CC_COLOURS = {"NIFTY 50": "#7f7f7f", "Covered call 2% OTM": "#d62728", "Covered call 5% OTM": "#9467bd"}
COLOURS = {"Equal Weight": "#1f77b4", "Inverse Vol": "#ff7f0e",
           "Min Variance": "#2ca02c", "NIFTY 50": "#7f7f7f"}


@st.cache_data
def load_data():
    return {f.stem: pd.read_csv(f) for f in DATA.glob("*.csv")}


d = load_data()
levels = (d["index_levels"].assign(date=lambda x: pd.to_datetime(x["date"]))
          .pivot(index="date", columns="index_name", values="level")[ALL])
perf = d["performance"].set_index("index_name")
securities = d["securities"]
weights = d["index_weights"].merge(securities, on="ticker")

st.title("Smart-Beta Indices on the NIFTY 50")
st.caption("Equal-weight, inverse-volatility and minimum-variance indices · quarterly rebalancing · "
           "10% stock cap · 31 Dec 2021 – 26 Nov 2026 · backtested, price return")
st.markdown("**Key finding:** minimum variance cut volatility below the NIFTY 50 but fell 24% from its peak, "
            "because it concentrated in defensive sectors that lagged from late 2024. "
            "Use the sidebar to compare the indices.")

with st.sidebar:
    focus = st.selectbox("Focus index", INDICES, index=2,
                     help="Sets the headline numbers and the Holdings and Risk tabs. The Options tab uses the NIFTY 50 itself.")
    shown = st.multiselect("Show on charts", ALL, default=ALL)
    st.markdown("---")
    st.markdown("**Read before using the numbers**\n\n"
                "- Uses today's constituents for the whole period, so returns carry survivorship bias.\n"
                "- Price returns, no dividends or transaction costs.\n"
                "- Constant 6.25% risk-free rate.")
    st.markdown("[Code and method on GitHub](https://github.com/nakulnair98/nifty50-smart-beta-indices)")

cards = [("Annual return", "Annual return", "{:.1%}", "normal"),
         ("Volatility", "Annual volatility", "{:.1%}", "inverse"),   # higher vol shows red
         ("Sharpe ratio", "Sharpe", "{:.2f}", "normal"),
         ("Max drawdown", "Max drawdown", "{:.1%}", "normal")]
for col, (label, metric, fmt, colour) in zip(st.columns(4), cards):
    value, bench = perf.loc[focus, metric], perf.loc["NIFTY 50", metric]
    delta = fmt.replace("{:", "{:+").format(value - bench) + " vs NIFTY 50"
    col.metric(label, fmt.format(value), delta, delta_color=colour)

tab_perf, tab_hold, tab_risk, tab_opts, tab_about = st.tabs(["Performance", "Holdings", "Risk", "Options", "Findings"])

with tab_perf:
    fig = px.line(levels[shown], title="Index levels (base 1000)", color_discrete_map=COLOURS,
                  labels={"value": "Index level", "date": "", "index_name": ""})
    st.plotly_chart(fig, width="stretch")

    drawdown = levels[shown] / levels[shown].cummax() - 1
    fig = px.line(drawdown, title="Drawdown from previous peak", color_discrete_map=COLOURS,
                  labels={"value": "Drawdown", "date": "", "index_name": ""})
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    c1.subheader("Performance")
    c1.dataframe(perf.style.format({"Annual return": "{:.1%}", "Annual volatility": "{:.1%}",
                                    "Max drawdown": "{:.1%}", "Sharpe": "{:.2f}",
                                    "Sortino": "{:.2f}", "Calmar": "{:.2f}"}))
    c2.subheader("CAPM vs NIFTY 50")
    c2.dataframe(d["capm"].set_index("index_name").style.format(
        {"Beta": "{:.2f}", "Alpha (annual)": "{:.1%}", "Alpha t-stat": "{:.2f}", "R-squared": "{:.2f}"}))


with tab_hold:
    dates = sorted(weights["rebal_date"].unique())
    date = st.select_slider("Rebalance date", options=dates, value=dates[-1])
    w = weights[(weights["index_name"] == focus) & (weights["rebal_date"] == date)]

    c1, c2 = st.columns(2)
    top = w.nlargest(15, "weight")
    fig = px.bar(top, x="weight", y="ticker", orientation="h", title=f"{focus}: top 15 holdings on {date}")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="", yaxis_title="")
    fig.update_xaxes(tickformat=".0%")
    c1.plotly_chart(fig, width="stretch")

    by_sector = w.groupby("sector", as_index=False)["weight"].sum()
    fig = px.bar(by_sector, x="weight", y="sector", orientation="h", title=f"{focus}: sector weights on {date}")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="", yaxis_title="")
    fig.update_xaxes(tickformat=".0%")
    c2.plotly_chart(fig, width="stretch")

    history = (weights[weights["index_name"] == focus]
               .groupby(["rebal_date", "sector"], as_index=False)["weight"].sum())
    fig = px.area(history, x="rebal_date", y="weight", color="sector",
                  title=f"{focus}: sector weights at each rebalance")
    fig.update_yaxes(tickformat=".0%")
    fig.update_layout(xaxis_title="", yaxis_title="")
    st.plotly_chart(fig, width="stretch")

with tab_risk:
    rc = d["risk_contribution"].merge(securities, on="ticker")
    rc = rc[rc["index_name"] == focus]
    sector_rc = rc.groupby("sector", as_index=False)[["Weight", "Risk share"]].sum()
    sector_rc = sector_rc[sector_rc["Weight"] > 0].melt(id_vars="sector", var_name="measure", value_name="share")
    fig = px.bar(sector_rc, x="share", y="sector", color="measure", barmode="group", orientation="h",
                 title=f"{focus}: capital weight vs share of risk by sector (30 Sep 2026 weights)")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, xaxis_title="", yaxis_title="")
    fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

    st.subheader("1-day VaR and expected shortfall")
    c1, c2 = st.columns(2)
    c1.caption("Historical and normal, full period")
    c1.dataframe(d["var_es"].set_index("index_name").style.format("{:.2%}"))
    c2.caption("Monte Carlo on current holdings, 100,000 scenarios")
    c2.dataframe(d["mc_var"].set_index("index_name").style.format("{:.2%}"))

    st.subheader("VaR backtest (Kupiec test, 957 days)")
    level = st.radio("Confidence level", ["99%", "95%"], horizontal=True)
    bt = d["var_backtest"]
    st.dataframe(bt[bt["Level"] == level].drop(columns="Level"), hide_index=True)

    st.subheader("GBM: 1-year outlook (illustrative)")
    st.dataframe(d["gbm_summary"].set_index("index_name").style.format("{:.1%}"))

with tab_opts:
    st.markdown("Monthly covered calls on the NIFTY 50 since Feb 2015: hold the index and sell a one-month call "
                "2% or 5% out of the money at each month-end.")
    pricing = st.radio("Price options at", ["India VIX", "Market volatility"], horizontal=True,
                       help="Market volatility scales India VIX down to the at-the-money implied volatility "
                            "seen on NSE quotes (ratio 0.86 on 27-Nov-2026).")
    suffix = "" if pricing == "India VIX" else " (scaled vol)"
    names = ["NIFTY 50", "Covered call 2% OTM" + suffix, "Covered call 5% OTM" + suffix]

    cc = (d["covered_call_levels"].assign(date=lambda x: pd.to_datetime(x["date"]))
          .pivot(index="date", columns="index_name", values="level")[names])
    cc.columns = list(CC_COLOURS)
    fig = px.line(cc, title=f"NIFTY 50 vs covered calls, priced at {pricing.lower()} (base 100)",
                  color_discrete_map=CC_COLOURS, labels={"value": "Level", "date": "", "variable": ""})
    st.plotly_chart(fig, use_container_width=True)

    summary = d["covered_call_summary"].set_index("strategy").loc[names]
    summary.index = list(CC_COLOURS)
    st.dataframe(summary.style.format("{:.1%}", subset=["CAGR", "Volatility", "Max drawdown",
                                                        "Premium per year", "Months called away"], na_rep="–")
                              .format("{:.2f}", subset=["Sharpe"]))
    st.caption("India VIX sat above at-the-money implied volatility on NSE quotes, so pricing at VIX overstates "
               "the premiums. Switch to market volatility to see the effect. Price returns, no costs.")

    st.subheader("Options VaR: ₹1 crore NIFTY + short 2% OTM calls")
    st.dataframe(d["options_var"].style.format("₹{:,.0f}", subset=["Long NIFTY only", "Delta-normal",
                                                                   "Delta-gamma", "Full revaluation"]),
                 hide_index=True)
    st.caption("Delta-normal misses the short call's negative gamma, so it understates the loss for large falls. "
               "Full revaluation reprices the call in each of 100,000 scenarios.")

with tab_about:
    st.markdown("""
**What I found**

1. **Low volatility is not low risk.** Minimum variance had the lowest volatility and beta but the deepest
   drawdown, after holding 35–55% in Healthcare and FMCG as defensives lagged from late 2024.
2. **The equal-weight alpha is mostly survivorship bias.** Today's constituents include stocks that joined
   the index because they rallied.
3. **The normal model understates tail risk.** At 99% it understates expected shortfall by 30–40%.
4. **Student-t VaR was the only method to pass the 99% backtest for all four indices.**
5. **For high-turnover strategies, measure VaR on current holdings**, not on the index's past returns.
6. **A covered call that looked better than the index wasn't.** Priced at India VIX it beat the NIFTY 50 by
   1.2% a year; priced at market volatility it trailed by 2.2% a year.
7. **Delta-normal VaR understates the risk of short options**: by 24% at 10 days for long NIFTY plus short calls.
  
**Method**: current NIFTY 50 constituents; Yahoo Finance prices checked with SQL, with three
corporate-action errors corrected; quarterly rebalancing using only the previous 252 days; 10% stock cap.
Full method and limitations are in the GitHub README.
""")