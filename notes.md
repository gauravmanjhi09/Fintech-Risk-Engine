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
