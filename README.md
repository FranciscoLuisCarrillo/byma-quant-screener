# 📈 BYMA Quant Screener & Arbitrage Monitor
[![Probar App en Vivo](https://img.shields.io/badge/🚀_Demo_en_Vivo-Streamlit_Cloud-FF4B4B?style=for-the-badge)](https://byma-quant-screener.streamlit.app)

Monitor cuantitativo y screener de mercado de capitales argentino conectado a las **APIs Públicas de BYMA Data** (`open.bymadata.com.ar`), desarrollado con Python, Pandas, NumPy, Plotly y Streamlit.

<code>Python 3.11+</code> <code>Pandas & NumPy</code> <code>Plotly</code> <code>Streamlit</code> <code>BYMA Data API</code>

![Dashboard Preview](docs/dashboard_preview.png)

## 🔌 Arquitectura de Datos & Endpoints de BYMA Utilizados
![Arquitectura y Flujo de Datos](docs/architecture_flow.png)

El conector (`core/byma_client.py`) consume vía `POST` (JSON) los servicios REST públicos de **BYMA Data** (`https://open.bymadata.com.ar/vanoms-be-core/rest/api/bymadata/free`):

| Endpoint | Instrumento | Uso en el Motor Cuantitativo |
| :--- | :--- | :--- |
| **`/public-bonds`** | Bonos Soberanos (`AL30`, `GD30`, `AL29`, `GD35`, `AE38`) | Cruce de especies en `ARS` vs. `D` (MEP) y `C` (CCL) en liquidación `T+1` para calcular dólares implícitos, canje y brechas de arbitraje. |
| **`/leading-equity`** | Acciones del Panel Líder (`GGAL`, `YPFD`, `PAMP`, `BMA`, etc.) | Cálculo de liquidez real (**Spread Bid-Ask %**), rango intradiario y **Posición en Rango (`IBS`)** para detección de momentum. |
| **`/cauciones`** | Cauciones Bursátiles en Pesos | Construcción de la curva de tasas (`TNA %`) y distribución de volumen colocado por plazo de vencimiento. |

> **Resiliencia Híbrida (Live API + Fallback):** Si se consulta fuera del horario de rueda bursátil (cuando BYMA devuelve paneles vacíos) o frente a restricciones de red, la aplicación conmuta automáticamente —o mediante selector manual— a un **Snapshot Realista de Rueda** con el mismo esquema normalizado.

## 🎯 Funcionalidades Principales
* **Dólar Implícito (MEP / CCL) y Arbitrajes:** Calcula el tipo de cambio implícito por bono soberano, el desvío respecto al promedio de la curva y el spread de arbitraje entre la especie más barata y la más cara.
* **Screener Cuantitativo de Renta Variable:** Filtra activos por variación diaria mínima, fricción de ejecución (`Spread Bid-Ask %`) y señal cuantitativa (`Momentum Alcista`, `Presión Vendedora`, `Toma de Ganancias`).
* **Curva de Cauciones Bursátiles:** Grafica la estructura temporal de tasas de corto plazo y permite descargar los datasets normalizados en `.csv`.

## 🚀 Ejecución Local
```bash
git clone [https://github.com/FranciscoLuisCarrillo/byma-quant-screener.git](https://github.com/FranciscoLuisCarrillo/byma-quant-screener.git)
cd byma-quant-screener
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
