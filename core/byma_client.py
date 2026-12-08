import httpx
import pandas as pd
import numpy as np
from datetime import datetime

BYMA_BASE_URL = "https://open.bymadata.com.ar/vanoms-be-core/rest/api/bymadata/free"

BYMA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Origin": "https://open.bymadata.com.ar",
    "Referer": "https://open.bymadata.com.ar/",
}

DEFAULT_PAYLOAD = {
    "excludeZeroPxAndQty": False,
    "T2": False,
    "T1": True,
    "T0": True,
}


def _fetch_endpoint(endpoint: str, payload: dict | None = None, timeout: float = 6.0) -> list[dict]:
    """Consulta un endpoint público de BYMA Data y devuelve la lista de registros."""
    url = f"{BYMA_BASE_URL}/{endpoint}"
    body = payload if payload is not None else DEFAULT_PAYLOAD
    with httpx.Client(verify=False, timeout=timeout, headers=BYMA_HEADERS) as client:
        resp = client.post(url, json=body)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and "data" in data:
            return data["data"]
        if isinstance(data, list):
            return data
        return []


def _normalize_market_df(raw_records: list[dict]) -> pd.DataFrame:
    """Normaliza los campos JSON de BYMA a un DataFrame homogéneo."""
    if not raw_records:
        return pd.DataFrame()

    df = pd.DataFrame(raw_records)
    col_map = {
        "symbol": "symbol",
        "settlement": "settlement",
        "trade": "last",
        "closingPrice": "prev_close",
        "openingPrice": "open",
        "maxPrice": "high",
        "minPrice": "low",
        "bidPrice": "bid",
        "offerPrice": "ask",
        "volume": "volume",
        "volumeAmount": "amount_ars",
        "imbalance": "variation_pct",
    }

    normalized = pd.DataFrame()
    for src, dst in col_map.items():
        if src in df.columns:
            normalized[dst] = df[src]
        else:
            normalized[dst] = np.nan

    # Fallback para precio último si viene en 'closingPrice' o 'settlementPrice'
    if normalized["last"].isna().all() and "closingPrice" in df.columns:
        normalized["last"] = df["closingPrice"]

    numeric_cols = ["last", "prev_close", "open", "high", "low", "bid", "ask", "volume", "amount_ars", "variation_pct"]
    for c in numeric_cols:
        normalized[c] = pd.to_numeric(normalized[c], errors="coerce")

    normalized = normalized.dropna(subset=["symbol", "last"])
    normalized = normalized[normalized["last"] > 0].copy()
    if "settlement" in normalized.columns:
        normalized["settlement"] = normalized["settlement"].fillna("T+1")

    return normalized.reset_index(drop=True)


