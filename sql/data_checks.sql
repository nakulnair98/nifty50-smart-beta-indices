-- 1. Coverage: rows and date range per ticker
SELECT ticker, COUNT(close) AS n_days, MIN(date) AS first_date, MAX(date) AS last_date
FROM prices
WHERE close IS NOT NULL
GROUP BY ticker
ORDER BY n_days;

-- 2. Bad values: missing or non-positive prices
SELECT ticker, date, close, adj_close
FROM prices
WHERE close IS NULL OR close <= 0 OR adj_close IS NULL OR adj_close <= 0;

-- 3. Days a stock traded but the benchmark did not
SELECT date, COUNT(*) AS n_stocks
FROM prices
WHERE ticker <> '^NSEI'
  AND date NOT IN (SELECT date FROM prices WHERE ticker = '^NSEI')
GROUP BY date;

-- 4. Extreme daily moves (> 20%): check for splits, bonuses, demergers
SELECT ticker, date, ROUND(daily_ret, 4) AS daily_ret
FROM (
    SELECT ticker, date,
           close / LAG(close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS daily_ret
    FROM prices
)
WHERE ABS(daily_ret) > 0.20
ORDER BY ABS(daily_ret) DESC;