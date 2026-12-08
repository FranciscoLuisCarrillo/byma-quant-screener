import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from core.byma_client import fetch_byma_market_data
from core.quant_engine import compute_implicit_fx, enrich_equity_screener

st.set_page_config(
    page_title="BYMA Quant Screener & Monitor de Arbitraje",
    page_icon="📈",
    layout="wide",
)

st.title("📈 BYMA Quant Screener & Monitor de Arbitraje")
st.caption(
    "Monitor cuantitativo de mercado argentino: Dólar Implícito (MEP/CCL), detección de arbitrajes, liquidez (Spread Bid-Ask) y curva de cauciones."
)

# --- SIDEBAR: Control de Fuente de Datos ---
with st.sidebar:
    st.header("1. Conexión de Mercado")
    force_snapshot = st.toggle(
        "Forzar Modo Snapshot (Offline / Demo)",
        value=False,
        help="Si está desactivado, intenta consultar open.bymadata.com.ar en vivo y usa Snapshot automáticamente si la rueda está cerrada.",
    )
    refresh_btn = st.button("🔄 Actualizar Cotizaciones", use_container_width=True)

    if refresh_btn or "market_data" not in st.session_state or st.session_state.get("last_mode") != force_snapshot:
        st.session_state["last_mode"] = force_snapshot
        st.session_state["market_data"] = fetch_byma_market_data(force_snapshot=force_snapshot)

    market_data = st.session_state["market_data"]

    if market_data["is_live"]:
        st.success(f"🟢 {market_data['source_status']}")
    else:
        st.warning(f"🟡 {market_data['source_status']}")

    st.caption(f"Última sincronización: `{market_data['timestamp']}`")

    st.divider()
    st.header("2. Filtros del Screener")
    min_var = st.slider("Variación Diaria Mínima (%)", -10.0, 10.0, -10.0, step=0.5)
    max_spread = st.slider("Spread Bid-Ask Máximo (%)", 0.05, 5.0, 2.0, step=0.05)
    signal_filter = st.multiselect(
        "Filtrar por Señal Quant",
        options=[
            "🟢 Momentum Alcista (Cierre en Máximos)",
            "🔴 Presión Vendedora (Cierre en Mínimos)",
            "🟡 Toma de Ganancias Intradiaria",
            "⚪ Neutral / Consolidación",
        ],
        default=[],
        placeholder="Todas las señales",
    )

# --- PROCESAMIENTO CUANTITATIVO ---
bonds_df: pd.DataFrame = market_data["bonds"]
equities_df: pd.DataFrame = enrich_equity_screener(market_data["equities"])
cauciones_df: pd.DataFrame = market_data["cauciones"]
fx_df: pd.DataFrame = compute_implicit_fx(bonds_df, settlement="T+1")

# --- KPIs SUPERIORES ---
al30_mep = fx_df.loc[fx_df["Bono Base"] == "AL30", "Dólar MEP ($)"].values
mep_ref = f"${al30_mep[0]:,.2f}" if len(al30_mep) > 0 and pd.notna(al30_mep[0]) else (
    f"${fx_df['Dólar MEP ($)'].mean():,.2f}" if not fx_df.empty and fx_df["Dólar MEP ($)"].notna().any() else "N/A"
)

al30_ccl = fx_df.loc[fx_df["Bono Base"] == "AL30", "Dólar CCL ($)"].values
ccl_ref = f"${al30_ccl[0]:,.2f}" if len(al30_ccl) > 0 and pd.notna(al30_ccl[0]) else (
    f"${fx_df['Dólar CCL ($)'].mean():,.2f}" if not fx_df.empty and fx_df["Dólar CCL ($)"].notna().any() else "N/A"
)

arb_spread = 0.0
if not fx_df.empty and fx_df["Dólar MEP ($)"].dropna().shape[0] >= 2:
    arb_spread = round(fx_df["Dólar MEP ($)"].max() - fx_df["Dólar MEP ($)"].min(), 2)

tna_1d = cauciones_df.loc[cauciones_df["term_days"] == 1, "tna_pct"].values
cauc_ref = f"{tna_1d[0]:.2f}%" if len(tna_1d) > 0 else (
    f"{cauciones_df['tna_pct'].iloc[0]:.2f}%" if not cauciones_df.empty else "N/A"
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Dólar MEP Implícito (AL30)", mep_ref)
k2.metric("Dólar CCL Implícito (AL30)", ccl_ref)
k3.metric("Spread Arbitraje Bonos MEP", f"${arb_spread:,.2f}", "Máx vs Mín curva")
k4.metric("Caución Colocadora (1 día)", cauc_ref, "TNA Pesos")

st.divider()

# --- PESTAÑAS DE ANÁLISIS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "💱 Dólar Implícito & Arbitrajes",
    "📊 Screener Panel Líder",
    "🏦 Curva de Cauciones",
    "🗂️ Datos Crudos & Exportar",
])

