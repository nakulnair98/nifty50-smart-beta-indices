# NIFTY 50 Smart-Beta and Covered-Call Indices: Construction, Risk, and VaR

**Live dashboard:** [https://nifty50-smart-beta-indices.streamlit.app/](https://nifty50-smart-beta-indices.streamlit.app/)

I built three alternative weightings of the NIFTY 50 — equal weight, inverse volatility and minimum variance — with quarterly rebalancing and a 10% single-stock cap, then compared their performance, risk and tail risk against the NIFTY 50. I then extended it with options: a Black-Scholes pricer checked against NSE quotes, a NIFTY covered-call backtest, and options VaR. The project uses only public data (Yahoo Finance, NSE, RBI), SQLite for storage and data checks, and Python for the analysis.

**Periods:** smart-beta indices 31 Dec 2021 – 26 Nov 2026, with a one-year estimation window before that; covered-call backtest Feb 2015 – Nov 2026.

## Key results

**Smart-beta indices**

| | Equal Weight | Inverse Vol | Min Variance | NIFTY 50 |
|---|---|---|---|---|
| Annual return (CAGR) | 17.7% | 15.9% | 9.4% | 8.7% |
| Annual volatility | 14.3% | 13.6% | **11.4%** | 13.9% |
| Sharpe ratio | 0.78 | 0.70 | 0.30 | 0.22 |
| Max drawdown | −16.6% | −16.6% | **−24.0%** | −16.5% |
| Beta vs NIFTY 50 | 0.98 | 0.94 | 0.71 | 1.00 |
| Tracking error | 4.6% | 4.0% | 7.0% | – |
| Annual turnover | 18% | 20% | 85% | – |
| 1-day 99% VaR (historical) | 2.46% | 2.29% | 1.75% | 2.21% |
| 1-day 99% ES (historical) | 3.26% | 3.04% | 2.27% | 3.11% |

**Covered calls on the NIFTY 50**

| | NIFTY 50 | Covered call 2% OTM | Covered call 5% OTM |
|---|---|---|---|
| Annual return, priced at India VIX | 9.7% | 10.9% | 11.1% |
| Annual return, priced at market volatility | 9.7% | **7.5%** | **8.8%** |
| Sharpe ratio, market volatility | 0.27 | 0.14 | 0.23 |
| Annual volatility | 16.2% | 12.7% | 14.5% |
| Max drawdown | −38.4% | −35.7% | −37.4% |
| Premium collected per year (market volatility) | – | 11.9% | 4.1% |
| Months called away | – | 37% | 15% |

All returns are price returns (no dividends) for both the strategies and the benchmark. Sharpe uses a constant 6.25% risk-free rate. "Market volatility" scales India VIX down to the at-the-money implied volatility observed on NSE (ratio 0.86 on 27-Nov-2026).

## What I found

**1. Low volatility is not low risk.** The minimum-variance index delivered the lowest volatility (11.4%) and a beta of 0.71, yet suffered the deepest drawdown (−24% vs −16.5% for the NIFTY 50). It held a persistent 35–55% in Healthcare and FMCG and almost no cyclicals; when defensives lagged from late 2024, low day-to-day volatility did not stop a slow, sustained loss.

**2. The equal-weight "alpha" is mostly survivorship bias.** Equal weight and inverse vol show statistically significant CAPM alpha (6–8% a year, t ≈ 3.8). But the universe is today's constituents, which includes stocks that joined the index *because* they rallied. Equal weighting gives them a full weight from day one. I treat this as a limitation, not a result.

**3. The normal distribution understates tail risk.** At 95% the normal and historical VaR agree; at 99% the normal model understates VaR by up to 20% and expected shortfall by 30–40%. Student-t Monte Carlo shocks (df ≈ 6, estimated from the data) raise 99% ES by about 25% over normal shocks.

**4. Student-t VaR was the only method to pass the backtest for every index.** Over 957 days at 99% (9.6 exceptions expected), normal VaR was rejected by the Kupiec test for equal weight and inverse vol (19–20 exceptions); Student-t VaR was accepted for all four indices (12–15).

**5. For high-turnover strategies, measure VaR on current holdings.** Historical VaR on the min-variance index's own returns (1.86%) overstated current risk; applying today's weights to the same period gives 1.57%, in line with Monte Carlo. The index's past returns came from holdings it no longer has.

**6. A covered call that looked better than the index wasn't.** Priced at India VIX, a monthly 2% OTM covered call beat the NIFTY 50 by 1.2% a year. But on NSE quotes VIX (16.6%) sat 2.4 points above at-the-money implied volatility (14.2%), so every premium was too high. Priced at market volatility, it trailed the index by 2.2% a year (Sharpe 0.14 vs 0.27). Volatility fell to 12.7%, but the 2020 drawdown was still −36% vs −38%: the premium cuts the upside more than it protects the downside.

**7. Delta-normal VaR understates the risk of short options.** For long NIFTY plus short 2% OTM calls, delta-normal understated 10-day 99% VaR by 24% against full revaluation, because it misses the short call's negative gamma. Delta-gamma was within 2% at 1 day but overstated by 10% at 10 days.

## Charts

![Index levels](images/index_levels.png)
![Drawdowns](images/drawdowns.png)
![Min Variance sector weights](images/min_variance_sector_weights.png)
![Monte Carlo distribution](images/monte_carlo_distribution.png)
![VaR backtest](images/var_backtest.png)
![Covered call vs NIFTY 50](images/covered_call.png)

More charts (efficient frontier, rolling volatility, CAPM scatter, risk vs weight, GBM paths, options P&L profile) are in the notebooks.

## Method

**Data** (`01_data_and_index_construction.ipynb`)
- Current NIFTY 50 constituents and industries from niftyindices.com; daily prices from Yahoo Finance (Nov 2020 – Nov 2026); stored in SQLite.
- SQL checks for coverage, missing values, off-calendar days and extreme moves (`sql/data_checks.sql`).
- The checks flagged three corporate actions Yahoo had not handled correctly; I corrected them and logged each one in a `corp_actions` table:
  - Tata Motors PV: commercial-vehicle demerger (Oct 2025) — adjusted using the ex-date price ratio
  - Tech Mahindra: 1:1 bonus (Nov 2026)
  - Trent: 1:2 bonus with ex-date 4 Jun 2026, which Yahoo had applied to 1 Jan 2026 instead
- All series are aligned to the NIFTY 50 trading calendar.

**Index construction**
- Quarterly rebalancing at quarter-end close; weights drift with prices between rebalances.
- Each rebalance uses only the previous 252 days of returns (no look-ahead). Stocks need a full year of history to be eligible.
- Equal weight; inverse volatility (weights ∝ 1/σ); minimum variance (Markowitz, long-only, fully invested). All capped at 10% per stock.
- Turnover is one-way, measured against drifted weights.

**Performance and risk** (`02_performance_and_risk.ipynb`)
- CAGR, volatility, Sharpe, Sortino, max drawdown, Calmar; CAPM regression (beta, alpha, R²).
- Efficient frontier with the same constraints as the indices.
- Historical and parametric (normal) 1-day VaR and expected shortfall at 95% and 99%.
- Marginal and component risk contribution by stock and by sector, compared with capital weights.

**Monte Carlo and backtesting** (`03_monte_carlo_and_backtest.ipynb`)
- Stock-level Monte Carlo (100,000 scenarios): correlated returns via Cholesky decomposition of the covariance matrix; normal shocks vs multivariate Student-t shocks (one common chi-square draw per scenario, so stocks fall together in bad scenarios).
- GBM simulation of 1-year index paths: return distribution and probability of loss.
- Rolling 252-day VaR forecasts (historical, normal, Student-t) backtested with exception counts and the Kupiec proportion-of-failures test.

**Options** (`04_options_and_covered_calls.ipynb`)
- Black-Scholes with a continuous dividend yield, the five Greeks (checked against finite differences) and implied volatility by root-finding.
- Compared with NSE F&O bhavcopy closing prices for December 2026 NIFTY options on 27-Nov-2026, with a put-call parity test and the market-implied forward.
- Covered call: at each month-end, sell a one-month call 2% or 5% out of the money (strike rounded to 50), priced at that day's India VIX and marked daily to the next roll; no look-ahead. Re-run with VIX scaled to at-the-money implied volatility.
- Options VaR for ₹1 crore of NIFTY plus short calls: delta-normal, delta-gamma and full-revaluation Monte Carlo (100,000 scenarios), at 1 and 10 days.
- Inputs: 91-day T-bill yield (5.87%) for current quotes; NIFTY 50 dividend yield 1.42% from the Oct-2026 factsheet.

## Limitations

- **Survivorship bias:** today's constituents are applied to the whole history. Stocks that left the index (e.g. Wipro, IndusInd Bank, Hero MotoCorp) are missing and recent entrants are included with hindsight. A point-in-time universe would need historical constituent files.
- **Ex-post frontier:** the efficient frontier uses realised returns over the full period, so it is a hindsight ceiling, not an achievable target.
- **Constant risk-free rate** (6.25%, approximate 5-year average of the 91-day T-bill) and a constant dividend yield.
- **No transaction costs.** At 10–20 bps one-way, the min-variance turnover would cost about 0.1–0.2% a year. The covered calls also ignore bid-ask spreads, brokerage, STT and lot sizes.
- **The Tata Motors demerger factor** uses the ex-date price ratio, which also removes that day's market move.
- **Backtest at index level;** the stock-level Monte Carlo is a current snapshot. Kupiec tests the number of exceptions, not their clustering.
- **GBM drift is the historical return,** so the expected-return figures inherit the survivorship bias; the volatility side is more reliable.
- **India VIX as option volatility:** VIX sits above at-the-money implied volatility and ignores the skew, so it overprices the calls a covered call sells. The scaled run uses one day's ratio (0.86); a historical series of at-the-money implied vols would be better.
- **Simplified option roll:** monthly rolls at calendar month-end rather than on the actual expiry (the last Tuesday of the month).
- **Options VaR** has one risk factor and lognormal moves, and holds volatility constant, so it ignores vega risk and fat tails.

## Next steps

- Point-in-time constituents to remove survivorship bias
- Covariance shrinkage (Ledoit–Wolf) and a turnover penalty for minimum variance
- EWMA or GARCH volatility for VaR, and the Christoffersen independence test
- A history of NSE at-the-money implied volatility to price the covered call without VIX
- Vega and volatility shocks in the options VaR

## Repository

```
├── app/                    Streamlit dashboard (reads the CSVs in app/data)
├── data/                   constituent list and NSE option quotes (the database is rebuilt by notebook 01)
├── sql/data_checks.sql     SQL data-quality checks
├── notebooks/
│   ├── 01_data_and_index_construction.ipynb
│   ├── 02_performance_and_risk.ipynb
│   ├── 03_monte_carlo_and_backtest.ipynb
│   └── 04_options_and_covered_calls.ipynb
├── images/                 charts
└── factsheet.md            one-page comparison of the three indices
```

## How to run

```bash
pip install -r requirements.txt
```
Run the notebooks in order (01 → 04). Notebook 01 downloads the data and builds `data/nifty50.db`. To rerun the NSE quote comparison in notebook 04, download the F&O UDiFF bhavcopy for 27-Nov-2026 from nseindia.com into `data/`; the filtered quotes it produces are already in the repo.

To run the dashboard locally:
```bash
streamlit run app/streamlit_app.py
```

**Tools:** Python (pandas, NumPy, SciPy, statsmodels, matplotlib, Plotly), SQLite, yfinance, Streamlit