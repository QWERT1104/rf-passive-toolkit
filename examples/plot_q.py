"""Run from the repository root after installing the plot extra."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rf_passive_toolkit import analyze

src = Path(__file__).resolve().parent
fig, axes = plt.subplots(1, 2, figsize=(10, 3.3), layout="constrained")
for ax, name, title, color in zip(
    axes, ("capacitor", "inductor"), ("100 fF  /  2 Ω", "300 pH  /  1 Ω"),
    ("#006f73", "#a54120")
):
    rows = analyze(src / f"{name}.s2p", name, [1, 2])
    ghz = [r["frequency_hz"] / 1e9 for r in rows]
    q = [r["q"] for r in rows]
    ax.plot(ghz, q, color=color, lw=2.2, marker="o", markersize=7)
    ax.set(xlabel="Frequency (GHz)", ylabel="Series Q", xticks=ghz, xlim=(0, 23),
           ylim=(0, max(q)*1.18))
    for x, y in zip(ghz, q):
        offset = (-8, 7) if name == "inductor" else (5, 7)
        ax.annotate(f"{y:.1f}", (x, y), xytext=offset, textcoords="offset points", color=color)
    ax.set_title(f"{name.title()}    {title}", loc="left", color=color, fontweight="bold")
    ax.grid(axis="y", color="#dde5e8")
    ax.spines[["right", "top"]].set_visible(False)
fig.savefig("q-sweeps.png", dpi=150)

