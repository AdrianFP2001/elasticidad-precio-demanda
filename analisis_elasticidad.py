"""
Elasticidad precio-demanda del zumo de naranja refrigerado
Datos de scanner de Dominick's Finer Foods (Kilts Center, Univ. de Chicago Booth)

El objetivo no es correr una regresión log-log —eso son cuatro líneas— sino
estimar una elasticidad que se pueda DEFENDER. El precio y la cantidad se
determinan a la vez (oferta y demanda se cruzan), así que un OLS ingenuo de
log(Q) sobre log(P) no da la elasticidad de demanda: da una mezcla de oferta y
demanda. Para identificarla hace falta un instrumento que mueva el precio pero
no la cantidad salvo a través del precio.

Aquí se montan y comparan DOS identificaciones:
  1. IV de coste  : el precio mayorista (whprice) como cost-shifter. Desplaza el
                    precio por el lado de la oferta y, en principio, no entra en
                    la demanda del consumidor. Es la exclusión más limpia.
  2. IV de promoción: la promoción como price-shifter. Más frágil, porque las
                    promociones suelen venir con folleto/expositor que mueven la
                    demanda directamente (viola la exclusión).

La gracia del ejercicio es justo que las dos NO coinciden, y razonar por qué.

Marco metodológico: Compendio Econométrico v4 (A.F. Pastor).
Requisitos: pandas, numpy, pyhdfe, linearmodels, matplotlib.
Fuente del dato: acknowledgement obligatorio al James M. Kilts Center for
Marketing, University of Chicago Booth School of Business.
"""

import pandas as pd
import numpy as np
import pyhdfe
from linearmodels.iv import IV2SLS
import warnings
warnings.filterwarnings("ignore")

# --- Datos --------------------------------------------------------------------
# Extracto público de la categoría de zumo refrigerado (DFF). Columnas usadas:
#   move   -> unidades vendidas          (Q)
#   reprice-> precio minorista           (P)
#   whprice-> precio mayorista           (instrumento de coste)
#   prom   -> 1 si hay promoción         (instrumento de promoción)
#   upc / store / week / unibranddff -> efectos fijos y submuestras
URL = ("https://raw.githubusercontent.com/yanexerciss/"
       "customer-choice-model/master/refre_juice_sales.csv")
df = pd.read_csv(URL)
n0 = len(df)

# --- Limpieza (declarada explícitamente, como manda el compendio) -------------
# Se conservan los loss-leaders reales (precio < coste, ~6% de los casos) porque
# son parte del fenómeno; solo se eliminan ratios precio/coste implausibles
# (errores de grabación) y precios/costes por debajo de 0,10.
df = df[(df["move"] > 0) & (df["reprice"] >= 0.10) & (df["whprice"] >= 0.10)].copy()
ratio = df["reprice"] / df["whprice"]
df = df[(ratio >= 0.2) & (ratio <= 6)].copy()
print(f"Filas: {n0} -> {len(df)} tras limpieza "
      f"({n0 - len(df)} eliminadas, {100 * (n0 - len(df)) / n0:.2f}%)")

df["logQ"] = np.log(df["move"])
df["logP"] = np.log(df["reprice"])
df["logW"] = np.log(df["whprice"])
df["promo"] = df["prom"].astype(float)


# --- Utilidades ---------------------------------------------------------------
def absorb(data, cols, fe=("upc", "week", "store")):
    """Absorbe efectos fijos de alta dimensión por dentro-transformación."""
    ids = data[list(fe)].to_numpy()
    alg = pyhdfe.create(ids, drop_singletons=False)
    out = alg.residualize(data[cols].to_numpy())
    return pd.DataFrame(out, columns=[c + "_r" for c in cols], index=data.index)