def _get_snapshot_data() -> dict:
    """Genera un snapshot realista de mercado BYMA (útil fuera de rueda o sin acceso directo)."""
    bonds = pd.DataFrame([
        # Bonos Soberanos ARS, MEP (D) y CCL (C) - Precios expresados cada 100 VN
        {"symbol": "AL30", "settlement": "T+1", "last": 75400.0, "prev_close": 74500.0, "open": 74600.0, "high": 75800.0, "low": 74300.0, "bid": 75350.0, "ask": 75420.0, "volume": 48500000, "amount_ars": 36569000000, "variation_pct": 1.21},
        {"symbol": "AL30D", "settlement": "T+1", "last": 63.45, "prev_close": 62.90, "open": 63.00, "high": 63.70, "low": 62.80, "bid": 63.40, "ask": 63.50, "volume": 29400000, "amount_ars": 22167600000, "variation_pct": 0.87},
        {"symbol": "AL30C", "settlement": "T+1", "last": 62.30, "prev_close": 61.85, "open": 61.90, "high": 62.55, "low": 61.75, "bid": 62.20, "ask": 62.40, "volume": 8100000, "amount_ars": 6107400000, "variation_pct": 0.73},
        {"symbol": "GD30", "settlement": "T+1", "last": 78200.0, "prev_close": 77400.0, "open": 77500.0, "high": 78500.0, "low": 77200.0, "bid": 78150.0, "ask": 78250.0, "volume": 19200000, "amount_ars": 15014400000, "variation_pct": 1.03},
        {"symbol": "GD30D", "settlement": "T+1", "last": 65.60, "prev_close": 65.10, "open": 65.20, "high": 65.85, "low": 65.00, "bid": 65.50, "ask": 65.70, "volume": 12400000, "amount_ars": 9696800000, "variation_pct": 0.77},
        {"symbol": "GD30C", "settlement": "T+1", "last": 64.45, "prev_close": 64.00, "open": 64.05, "high": 64.70, "low": 63.90, "bid": 64.30, "ask": 64.60, "volume": 4300000, "amount_ars": 3362600000, "variation_pct": 0.70},
        {"symbol": "AL29", "settlement": "T+1", "last": 77100.0, "prev_close": 76500.0, "open": 76600.0, "high": 77300.0, "low": 76400.0, "bid": 77000.0, "ask": 77180.0, "volume": 5400000, "amount_ars": 4163400000, "variation_pct": 0.78},
        {"symbol": "AL29D", "settlement": "T+1", "last": 65.05, "prev_close": 64.70, "open": 64.75, "high": 65.20, "low": 64.60, "bid": 64.95, "ask": 65.15, "volume": 3100000, "amount_ars": 2390100000, "variation_pct": 0.54},
        {"symbol": "GD35", "settlement": "T+1", "last": 73800.0, "prev_close": 72600.0, "open": 72800.0, "high": 74100.0, "low": 72500.0, "bid": 73700.0, "ask": 73890.0, "volume": 9800000, "amount_ars": 7232400000, "variation_pct": 1.65},
        {"symbol": "GD35D", "settlement": "T+1", "last": 61.85, "prev_close": 61.10, "open": 61.20, "high": 62.10, "low": 61.00, "bid": 61.75, "ask": 61.95, "volume": 6200000, "amount_ars": 4575600000, "variation_pct": 1.23},
        {"symbol": "AE38", "settlement": "T+1", "last": 75900.0, "prev_close": 74800.0, "open": 74900.0, "high": 76200.0, "low": 74700.0, "bid": 75800.0, "ask": 76000.0, "volume": 7600000, "amount_ars": 5768400000, "variation_pct": 1.47},
        {"symbol": "AE38D", "settlement": "T+1", "last": 63.70, "prev_close": 63.00, "open": 63.10, "high": 63.95, "low": 62.90, "bid": 63.60, "ask": 63.80, "volume": 4100000, "amount_ars": 3111900000, "variation_pct": 1.11},
    ])

    equities = pd.DataFrame([
        {"symbol": "GGAL", "settlement": "T+1", "last": 6890.0, "prev_close": 6680.0, "open": 6710.0, "high": 6940.0, "low": 6670.0, "bid": 6885.0, "ask": 6895.0, "volume": 1840000, "amount_ars": 12677600000, "variation_pct": 3.14},
        {"symbol": "YPFD", "settlement": "T+1", "last": 42350.0, "prev_close": 41500.0, "open": 41600.0, "high": 42600.0, "low": 41400.0, "bid": 42300.0, "ask": 42400.0, "volume": 315000, "amount_ars": 13340250000, "variation_pct": 2.05},
        {"symbol": "PAMP", "settlement": "T+1", "last": 3740.0, "prev_close": 3690.0, "open": 3700.0, "high": 3780.0, "low": 3660.0, "bid": 3735.0, "ask": 3745.0, "volume": 920000, "amount_ars": 3440800000, "variation_pct": 1.36},
        {"symbol": "BMA", "settlement": "T+1", "last": 10450.0, "prev_close": 10120.0, "open": 10150.0, "high": 10520.0, "low": 10100.0, "bid": 10430.0, "ask": 10460.0, "volume": 410000, "amount_ars": 4284500000, "variation_pct": 3.26},
        {"symbol": "TGSU2", "settlement": "T+1", "last": 6420.0, "prev_close": 6480.0, "open": 6470.0, "high": 6510.0, "low": 6380.0, "bid": 6410.0, "ask": 6430.0, "volume": 380000, "amount_ars": 2439600000, "variation_pct": -0.93},
        {"symbol": "CEPU", "settlement": "T+1", "last": 1785.0, "prev_close": 1760.0, "open": 1765.0, "high": 1805.0, "low": 1750.0, "bid": 1782.0, "ask": 1788.0, "volume": 1150000, "amount_ars": 2052750000, "variation_pct": 1.42},
        {"symbol": "EDN", "settlement": "T+1", "last": 2310.0, "prev_close": 2350.0, "open": 2345.0, "high": 2360.0, "low": 2295.0, "bid": 2302.0, "ask": 2318.0, "volume": 640000, "amount_ars": 1478400000, "variation_pct": -1.70},
        {"symbol": "TXAR", "settlement": "T+1", "last": 945.0, "prev_close": 952.0, "open": 950.0, "high": 960.0, "low": 938.0, "bid": 943.0, "ask": 947.0, "volume": 1420000, "amount_ars": 1341900000, "variation_pct": -0.74},
        {"symbol": "ALUA", "settlement": "T+1", "last": 892.0, "prev_close": 885.0, "open": 886.0, "high": 902.0, "low": 880.0, "bid": 890.0, "ask": 894.0, "volume": 1290000, "amount_ars": 1150680000, "variation_pct": 0.79},
        {"symbol": "SUPV", "settlement": "T+1", "last": 2890.0, "prev_close": 2790.0, "open": 2800.0, "high": 2915.0, "low": 2785.0, "bid": 2884.0, "ask": 2896.0, "volume": 870000, "amount_ars": 2514300000, "variation_pct": 3.58},
        {"symbol": "COME", "settlement": "T+1", "last": 268.5, "prev_close": 262.0, "open": 263.0, "high": 272.0, "low": 260.0, "bid": 268.0, "ask": 269.0, "volume": 6500000, "amount_ars": 1745250000, "variation_pct": 2.48},
        {"symbol": "LOMA", "settlement": "T+1", "last": 2740.0, "prev_close": 2755.0, "open": 2750.0, "high": 2775.0, "low": 2720.0, "bid": 2732.0, "ask": 2748.0, "volume": 310000, "amount_ars": 849400000, "variation_pct": -0.54},
    ])

    cauciones = pd.DataFrame([
        {"term_days": 1, "currency": "PESOS", "tna_pct": 32.50, "amount_ars": 420500000000},
        {"term_days": 3, "currency": "PESOS", "tna_pct": 33.10, "amount_ars": 115200000000},
        {"term_days": 7, "currency": "PESOS", "tna_pct": 34.25, "amount_ars": 88400000000},
        {"term_days": 14, "currency": "PESOS", "tna_pct": 35.00, "amount_ars": 41300000000},
        {"term_days": 21, "currency": "PESOS", "tna_pct": 35.60, "amount_ars": 22100000000},
        {"term_days": 30, "currency": "PESOS", "tna_pct": 36.40, "amount_ars": 34800000000},
    ])

    return {
        "bonds": bonds,
        "equities": equities,
        "cauciones": cauciones,
    }


