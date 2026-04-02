"""
EpiVanguard — Flask API Server
Serves the epidemic intelligence dashboard and API endpoints.
"""

import os
import json
import sys
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.forecaster import EpidemicForecaster, HotspotDetector, FeatureAnalyzer

app = Flask(__name__)
CORS(app)

# Data directories
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'processed')
TIMESERIES_DIR = os.path.join(DATA_DIR, 'timeseries')

# Global data cache
_cache = {
    'countries': None,
    'summary': None,
}

# Forecaster instance
forecaster = EpidemicForecaster()


def ensure_data():
    """Ensure processed data exists, generate if needed."""
    if not os.path.exists(os.path.join(DATA_DIR, 'countries.json')):
        print("🔄 No processed data found. Running preprocessing pipeline...")
        from pipeline.preprocess import process_data
        process_data()


def load_countries():
    """Load countries data from JSON cache."""
    if _cache['countries'] is None:
        filepath = os.path.join(DATA_DIR, 'countries.json')
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                _cache['countries'] = json.load(f)
        else:
            _cache['countries'] = []
    return _cache['countries']


def load_summary():
    """Load global summary from JSON cache."""
    if _cache['summary'] is None:
        filepath = os.path.join(DATA_DIR, 'summary.json')
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                _cache['summary'] = json.load(f)
        else:
            _cache['summary'] = {}
    return _cache['summary']


def load_timeseries(country):
    """Load time-series data for a specific country."""
    safe_name = country.replace(' ', '_').replace('/', '_').replace('*', '')
    filepath = os.path.join(TIMESERIES_DIR, f'{safe_name}.json')
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            return json.load(f)
    return None


# ═══════════════════════════════
# Routes
# ═══════════════════════════════

@app.route('/')
def index():
    """Serve the dashboard."""
    return render_template('index.html')


@app.route('/api/summary')
def api_summary():
    """Global summary statistics."""
    summary = load_summary()
    days = request.args.get('days', type=int)
    
    if days and 'global_trend' in summary:
        trend = summary['global_trend']
        summary = dict(summary)
        summary['global_trend'] = {
            'dates': trend['dates'][-days:],
            'new_cases': trend['new_cases'][-days:],
            'new_deaths': trend['new_deaths'][-days:],
        }
    
    return jsonify(summary)


@app.route('/api/countries')
def api_countries():
    """List all countries with latest stats."""
    countries = load_countries()
    return jsonify(countries)


@app.route('/api/timeseries/<country>')
def api_timeseries(country):
    """Historical time-series for a country."""
    data = load_timeseries(country)
    if data is None:
        return jsonify({'error': f'Country "{country}" not found'}), 404
    return jsonify(data)


@app.route('/api/forecast/<country>')
def api_forecast(country):
    """30-day forecast with confidence intervals."""
    model = request.args.get('model', 'ensemble')
    horizon = request.args.get('horizon', 30, type=int)
    horizon = min(horizon, 90)
    
    if country == 'global':
        summary = load_summary()
        if summary and 'global_trend' in summary:
            dates = summary['global_trend']['dates']
            values = summary['global_trend']['new_cases']
        else:
            return jsonify({'error': 'No global data available'}), 404
    else:
        data = load_timeseries(country)
        if data is None:
            return jsonify({'error': f'Country "{country}" not found'}), 404
        dates = data['dates']
        values = data['new_cases']
    
    result = forecaster.forecast(dates, values, horizon=horizon, model_type=model)
    result['country'] = country
    return jsonify(result)


@app.route('/api/risk-map')
def api_risk_map():
    """Risk scores for all countries (for map visualization)."""
    countries = load_countries()
    risk_data = [
        {
            'country': c['country'],
            'total_cases': c['total_cases'],
            'total_deaths': c['total_deaths'],
            'risk_score': c['risk_score'],
            'growth_rate': c.get('growth_rate', 0),
            'lat': c['lat'],
            'lng': c['lng'],
        }
        for c in countries if c.get('lat') and c.get('lng')
    ]
    return jsonify(risk_data)


@app.route('/api/hotspots')
def api_hotspots():
    """Active outbreak hotspots."""
    countries = load_countries()
    hotspots = HotspotDetector.detect(countries)
    return jsonify(hotspots)


@app.route('/api/features/<country>')
def api_features(country):
    """Feature importance analysis."""
    features = FeatureAnalyzer.get_feature_importance()
    return jsonify(features)


# ═══════════════════════════════
# Main
# ═══════════════════════════════

if __name__ == '__main__':
    print("=" * 50)
    print("🧬 EpiVanguard — Epidemic Intelligence Platform")
    print("=" * 50)
    
    # Ensure data is available
    ensure_data()
    
    print("\n🌐 Starting server at http://localhost:5000")
    print("   Press Ctrl+C to stop\n")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
    )
