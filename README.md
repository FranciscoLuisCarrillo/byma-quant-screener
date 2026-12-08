# 📈 BYMA Quant Screener & Arbitrage Monitor

Monitor cuantitativo y screener de mercado de capitales argentino conectado a las **APIs Públicas de BYMA Data** (`open.bymadata.com.ar`), desarrollado con Python, Pandas, NumPy, Plotly y Streamlit.

<code>Python 3.11+</code> <code>Pandas & NumPy</code> <code>Plotly</code> <code>Streamlit</code> <code>BYMA Data API</code>

![Dashboard Preview](docs/dashboard_preview.png)

## 🎯 Funcionalidades Principales
* **Dólar Implícito (MEP / CCL) y Arbitrajes:** Cruza en tiempo real especies en pesos (`AL30`, `GD30`, `AL29`, `GD35`, `AE38`) contra sus contrapartes en dólares local (`D`) y cable (`C`), calculando el tipo de cambio implícito por bono, el canje CCL/MEP (%) y la brecha de arbitraje entre especies.
* **Screener Cuantitativo de Renta Variable:** Filtra el Panel Líder por variación diaria, fricción de liquidez (**Spread Bid-Ask %**) y **Posición en Rango Intradiario (`IBS`)** para detectar momentum alcista, presión vendedora o toma de ganancias.
* **Curva de Cauciones Bursátiles:** Grafica la estructura temporal de tasas (TNA %) y el volumen colocado en pesos por plazo de vencimiento.
* **Resiliencia Híbrida (Live API + Snapshot):** Consulta los endpoints públicos de BYMA Data y cuenta con conmutación automática o manual a un *Snapshot de Rueda* para operar incluso fuera de horario bursátil.

## 🚀 Ejecución Local
```bash
git clone [https://github.com/FranciscoLuisCarrillo/byma-quant-screener.git](https://github.com/FranciscoLuisCarrillo/byma-quant-screener.git)
cd byma-quant-screener
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```