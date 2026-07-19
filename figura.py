"""Figura del README: comparación de identificaciones y heterogeneidad por marca.
Lee los CSV que produce analisis_elasticidad.py."""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res = pd.read_csv("resultados_elasticidad.csv")
bmd = (pd.read_csv("resultados_por_marca.csv")
         .sort_values("elast", key=lambda s: s.abs())
         .reset_index(drop=True))

plt.rcParams.update({"font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 130,
                     "font.family": "DejaVu Sans"})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))

# --- Panel 1: misma base, tres identificaciones -------------------------------
labels = ["OLS\n(sesgado)", "IV coste\n(mayorista)", "IV promoción"]
colors = ["#B0B0B0", "#1B7837", "#C77CFF"]
y = np.arange(len(res))[::-1]
for i, row in res.iterrows():
    ax1.plot([row.ci_lo, row.ci_hi], [y[i]] * 2, color=colors[i], lw=3,
             solid_capstyle="round", alpha=0.85)
    ax1.scatter([row.elast], [y[i]], color=colors[i], s=90, zorder=3,
                edgecolor="white", linewidth=1.5)
    ax1.text(row.elast, y[i] + 0.18, f"{row.elast:.2f}", ha="center",
             va="bottom", fontweight="bold", color=colors[i])
ax1.set_yticks(y); ax1.set_yticklabels(labels)
iv_cost = res.loc[res.spec.str.contains("coste"), "elast"].iloc[0]
ax1.axvline(iv_cost, color="#1B7837", ls=":", lw=1, alpha=0.5)
ax1.set_xlabel("Elasticidad precio-demanda estimada")
ax1.set_title("Zumo de naranja refrigerado (Dominick\u2019s)\n"
              "Misma base, tres identificaciones",
              fontweight="bold", loc="left", fontsize=12)
ax1.invert_xaxis(); ax1.margins(y=0.25)

# --- Panel 2: heterogeneidad por marca (IV coste) -----------------------------
yb = np.arange(len(bmd))[::-1]
for i, row in bmd.iterrows():
    weak = row.first_stage_F < 10
    c = "#D9A441" if weak else "#1B7837"
    ax2.plot([row.elast - 1.96 * row.se, row.elast + 1.96 * row.se], [yb[i]] * 2,
             color=c, lw=3, solid_capstyle="round", alpha=0.5 if weak else 0.85)
    ax2.scatter([row.elast], [yb[i]], color=c, s=80, zorder=3,
                edgecolor="white", linewidth=1.5)
    tag = "  \u26a0 instrumento débil" if weak else ""
    ax2.text(row.elast, yb[i] + 0.2, f"{row.elast:.1f}{tag}", ha="center",
             va="bottom", fontsize=9, color=c,
             fontweight="normal" if weak else "bold")
ax2.set_yticks(yb); ax2.set_yticklabels(bmd.spec)
ax2.set_xlabel("Elasticidad por marca (IV coste)")
ax2.set_title("Heterogeneidad por marca\n"
              "Menor cuota, más elasticidad; HH no identificada",
              fontweight="bold", loc="left", fontsize=12)
ax2.invert_xaxis(); ax2.margins(y=0.22)

fig.tight_layout()
fig.savefig("elasticidad_resultados.png", bbox_inches="tight", facecolor="white")
print("figura guardada")