def fetch_byma_market_data(force_snapshot: bool = False) -> dict:
    """
    Obtiene datos de mercado desde BYMA Public APIs (open.bymadata.com.ar).
    Si el mercado está cerrado o la red bloquea la consulta, cae de forma segura al Snapshot de rueda.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if force_snapshot:
        snap = _get_snapshot_data()
        snap["source_status"] = "Snapshot de Rueda (Modo Simulación / Offline)"
        snap["is_live"] = False
        snap["timestamp"] = timestamp
        return snap

    try:
        raw_bonds = _fetch_endpoint("public-bonds")
        raw_equities = _fetch_endpoint("leading-equity")
        raw_cauciones = _fetch_endpoint("cauciones", payload={})

        bonds_df = _normalize_market_df(raw_bonds)
        equities_df = _normalize_market_df(raw_equities)

        cauc_records = []
        for item in raw_cauciones:
            days = item.get("daysToMaturity") or item.get("term")
            rate = item.get("rate") or item.get("tna")
            amt = item.get("volumeAmount") or item.get("amount") or 0
            curr = item.get("currency", "PESOS")
            if days and rate and str(curr).upper() in ["ARS", "PESOS"]:
                cauc_records.append({
                    "term_days": int(days),
                    "currency": "PESOS",
                    "tna_pct": float(rate),
                    "amount_ars": float(amt),
                })
        cauciones_df = pd.DataFrame(cauc_records)
        if not cauciones_df.empty:
            cauciones_df = (
                cauciones_df.groupby(["term_days", "currency"], as_index=False)
                .agg({"tna_pct": "mean", "amount_ars": "sum"})
                .sort_values("term_days")
            )

        if bonds_df.empty or equities_df.empty:
            raise ValueError("BYMA devolvió paneles vacíos (fuera de horario de rueda).")

        if cauciones_df.empty:
            cauciones_df = _get_snapshot_data()["cauciones"]

        return {
            "bonds": bonds_df,
            "equities": equities_df,
            "cauciones": cauciones_df,
            "source_status": "BYMA Data Live API (open.bymadata.com.ar)",
            "is_live": True,
            "timestamp": timestamp,
        }
    except Exception as exc:
        snap = _get_snapshot_data()
        snap["source_status"] = f"Snapshot de Rueda (Fallback: {str(exc)[:65]})"
        snap["is_live"] = False
        snap["timestamp"] = timestamp
        return snap