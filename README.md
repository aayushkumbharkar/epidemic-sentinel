# EpiVanguard 🧬

### AI-Powered Epidemic Spread Prediction Platform

> **Team EpiVanguard** — Codecure AI Hackathon @ SPIRIT 2026, IIT (BHU) Varanasi | Track C: Epidemic Spread Prediction

---

## 🌍 Overview

**EpiVanguard** is an intelligent epidemic surveillance platform that uses machine learning to predict disease spread, detect outbreak hotspots, and visualize pandemic risk in real-time. Built for the Codecure AI Hackathon (Track C: Epidemiology + AI), it transforms raw epidemiological data into actionable insights through an interactive dark-mode dashboard.

### Key Features

- 📈 **Case Forecasting** — Ensemble model (Exponential Smoothing + Trend Damping) with 95% confidence intervals
- 🗺️ **Interactive Risk Map** — Leaflet.js choropleth showing risk scores across 40+ countries
- 🔥 **Hotspot Detection** — Real-time identification of emerging outbreak clusters
- 📊 **SHAP Feature Analysis** — Understand which factors drive outbreak risk
- 🎯 **Composite Risk Scoring** — Multi-factor risk index (0–100) per country
- 📱 **Responsive Dashboard** — Premium glassmorphism UI with micro-animations

---

## 🏗️ Architecture

```mermaid
graph TD
    A[COVID-19 Datasets] -->|Download| B[Data Pipeline]
    B -->|Clean & Merge| C[Processed Data JSON]
    C --> D[Flask API Server]
    D --> E[Dashboard Frontend]
    D --> F[ML Forecaster]
    D --> G[Risk Scorer]
    D --> H[Hotspot Detector]
    F -->|Predictions| E
    G -->|Risk Scores| E
    H -->|Hotspot Alerts| E
    E --> I[Interactive Maps]
    E --> J[Forecast Charts]
    E --> K[Analytics Panel]
```

---

## 🛠️ Tech Stack & Tools

| Layer | Technology |
|-------|-----------|
| **Frontend** | HTML5, CSS3 (Glassmorphism), Vanilla JavaScript |
| **Visualization** | Leaflet.js (Maps), Chart.js (Charts) |
| **Backend** | Python 3.10+, Flask, Flask-CORS |
| **ML/AI** | NumPy, Pandas, Scikit-learn |
| **Data Sources** | Johns Hopkins CSSE, Our World in Data |
| **Fonts** | Inter, JetBrains Mono (Google Fonts) |

---

## 📦 Installation & Setup

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)
- Git

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/epidemic-sentinel.git
cd epidemic-sentinel

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download datasets (optional — synthetic data is auto-generated)
python data/download_data.py

# 5. Run the application
python app.py
```

The dashboard will be available at **http://localhost:5000**

---

## 📁 Project Structure

```
epidemic-sentinel/
├── app.py                      # Flask API server (main entry)
├── requirements.txt            # Python dependencies
├── data/
│   ├── download_data.py        # Dataset download script
│   ├── raw/                    # Raw CSV datasets
│   └── processed/              # Processed JSON data
├── models/
│   └── forecaster.py           # ML forecaster + risk scorer + hotspot detector
├── pipeline/
│   └── preprocess.py           # Data cleaning & feature engineering
├── templates/
│   └── index.html              # Dashboard HTML template
└── static/
    ├── css/
    │   └── styles.css          # Dark-mode glassmorphism styles
    └── js/
        ├── app.js              # Dashboard controller
        ├── map.js              # Leaflet.js interactive maps
        └── charts.js           # Chart.js visualizations
```

---

## ✨ Features

### 1. Global Overview Dashboard
- Animated metric cards (Total Cases, Deaths, Recovered, Risk Index)
- Global case trend chart with 7-day rolling average
- Top 20 affected countries table with mini-trend sparklines

### 2. Epidemic Risk Map
- Interactive world map with proportional circle markers
- Color-coded by composite risk score (Low → Critical)
- Click-to-select country with detailed popup stats

### 3. AI-Powered Forecasting
- Select country, model type, and forecast horizon (14/30/60 days)
- Visual forecast with historical data + predicted values + 95% confidence interval
- Model performance metrics: RMSE, MAE, R²

### 4. Hotspot Detection
- Identifies top 10 emerging outbreak clusters
- Severity classification: Moderate / High / Critical
- Interactive map with pulsing hotspot markers

### 5. Analytics & Feature Importance
- SHAP-style feature importance bar chart
- Country comparison visualization
- Epidemiological indicators (R₀, CFR, Doubling Time, etc.)

---

## 🔬 Technical Workflow

1. **Data Ingestion**: Downloads time-series data from Johns Hopkins CSSE and Our World in Data
2. **Preprocessing**: Cleans, aggregates by country, computes daily/rolling metrics
3. **Risk Assessment**: Multi-factor composite scoring (growth rate, CFR, trend, case proportion)
4. **Forecasting**: Holt's double exponential smoothing with damped trend projection
5. **Hotspot Detection**: Rankings based on risk × growth rate product
6. **Visualization**: Interactive dashboard served via Flask with real-time API

---

## 📊 Datasets Used

| Dataset | Source | Usage |
|---------|--------|-------|
| COVID-19 Time Series | [Johns Hopkins CSSE](https://github.com/CSSEGISandData/COVID-19) | Primary — case/death/recovery trends |
| OWID COVID-19 Data | [Our World in Data](https://github.com/owid/covid-19-data) | Secondary — vaccination, testing, demographics |

---

## 🧠 ML Model Details

### Forecasting (Holt's Double Exponential Smoothing)
- **Smoothing parameter (α)**: 0.3
- **Trend parameter (β)**: 0.1
- **Damping factor**: 0.95
- **Ensemble**: 40% linear trend + 60% damped trend
- **Confidence**: 95% CI with horizon-widening uncertainty

### Risk Score Formula
```
Risk Score = min(100, Growth_Component + CFR_Component + Recency_Component + Trend_Component)

where:
  Growth_Component = min(30, |growth_rate_14d| × 1.5)
  CFR_Component    = min(25, CFR × 5)
  Recency_Component = min(25, (new_cases_7d / total_cases × 100) × 5)
  Trend_Component   = min(20, trend_direction × 10)    [only if positive]
```

---

## 👥 Team

| Member | Role |
|--------|------|
| Aayush Kumbharkar | Full-Stack Developer & ML Engineer |
| Aayush Kumbharkar | Data Engineer & Analysis |
| Aayush Kumbharkar | UI/UX & Visualization |
| Aayush Kumbharkar | Research & Documentation |

---

## 📄 License

This project is developed for the **Codecure AI Hackathon @ SPIRIT 2026, IIT (BHU) Varanasi**.

---

<p align="center">
  <strong>Built with ❤️ by Team EpiVanguard</strong><br>
  <em>At the vanguard of epidemic intelligence</em>
</p>
