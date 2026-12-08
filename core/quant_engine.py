import pandas as pd
import numpy as np


def compute_implicit_fx(bonds_df: pd.DataFrame, settlement: str = "T+1") -> pd.DataFrame:
    """
    Cruza especies en ARS contra sus contrapartes D (MEP) y C (CCL)
    para calcular tipos de cambio implícitos y spreads de arbitraje.
    """
    df = bonds_df[bonds_df["settlement"] == settlement].copy()
    if df.empty:
        df = bonds_df.copy()

    # Agrupar por símbolo tomando el último precio y volumen
    df = df.groupby("symbol", as_index=False).agg({
        "last": "last",
        "volume": "sum",
        "amount_ars": "sum",
    })

    price_map = dict(zip(df["symbol"], df["last"]))
    vol_map = dict(zip(df["symbol"], df["volume"]))

    # Detectar tickers base en ARS (ej: AL30, GD30, AL29, GD35, AE38, GD41)
    base_tickers = [
        sym for sym in price_map.keys()
        if not sym.endswith("D") and not sym.endswith("C") and len(sym) <= 5
    ]

    rows = []
    for base in sorted(base_tickers):
        ars_px = price_map.get(base)
        d_sym = f"{base}D"
        c_sym = f"{base}C"

        d_px = price_map.get(d_sym)
        c_px = price_map.get(c_sym)

        mep_fx = round(ars_px / d_px, 2) if (ars_px and d_px and d_px > 0) else np.nan
        ccl_fx = round(ars_px / c_px, 2) if (ars_px and c_px and c_px > 0) else np.nan
        canje_pct = round(((ccl_fx / mep_fx) - 1) * 100, 2) if (pd.notna(mep_fx) and pd.notna(ccl_fx) and mep_fx > 0) else np.nan

        if pd.notna(mep_fx) or pd.notna(ccl_fx):
            rows.append({
                "Bono Base": base,
                "Precio ARS": round(ars_px, 2),
                "Precio MEP (D)": round(d_px, 2) if pd.notna(d_px) else None,
                "Dólar MEP ($)": mep_fx if pd.notna(mep_fx) else None,
                "Precio CCL (C)": round(c_px, 2) if pd.notna(c_px) else None,
                "Dólar CCL ($)": ccl_fx if pd.notna(ccl_fx) else None,
                "Canje CCL/MEP (%)": canje_pct if pd.notna(canje_pct) else None,
                "Volumen ARS": int(vol_map.get(base, 0)),
            })

    fx_df = pd.DataFrame(rows)
    if not fx_df.empty and "Dólar MEP ($)" in fx_df.columns:
        valid_mep = fx_df["Dólar MEP ($)"].dropna()
        if not valid_mep.empty:
            avg_mep = valid_mep.mean()
            fx_df["Desvío vs Promedio MEP (%)"] = (((fx_df["Dólar MEP ($)"] / avg_mep) - 1) * 100).round(2)

    return fx_df


def enrich_equity_screener(equities_df: pd.DataFrame) -> pd.DataFrame:
    """
    Enriquece el panel de acciones con indicadores cuantitativos de liquidez y momentum intradiario:
    - Spread Bid-Ask (%)
    - IBS (Internal Bar Strength): posición del precio último dentro del rango [Low, High]
    - Rango Intradiario (%)
    """
    df = equities_df.copy()
    if df.empty:
        return df

    # Spread Bid-Ask (%) como proxy de liquidez y fricción de ejecución
    df["spread_bid_ask_pct"] = np.where(
        (df["bid"] > 0) & (df["ask"] > 0),
        ((df["ask"] - df["bid"]) / df["bid"]) * 100,
        np.nan,
    ).round(3)

    # Rango Intradiario (%)
    df["intraday_range_pct"] = np.where(
        (df["low"] > 0) & (df["high"] >= df["low"]),
        ((df["high"] - df["low"]) / df["low"]) * 100,
        0.0,
    ).round(2)

    # IBS (Internal Bar Strength): 0% = en mínimos del día, 100% = en máximos del día
    denom = df["high"] - df["low"]
    df["ibs_pct"] = np.where(
        denom > 0,
        ((df["last"] - df["low"]) / denom) * 100,
        50.0,
    ).clip(0, 100).round(1)

    # Señal cuantitativa rápida basada en variación e IBS
    conditions = [
        (df["variation_pct"] >= 1.5) & (df["ibs_pct"] >= 70),
        (df["variation_pct"] <= -1.0) & (df["ibs_pct"] <= 30),
        (df["variation_pct"] > 0) & (df["ibs_pct"] < 40),
    ]
    choices = [
        "🟢 Momentum Alcista (Cierre en Máximos)",
        "🔴 Presión Vendedora (Cierre en Mínimos)",
        "🟡 Toma de Ganancias Intradiaria",
    ]
    df["señal_quant"] = np.select(conditions, choices, default="⚪ Neutral / Consolidación")

    return df.sort_values("amount_ars", ascending=False).reset_index(drop=True)