with tab1:
    if fx_df.empty:
        st.info("No hay suficientes pares ARS/USD disponibles para calcular implícitos en este momento.")
    else:
        col_t, col_g = st.columns([1.3, 1])
        with col_t:
            st.markdown("#### Matriz de Tipos de Cambio Implícitos (Liquidación T+1)")
            st.dataframe(fx_df, use_container_width=True, hide_index=True)

            valid_mep = fx_df.dropna(subset=["Dólar MEP ($)"])
            if len(valid_mep) >= 2:
                cheapest = valid_mep.loc[valid_mep["Dólar MEP ($)"].idxmin()]
                richest = valid_mep.loc[valid_mep["Dólar MEP ($)"].idxmax()]
                st.info(
                    f"💡 **Oportunidad de Arbitraje MEP:** Comprar dólares vía **{cheapest['Bono Base']}** "
                    f"(`$${cheapest['Dólar MEP ($)']:.2f}`) vs. vender vía **{richest['Bono Base']}** "
                    f"(`$${richest['Dólar MEP ($)']:.2f}`) representa una brecha de **$${arb_spread:.2f}** por dólar."
                )

        with col_g:
            st.markdown("#### Comparativa MEP vs CCL por Especie")
            melted = fx_df.melt(
                id_vars=["Bono Base"],
                value_vars=[c for c in ["Dólar MEP ($)", "Dólar CCL ($)"] if c in fx_df.columns],
                var_name="Tipo",
                value_name="Cotización",
            ).dropna()

            fig_fx = px.bar(
                melted,
                x="Bono Base",
                y="Cotización",
                color="Tipo",
                barmode="group",
                text_auto=".1f",
                template="plotly_dark",
            )
            fig_fx.update_layout(yaxis_range=[melted["Cotización"].min() * 0.97, melted["Cotización"].max() * 1.02])
            st.plotly_chart(fig_fx, use_container_width=True)

with tab2:
    if equities_df.empty:
        st.info("Sin datos de renta variable disponibles.")
    else:
        filtered_eq = equities_df[
            (equities_df["variation_pct"] >= min_var)
            & ((equities_df["spread_bid_ask_pct"].isna()) | (equities_df["spread_bid_ask_pct"] <= max_spread))
        ].copy()

        if signal_filter:
            filtered_eq = filtered_eq[filtered_eq["señal_quant"].isin(signal_filter)]

        st.markdown(f"#### Panel Líder Filtrado ({len(filtered_eq)} de {len(equities_df)} especies)")
        display_cols = [
            "symbol", "last", "variation_pct", "bid", "ask",
            "spread_bid_ask_pct", "intraday_range_pct", "ibs_pct", "señal_quant", "amount_ars"
        ]
        st.dataframe(
            filtered_eq[display_cols].rename(columns={
                "symbol": "Ticker",
                "last": "Último ($)",
                "variation_pct": "Var %",
                "bid": "Compra (Bid)",
                "ask": "Venta (Ask)",
                "spread_bid_ask_pct": "Spread %",
                "intraday_range_pct": "Rango Día %",
                "ibs_pct": "Posición Rango (IBS %)",
                "señal_quant": "Señal Cuantitativa",
                "amount_ars": "Monto Operado ($)",
            }),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### Mapa de Momentum vs. Fuerza Intradiaria (IBS)")
        fig_scatter = px.scatter(
            filtered_eq,
            x="variation_pct",
            y="ibs_pct",
            size="amount_ars",
            color="señal_quant",
            text="symbol",
            labels={
                "variation_pct": "Variación Diaria (%)",
                "ibs_pct": "Posición en Rango Intradiario — IBS (%)",
                "señal_quant": "Señal",
            },
            template="plotly_dark",
        )
        fig_scatter.update_traces(textposition="top center")
        fig_scatter.add_hline(y=50, line_dash="dash", line_color="gray")
        fig_scatter.add_vline(x=0, line_dash="dash", line_color="gray")
        st.plotly_chart(fig_scatter, use_container_width=True)

with tab3:
    if cauciones_df.empty:
        st.info("No hay datos de cauciones disponibles.")
    else:
        c1, c2 = st.columns([1.4, 1])
        with c1:
            st.markdown("#### Estructura Temporal de Tasas (Curva TNA %)")
            fig_curve = go.Figure()
            fig_curve.add_trace(go.Scatter(
                x=cauciones_df["term_days"],
                y=cauciones_df["tna_pct"],
                mode="lines+markers+text",
                text=[f"{r:.1f}%" for r in cauciones_df["tna_pct"]],
                textposition="top center",
                name="TNA (%)",
                line=dict(color="#38bdf8", width=3),
            ))
            fig_curve.update_layout(
                xaxis_title="Plazo (Días)",
                yaxis_title="TNA (%)",
                template="plotly_dark",
            )
            st.plotly_chart(fig_curve, use_container_width=True)

        with c2:
            st.markdown("#### Detalle por Vencimiento")
            st.dataframe(
                cauciones_df.rename(columns={
                    "term_days": "Plazo (Días)",
                    "currency": "Moneda",
                    "tna_pct": "TNA Promedio (%)",
                    "amount_ars": "Volumen Colocado ($)",
                }),
                use_container_width=True,
                hide_index=True,
            )

with tab4:
    st.markdown("#### Descarga de Datasets Normalizados")
    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "📥 Descargar Panel Bonos (CSV)",
            data=bonds_df.to_csv(index=False).encode("utf-8"),
            file_name="byma_bonos_normalizado.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "📥 Descargar Screener Acciones (CSV)",
            data=equities_df.to_csv(index=False).encode("utf-8"),
            file_name="byma_acciones_screener.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()
    st.markdown("#### Vista Previa — Bonos Soberanos")
    st.dataframe(bonds_df, use_container_width=True, hide_index=True)