def iv(data, instrument, label, fe=("upc", "week", "store")):
    """2SLS con FE absorbidos y errores clúster por tienda.
    Devuelve la elasticidad, su IC y el F de primera etapa (diagnóstico de
    instrumento débil, en la línea de Montiel Olea-Pflueger)."""
    R = absorb(data, ["logQ", "logP", instrument], fe)
    R["const"] = 1.0
    clusters = data["store"].values
    m = IV2SLS(R["logQ_r"], R[["const"]], R["logP_r"], R[instrument + "_r"]).fit(
        cov_type="clustered", clusters=clusters)
    b, se = m.params["logP_r"], m.std_errors["logP_r"]
    # Primera etapa robusta: con un solo instrumento, F = t^2
    fs = IV2SLS(R["logP_r"], R[["const", instrument + "_r"]], None, None).fit(
        cov_type="clustered", clusters=clusters)
    F = (fs.params[instrument + "_r"] / fs.std_errors[instrument + "_r"]) ** 2
    return {"spec": label, "elast": b, "se": se,
            "ci_lo": b - 1.96 * se, "ci_hi": b + 1.96 * se,
            "first_stage_F": F, "n": int(m.nobs)}


def ols(data, fe=("upc", "week", "store")):
    R = absorb(data, ["logQ", "logP"], fe)
    R["const"] = 1.0
    m = IV2SLS(R["logQ_r"], R[["const", "logP_r"]], None, None).fit(
        cov_type="clustered", clusters=data["store"].values)
    b, se = m.params["logP_r"], m.std_errors["logP_r"]
    return {"spec": "OLS (sesgado)", "elast": b, "se": se,
            "ci_lo": b - 1.96 * se, "ci_hi": b + 1.96 * se,
            "first_stage_F": np.nan, "n": int(m.nobs)}


# --- Resultado principal ------------------------------------------------------
main = pd.DataFrame([
    ols(df),
    iv(df, "logW", "IV coste (mayorista)"),
    iv(df, "promo", "IV promoción"),
])
pd.set_option("display.float_format", lambda x: f"{x:.3f}")
print("\n=== PRINCIPAL (FE producto+tienda+semana; clúster tienda) ===")
print(main[["spec", "elast", "se", "ci_lo", "ci_hi", "first_stage_F", "n"]]
      .to_string(index=False))

# --- Robustez 1: variación de efectos fijos (IV coste) ------------------------
print("\n=== ROBUSTEZ 1 - IV coste bajo distintos efectos fijos ===")
rob = [iv(df, "logW", lab, fe) for fe, lab in [
    (("upc",), "solo producto"),
    (("upc", "week"), "producto+semana"),
    (("upc", "week", "store"), "producto+semana+tienda")]]
print(pd.DataFrame(rob)[["spec", "elast", "se", "first_stage_F", "n"]]
      .to_string(index=False))

# --- Robustez 2: elasticidad por marca (IV coste) -----------------------------
# El F de primera etapa se reporta por marca. Solo HH cae en instrumento débil
# (F<10): su coste apenas varía y su estimación no es interpretable. Las marcas
# con menor cuota (FLORIDA, DOM) tienen F fuerte y salen mucho más elásticas.
print("\n=== ROBUSTEZ 2 - Elasticidad por marca (IV coste) ===")
bm = []
for b in ["TROP", "MMAID", "HH", "DOM", "FLORIDA", "FLDAGOLD"]:
    sub = df[df["unibranddff"] == b]
    if sub["upc"].nunique() >= 2 and len(sub) > 2000:
        x = iv(sub, "logW", b)
        x["débil?"] = "SÍ (F<10)" if x["first_stage_F"] < 10 else ""
        bm.append(x)
bmd = pd.DataFrame(bm)
print(bmd[["spec", "elast", "se", "first_stage_F", "n", "débil?"]]
      .to_string(index=False))

main.to_csv("resultados_elasticidad.csv", index=False)
bmd.drop(columns=["débil?"]).to_csv("resultados_por_marca.csv", index=False)
print("\n[guardados resultados_elasticidad.csv y resultados_por_marca.csv]")
