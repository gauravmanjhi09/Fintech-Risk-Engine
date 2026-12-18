"""Nifty price with HMM regimes shaded in the background."""
import matplotlib.pyplot as plt

from app.data.loader import load_prices
from app.risk.regime import fit_hmm, filter_regimes, REGIMES

prices = load_prices()
nifty = prices["^NSEI"]
r = nifty.pct_change().dropna()
probs = filter_regimes(fit_hmm(r.values * 100), r.values * 100)
labels = probs.argmax(axis=1)

colors = ["#D4FF3F", "#FF8A5B", "#FF2DA8"]
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(r.index, nifty.loc[r.index].values, color="black", linewidth=0.9)
start = 0
for i in range(1, len(labels) + 1):
    if i == len(labels) or labels[i] != labels[start]:
        ax.axvspan(r.index[start], r.index[i - 1], color=colors[labels[start]], alpha=0.35, linewidth=0)
        start = i
for c, n in zip(colors, REGIMES):
    ax.axvspan(r.index[0], r.index[0], color=c, alpha=0.5, label=n)
ax.set_title("Nifty 50 with HMM regimes (lime = calm, coral = stressed, pink = crisis)")
ax.legend(loc="upper left")
plt.tight_layout()
plt.savefig("docs/regimes.png", dpi=130)
print("saved docs/regimes.png")