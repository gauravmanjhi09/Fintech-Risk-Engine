- Built data loader (20 Nifty stocks + index, 2015 onwards, CSV cache).
- Explored data: COVID crash (-13.9%), 2024 election day and 2015 China day show up. Vol and zero-return checks OK.
- Built Portfolio class (value, weights, pnl_history) with 3 unit tests.
- Historical VaR and Expected Shortfall (95%, 99%) with tests.

## Dec 16

- Added parametric and Monte Carlo VaR. Compared 3 methods at 95% and 99%.

## Dec 16

- Added parametric and Monte Carlo VaR. Compared 3 methods at 95% and 99%.
- Finding: normal-based models overestimate at 95% and underestimate at 99% vs historical (fat tails).

- Backtested historical and parametric 99% VaR (500-day rolling window, 2449 days).
- Both had 29 breaches (1.18%), Kupiec p=0.37, neither rejected. Basel last 250d: hist yellow (5), param green (3).
- Note: Kupiec ignores clustering; consider Christoffersen test.

- Added breach chart (docs/backtest_historical.png). Breaches per year: <paste your result>.

- Breaches per year (hist 99%): 2018:4, 2019:4, 2020:11, 2021-23:0, 2024:4, 2025:1, 2026:5.
- 11 breaches in 2020 alone = Basel red zone for that year. Kupiec passed overall but hid the crisis clustering.
- Zero breaches 2021-23: 500d window kept 2020 crash in, so VaR was too conservative (slow to adapt).
- Motivation for regime detection (#2) and a Christoffersen independence test.

- Built FastAPI app (/health, /portfolio, /risk). Swagger UI works at /docs. 14 tests passing.

- Site live with feature #1: 5 models, model risk badge (MEDIUM, 30/100 at 99%), Kupiec + Christoffersen.
- Chart shows VaR plateau 2020-22 (500d window holds the crash): slow to adapt, motivates regimes.
- State pill is a crude vol-ratio (ELEVATED today); replace with HMM. Earlier "calm" inference from GARCH was wrong.

- After recalibration (LOW<20%, HIGH>38%): time at LOW/MEDIUM/HIGH = 35% / 40% / 25%. HIGH share is ~25% by construction (cut near the top quartile), so this shows the thresholds are usable, not that they work.

- Breach rate within 5d by disagreement level: LOW 4.0% (n=173), MEDIUM 3.6% (n=193), HIGH 8.9% (n=123). LOW~MEDIUM; only HIGH stands out (~2.3x).
- Interpretation: threshold alarm, not a graded dial. 25 breaches total, 2020-dominated, in-sample cut. Suggestive only.
- Feature #1 (model disagreement) DONE: 5 models, risk score, Christoffersen, validation study.

## Dec 18

- HMM (3 states, Nifty returns): CALM 58% (9% vol), STRESSED 41% (18%), CRISIS 1.6% (71%). March 2020 = 16 CRISIS + 5 STRESSED days of 21. Regimes look right. "STRESSED" is closer to "normal/active": consider renaming.
- Walk-forward race (99%, 2199 days): hist500 29 breaches (Christoffersen p=0.006), expanding 23 (passes both tests), regime-aware v1 50 (Kupiec rejected). All three had 10+ breaches in 2020.
- v1 flaw: conditioned on days IN today's regime instead of days FOLLOWING it, so shocks out of calm were never in the calm sample. Also caused test failure (VaR <= 0 on small biased samples). v2 fixes it, min_obs raised to 100.

- docs/regimes.png checked: March 2020 = pink block, 2017 = lime, 2020-21 rebound = coral, today = CALM (matches site pill). Fitted on full sample (descriptive); predictive claim rests on the walk-forward breach table.

## Dec 18

- Feature #4 risk attribution: component VaR (parametric, Euler decomposition; sums exactly to total), component ES (historical, tail days; sums exactly), what-if trade (before/after VaR+ES, standalone VaR, diversification benefit).
- Caveats: component VaR assumes normal returns; component ES at 99% rests on ~30 tail days (noisy).
- API: /api/attribution, /api/whatif. UI: web/attribution.js. 31 tests passing.

- Attribution (99%): SBIN weight 27.3% -> VaR share 39.2% (ES share 35.0%); ITC 11.0% -> 7.5%. Top-2 (SBIN+RELIANCE) = 54% of risk. Driver is SBIN's high vol (32%), not bank clustering (HDFC below its weight).
- What-if +500 HINDUNILVR: VaR +7.3% (+Rs 16.3k); standalone Rs 37.3k, so diversification benefit Rs 21.0k. Diversifier adds less risk than alone; it does not reduce it.
- What-if -1000 SBIN: VaR -16.4% (sold 13.6% of value).
- Caveats: component VaR parametric (ignores mean, so total 2.13L vs headline 2.08L); 99% ES share rests on ~30 tail days.

## Dec 18

- VaR walk (feature): parametric VaR (z\*sqrt(v'Cv)), 250d covariance. Change split into trades, price moves, volatility, correlation. Market causes use Shapley averaging over 6 orderings (order-independent); effects sum exactly to the change (tested).
- Limits: parametric not historical; trades need prev_positions via API (site has no position history); 250d window moves slowly.
- API: /api/varwalk. UI: web/varwalk.js. 38 tests passing.

- VaR walk verified (38 tests). Effects sum to the change on every walk.
- COVID walk (6 Mar -> 23 Mar 2020, 99%): VaR 78.2k -> 95.7k (+22%). Price moves -28.6k (positions shrank; mechanical), volatility +23.0k, correlation +23.0k. Correlation spike matched volatility: diversification failed in the crash.
- Sold-SBIN walk: trades effect -9.5k (-11%). Latest 1 month: +15.6k (+8.5%).
- Limits: Shapley split is a modelling choice; 250d window holds only ~12 crash days on 23 Mar 2020, so VaR still lags (plausible, not measured).

## Dec 20

- Historical replay (app/risk/replay.py): day-by-day re-run of regime (HMM fitted on pre-window data only), 5 VaR models, model risk level, VaR walk, realized P&L, breach flags (loss vs previous day's VaR) and a desk limit (1.25x opening VaR). Scenarios: COVID 2020, demonetisation 2016-17, election day 2024.
- No-look-ahead test: changing future prices leaves earlier frames identical.
- Assumptions to state: today's share counts held constant; HMM not refitted in window; limit illustrative; hypothetical, one portfolio, one episode.
- API: /api/replay, /api/replay/scenarios. UI: web/replay.js. 44 tests.

## Dec 20

- Replay (99%, constant share counts, HMM fitted pre-window, desk limit 1.25x opening VaR):
  COVID: worst day 23 Mar (-3.36L); regime CRISIS + HIGH disagreement first fired 28 Feb (15 trading days before) but on the same day as the first big breach (1.58L vs 0.74L forecast); 10 breaches, worst ~4x forecast (12 Mar); desk limit first breached 24 Mar, 1 day AFTER the worst day.
  Demonetisation: 0 breaches, 0 limit breaches, 31 CRISIS days with near-daily flips = false alarms.
  Election 2024: regime flip, HIGH disagreement and breach all on the shock day (no advance warning); 3 Jun STRESSED label likely the exit-poll rally (volatility, not direction).
- Caveats: model-risk thresholds calibrated on a sample including these windows (in-sample); HMM is out-of-sample; P&L scale differs from the Day 1 demo because share counts are held constant.
- Added "confirmed regime" (3 identical labels in a row, past data only) for the summary, log and 3D mood; raw label still shown. Rule chosen after seeing the flicker, not tuned.
