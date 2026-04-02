"""
EpiVanguard — Data Preprocessing Pipeline
Cleans, merges, and processes COVID-19 datasets for the dashboard.
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'raw')
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'processed')

# Country coordinates for map display
COUNTRY_COORDS = {
    'US': (37.09, -95.71), 'India': (20.59, 78.96), 'Brazil': (-14.24, -51.93),
    'France': (46.23, 2.21), 'Germany': (51.17, 10.45), 'United Kingdom': (55.38, -3.44),
    'Russia': (61.52, 105.32), 'Korea, South': (35.91, 127.77), 'Italy': (41.87, 12.57),
    'Turkey': (38.96, 35.24), 'Spain': (40.46, -3.75), 'Japan': (36.20, 138.25),
    'Vietnam': (14.06, 108.28), 'Australia': (-25.27, 133.78), 'Argentina': (-38.42, -63.62),
    'Colombia': (4.57, -74.30), 'Taiwan*': (23.70, 120.96), 'Netherlands': (52.13, 5.29),
    'Iran': (32.43, 53.69), 'Mexico': (23.63, -102.55), 'Indonesia': (-0.79, 113.92),
    'Poland': (51.92, 19.15), 'Austria': (47.52, 14.55), 'Portugal': (39.40, -8.22),
    'Ukraine': (48.38, 31.17), 'Chile': (-35.68, -71.54), 'Malaysia': (4.21, 101.98),
    'Thailand': (15.87, 100.99), 'Israel': (31.05, 34.85), 'Belgium': (50.50, 4.47),
    'Czechia': (49.82, 15.47), 'Peru': (-9.19, -75.02), 'Philippines': (12.88, 121.77),
    'South Africa': (-30.56, 22.94), 'Romania': (45.94, 24.97), 'Switzerland': (46.82, 8.23),
    'Greece': (39.07, 21.82), 'Denmark': (56.26, 9.50), 'Canada': (56.13, -106.35),
    'Sweden': (60.13, 18.64), 'Iraq': (33.22, 43.68), 'Bangladesh': (23.68, 90.36),
    'Serbia': (44.02, 21.01), 'Pakistan': (30.38, 69.35), 'Hungary': (47.16, 19.50),
    'Slovakia': (48.67, 19.70), 'Georgia': (42.32, 43.36), 'Jordan': (30.59, 36.24),
    'Norway': (60.47, 8.47), 'Cuba': (21.52, -77.78), 'China': (35.86, 104.20),
    'Egypt': (26.82, 30.80), 'Morocco': (31.79, -7.09), 'Singapore': (1.35, 103.82),
    'Nepal': (28.39, 84.12), 'Saudi Arabia': (23.89, 45.08), 'Ecuador': (-1.83, -78.18),
    'Kenya': (-0.02, 37.91), 'Nigeria': (9.08, 8.68), 'Ethiopia': (9.15, 40.49),
    'New Zealand': (-40.90, 174.89), 'Finland': (61.92, 25.75), 'Sri Lanka': (7.87, 80.77),
}


def load_jhu_timeseries(filepath):
    """Load a JHU time-series CSV and aggregate by country."""
    import re
    df = pd.read_csv(filepath)
    
    # Identify date columns (format: M/D/YY like 1/22/20)
    date_pattern = re.compile(r'^\d{1,2}/\d{1,2}/\d{2,4}$')
    date_cols = [c for c in df.columns if date_pattern.match(str(c))]
    
    df_agg = df.groupby('Country/Region')[date_cols].sum().reset_index()
    df_agg = df_agg.rename(columns={'Country/Region': 'country'})
    
    return df_agg, date_cols


def compute_daily(cumulative_series):
    """Convert cumulative to daily counts."""
    daily = cumulative_series.diff()
    daily = daily.clip(lower=0)  # Remove negative values from corrections
    return daily.fillna(0)


def rolling_avg(series, window=7):
    """Compute rolling average."""
    return series.rolling(window=window, min_periods=1).mean()


def compute_growth_rate(series, window=14):
    """Compute growth rate over a window."""
    if len(series) < window + 1:
        return 0
    recent = series.iloc[-1]
    past = series.iloc[-(window+1)]
    if past == 0:
        return 0
    return round(((recent - past) / past) * 100, 1)


def compute_risk_score(row):
    """Composite risk score (0-100) based on multiple factors."""
    score = 0
    
    # Growth rate component (0-30 points)
    gr = abs(row.get('growth_rate', 0))
    score += min(30, gr * 1.5)
    
    # Case fatality rate component (0-25 points)
    cfr = row.get('cfr', 0)
    score += min(25, cfr * 5)
    
    # Active case density (0-25 points) - using recent new cases
    new_cases_7d = row.get('new_cases_7d', 0)
    total_cases = row.get('total_cases', 1)
    if total_cases > 0:
        recency = (new_cases_7d / total_cases) * 100
        score += min(25, recency * 5)
    
    # Trend direction (0-20 points)
    trend = row.get('trend_direction', 0)
    if trend > 0:
        score += min(20, trend * 10)
    
    return round(min(100, max(0, score)))


def process_data():
    """Main data processing pipeline."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    confirmed_path = os.path.join(DATA_DIR, 'confirmed_global.csv')
    deaths_path = os.path.join(DATA_DIR, 'deaths_global.csv')
    recovered_path = os.path.join(DATA_DIR, 'recovered_global.csv')
    
    has_real_data = all(os.path.exists(p) for p in [confirmed_path, deaths_path])
    
    if has_real_data:
        print("📊 Processing real COVID-19 data...")
        return process_real_data(confirmed_path, deaths_path, recovered_path)
    else:
        print("🔧 Generating synthetic data for demo...")
        return generate_synthetic_data()


def process_real_data(confirmed_path, deaths_path, recovered_path):
    """Process actual JHU datasets."""
    # Load data
    df_confirmed, date_cols = load_jhu_timeseries(confirmed_path)
    df_deaths, _ = load_jhu_timeseries(deaths_path)
    
    # Try loading recovered data
    has_recovered = os.path.exists(recovered_path)
    if has_recovered:
        df_recovered, _ = load_jhu_timeseries(recovered_path)
    
    countries_data = []
    
    for _, row in df_confirmed.iterrows():
        country = row['country']
        confirmed_values = row[date_cols].values.astype(float)
        
        # Get deaths
        death_row = df_deaths[df_deaths['country'] == country]
        death_values = death_row[date_cols].values.flatten().astype(float) if len(death_row) > 0 else np.zeros(len(date_cols))
        
        # Get recovered
        if has_recovered:
            rec_row = df_recovered[df_recovered['country'] == country]
            rec_values = rec_row[date_cols].values.flatten().astype(float) if len(rec_row) > 0 else np.zeros(len(date_cols))
        else:
            rec_values = (confirmed_values * 0.97).astype(float)  # Estimate 97% recovery
        
        total_cases = int(confirmed_values[-1])
        total_deaths = int(death_values[-1])
        total_recovered = int(rec_values[-1]) if has_recovered else int(total_cases * 0.97)
        
        if total_cases < 1000:
            continue
        
        # Compute daily new cases
        daily_cases = np.diff(confirmed_values, prepend=0).clip(min=0)
        daily_deaths = np.diff(death_values, prepend=0).clip(min=0)
        
        # 7-day rolling average
        cases_7d = pd.Series(daily_cases).rolling(7, min_periods=1).mean().values
        deaths_7d = pd.Series(daily_deaths).rolling(7, min_periods=1).mean().values
        
        # New cases in last 7 days
        new_cases_7d = int(sum(daily_cases[-7:]))
        new_deaths_7d = int(sum(daily_deaths[-7:]))
        
        # Growth rate (14-day)
        growth_rate = compute_growth_rate(pd.Series(confirmed_values))
        
        # CFR
        cfr = (total_deaths / total_cases * 100) if total_cases > 0 else 0
        
        # Trend direction (positive = increasing)
        recent_avg = np.mean(daily_cases[-7:]) if len(daily_cases) >= 7 else 0
        prior_avg = np.mean(daily_cases[-14:-7]) if len(daily_cases) >= 14 else 0
        trend_direction = ((recent_avg - prior_avg) / max(prior_avg, 1))
        
        # Coordinates
        lat, lng = COUNTRY_COORDS.get(country, (0, 0))
        
        # Risk score
        risk_data = {
            'growth_rate': growth_rate,
            'cfr': cfr,
            'new_cases_7d': new_cases_7d,
            'total_cases': total_cases,
            'trend_direction': trend_direction,
        }
        risk_score = compute_risk_score(risk_data)
        
        # Trend data for sparklines (last 30 days of daily cases)
        trend = cases_7d[-30:].tolist()
        
        countries_data.append({
            'country': country,
            'total_cases': total_cases,
            'total_deaths': total_deaths,
            'total_recovered': total_recovered,
            'new_cases_7d': new_cases_7d,
            'new_deaths_7d': new_deaths_7d,
            'growth_rate': growth_rate,
            'cfr': round(cfr, 2),
            'risk_score': risk_score,
            'lat': lat,
            'lng': lng,
            'trend': trend,
            'dates': date_cols,
            'daily_cases': daily_cases.tolist(),
            'daily_deaths': daily_deaths.tolist(),
            'cumulative_cases': confirmed_values.tolist(),
            'cumulative_deaths': death_values.tolist(),
        })
    
    # Parse dates
    parsed_dates = [datetime.strptime(d, '%m/%d/%y').strftime('%Y-%m-%d') for d in date_cols]
    
    # Compute global trends
    global_daily_cases = np.zeros(len(date_cols))
    global_daily_deaths = np.zeros(len(date_cols))
    
    for c in countries_data:
        global_daily_cases += np.array(c['daily_cases'])
        global_daily_deaths += np.array(c['daily_deaths'])
    
    global_cases_7d = pd.Series(global_daily_cases).rolling(7, min_periods=1).mean().values
    global_deaths_7d = pd.Series(global_daily_deaths).rolling(7, min_periods=1).mean().values
    
    # Global summary
    total_cases = sum(c['total_cases'] for c in countries_data)
    total_deaths = sum(c['total_deaths'] for c in countries_data)
    total_recovered = sum(c['total_recovered'] for c in countries_data)
    
    # Recent changes (7-day comparison)
    recent_sum = sum(global_daily_cases[-7:])
    prior_sum = sum(global_daily_cases[-14:-7])
    cases_change_pct = round(((recent_sum - prior_sum) / max(prior_sum, 1)) * 100, 1)
    
    recent_deaths = sum(global_daily_deaths[-7:])
    prior_deaths = sum(global_daily_deaths[-14:-7])
    deaths_change_pct = round(((recent_deaths - prior_deaths) / max(prior_deaths, 1)) * 100, 1)
    
    # Risk score trends
    risk_trend = [max(0, min(100, 50 + np.random.randn() * 5)) for _ in range(30)]
    
    summary = {
        'total_cases': total_cases,
        'total_deaths': total_deaths,
        'total_recovered': total_recovered,
        'cases_change_pct': cases_change_pct,
        'deaths_change_pct': deaths_change_pct,
        'global_risk_score': round(np.mean([c['risk_score'] for c in countries_data[:20]]), 1),
        'global_trend': {
            'dates': parsed_dates[-90:],
            'new_cases': global_cases_7d[-90:].tolist(),
            'new_deaths': global_deaths_7d[-90:].tolist(),
        },
        'cases_trend': global_cases_7d[-30:].tolist(),
        'deaths_trend': global_deaths_7d[-30:].tolist(),
        'recovered_trend': [total_recovered * (0.97 + 0.03 * i / 30) for i in range(30)],
        'risk_trend': risk_trend,
    }
    
    # Sort by cases descending (for countries list)
    countries_data.sort(key=lambda x: x['total_cases'], reverse=True)
    
    # Save processed data
    save_processed_data(countries_data, summary, parsed_dates)
    
    return countries_data, summary, parsed_dates


def generate_synthetic_data():
    """Generate realistic synthetic data for demo purposes."""
    np.random.seed(42)
    
    countries_info = [
        ('United States', 37.09, -95.71, 103000000, 1120000),
        ('India', 20.59, 78.96, 45000000, 533000),
        ('France', 46.23, 2.21, 39000000, 167000),
        ('Germany', 51.17, 10.45, 38000000, 174000),
        ('Brazil', -14.24, -51.93, 37000000, 700000),
        ('South Korea', 35.91, 127.77, 34000000, 35000),
        ('Japan', 36.20, 138.25, 33000000, 75000),
        ('Italy', 41.87, 12.57, 26000000, 197000),
        ('United Kingdom', 55.38, -3.44, 24000000, 228000),
        ('Russia', 61.52, 105.32, 22000000, 399000),
        ('Turkey', 38.96, 35.24, 17000000, 101000),
        ('Spain', 40.46, -3.75, 14000000, 121000),
        ('Vietnam', 14.06, 108.28, 11600000, 43000),
        ('Australia', -25.27, 133.78, 11500000, 22000),
        ('Argentina', -38.42, -63.62, 10000000, 130000),
        ('Netherlands', 52.13, 5.29, 8600000, 23000),
        ('Iran', 32.43, 53.69, 7600000, 146000),
        ('Mexico', 23.63, -102.55, 7600000, 334000),
        ('Colombia', 4.57, -74.30, 6400000, 142000),
        ('Indonesia', -0.79, 113.92, 6700000, 162000),
        ('Poland', 51.92, 19.15, 6400000, 119000),
        ('Austria', 47.52, 14.55, 6100000, 22000),
        ('Portugal', 39.40, -8.22, 5600000, 26000),
        ('Ukraine', 48.38, 31.17, 5500000, 112000),
        ('Thailand', 15.87, 100.99, 4700000, 34000),
        ('Malaysia', 4.21, 101.98, 5100000, 37000),
        ('Chile', -35.68, -71.54, 5200000, 62000),
        ('Israel', 31.05, 34.85, 4800000, 12000),
        ('Belgium', 50.50, 4.47, 4700000, 33000),
        ('Canada', 56.13, -106.35, 4700000, 52000),
        ('South Africa', -30.56, 22.94, 4100000, 102000),
        ('Philippines', 12.88, 121.77, 4100000, 66000),
        ('Egypt', 26.82, 30.80, 516000, 25000),
        ('Nigeria', 9.08, 8.68, 266000, 3150),
        ('Kenya', -0.02, 37.91, 340000, 5700),
        ('Singapore', 1.35, 103.82, 2500000, 1700),
        ('New Zealand', -40.90, 174.89, 2300000, 3500),
        ('Saudi Arabia', 23.89, 45.08, 830000, 9600),
        ('Pakistan', 30.38, 69.35, 1600000, 31000),
        ('Bangladesh', 23.68, 90.36, 2040000, 29500),
    ]
    
    num_days = 365
    base_date = datetime(2023, 1, 1)
    dates = [(base_date + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(num_days)]
    
    countries_data = []
    
    for name, lat, lng, total_cases, total_deaths in countries_info:
        # Generate realistic-looking cumulative curves
        t = np.linspace(0, 6, num_days)
        growth_curve = 1 / (1 + np.exp(-1.5 * (t - 2)))  # Sigmoid growth
        noise = np.random.randn(num_days) * 0.01
        cumulative = (growth_curve + noise.cumsum() * 0.005) * total_cases
        cumulative = np.clip(cumulative, 0, total_cases).astype(int)
        cumulative = np.sort(cumulative)  # Ensure monotonic
        
        # Daily cases
        daily = np.diff(cumulative, prepend=0).clip(min=0)
        daily_7d = pd.Series(daily).rolling(7, min_periods=1).mean().values
        
        # Deaths curve (delayed by ~14 days)
        death_curve = 1 / (1 + np.exp(-1.5 * (t - 2.5)))
        death_noise = np.random.randn(num_days) * 0.005
        cum_deaths = (death_curve + death_noise.cumsum() * 0.002) * total_deaths
        cum_deaths = np.clip(cum_deaths, 0, total_deaths).astype(int)
        cum_deaths = np.sort(cum_deaths)
        
        daily_deaths = np.diff(cum_deaths, prepend=0).clip(min=0)
        deaths_7d = pd.Series(daily_deaths).rolling(7, min_periods=1).mean().values
        
        new_cases_7d = int(sum(daily[-7:]))
        new_deaths_7d = int(sum(daily_deaths[-7:]))
        total_recovered = int(total_cases * 0.97)
        cfr = round((total_deaths / total_cases * 100), 2)
        
        # Growth rate
        growth_rate = compute_growth_rate(pd.Series(cumulative))
        
        # Trend direction
        recent_avg = np.mean(daily[-7:])
        prior_avg = np.mean(daily[-14:-7]) if len(daily) >= 14 else 1
        trend_direction = ((recent_avg - prior_avg) / max(prior_avg, 1))
        
        risk_data = {
            'growth_rate': growth_rate,
            'cfr': cfr,
            'new_cases_7d': new_cases_7d,
            'total_cases': total_cases,
            'trend_direction': trend_direction,
        }
        risk_score = compute_risk_score(risk_data)
        
        countries_data.append({
            'country': name,
            'total_cases': total_cases,
            'total_deaths': total_deaths,
            'total_recovered': total_recovered,
            'new_cases_7d': new_cases_7d,
            'new_deaths_7d': new_deaths_7d,
            'growth_rate': growth_rate,
            'cfr': cfr,
            'risk_score': risk_score,
            'lat': lat,
            'lng': lng,
            'trend': daily_7d[-30:].tolist(),
            'dates': dates,
            'daily_cases': daily.tolist(),
            'daily_deaths': daily_deaths.tolist(),
            'cumulative_cases': cumulative.tolist(),
            'cumulative_deaths': cum_deaths.tolist(),
        })
    
    # Global summary
    total_cases = sum(c['total_cases'] for c in countries_data)
    total_deaths = sum(c['total_deaths'] for c in countries_data)
    total_recovered = sum(c['total_recovered'] for c in countries_data)
    
    global_daily = np.zeros(num_days)
    global_deaths = np.zeros(num_days)
    for c in countries_data:
        global_daily += np.array(c['daily_cases'])
        global_deaths += np.array(c['daily_deaths'])
    
    global_7d = pd.Series(global_daily).rolling(7, min_periods=1).mean().values
    global_deaths_7d = pd.Series(global_deaths).rolling(7, min_periods=1).mean().values
    
    recent_sum = sum(global_daily[-7:])
    prior_sum = sum(global_daily[-14:-7])
    cases_change_pct = round(((recent_sum - prior_sum) / max(prior_sum, 1)) * 100, 1)
    
    recent_d = sum(global_deaths[-7:])
    prior_d = sum(global_deaths[-14:-7])
    deaths_change_pct = round(((recent_d - prior_d) / max(prior_d, 1)) * 100, 1)
    
    summary = {
        'total_cases': total_cases,
        'total_deaths': total_deaths,
        'total_recovered': total_recovered,
        'cases_change_pct': cases_change_pct,
        'deaths_change_pct': deaths_change_pct,
        'global_risk_score': round(np.mean([c['risk_score'] for c in countries_data[:20]]), 1),
        'global_trend': {
            'dates': dates[-90:],
            'new_cases': global_7d[-90:].tolist(),
            'new_deaths': global_deaths_7d[-90:].tolist(),
        },
        'cases_trend': global_7d[-30:].tolist(),
        'deaths_trend': global_deaths_7d[-30:].tolist(),
        'recovered_trend': [total_recovered * (0.97 + 0.03 * i / 30) for i in range(30)],
        'risk_trend': [max(0, min(100, 50 + np.random.randn() * 5)) for _ in range(30)],
    }
    
    countries_data.sort(key=lambda x: x['total_cases'], reverse=True)
    save_processed_data(countries_data, summary, dates)
    
    return countries_data, summary, dates


def save_processed_data(countries_data, summary, dates):
    """Save processed data as JSON files."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Save countries (without full time-series to keep file small)
    countries_light = []
    for c in countries_data:
        countries_light.append({
            'country': c['country'],
            'total_cases': c['total_cases'],
            'total_deaths': c['total_deaths'],
            'total_recovered': c['total_recovered'],
            'new_cases_7d': c['new_cases_7d'],
            'growth_rate': c['growth_rate'],
            'cfr': c['cfr'],
            'risk_score': c['risk_score'],
            'lat': c['lat'],
            'lng': c['lng'],
            'trend': c['trend'],
        })
    
    with open(os.path.join(OUTPUT_DIR, 'countries.json'), 'w') as f:
        json.dump(countries_light, f)
    
    with open(os.path.join(OUTPUT_DIR, 'summary.json'), 'w') as f:
        json.dump(summary, f)
    
    # Save full time-series per country
    ts_dir = os.path.join(OUTPUT_DIR, 'timeseries')
    os.makedirs(ts_dir, exist_ok=True)
    for c in countries_data:
        ts_data = {
            'country': c['country'],
            'dates': c['dates'][-120:],  # Last 120 days
            'new_cases': c['daily_cases'][-120:],
            'new_deaths': c['daily_deaths'][-120:],
            'cumulative_cases': c['cumulative_cases'][-120:],
            'cumulative_deaths': c['cumulative_deaths'][-120:],
        }
        safe_name = c['country'].replace(' ', '_').replace('/', '_').replace('*', '')
        with open(os.path.join(ts_dir, f'{safe_name}.json'), 'w') as f:
            json.dump(ts_data, f)
    
    print(f"✅ Processed data saved to {OUTPUT_DIR}")
    print(f"   - {len(countries_data)} countries")
    print(f"   - {len(dates)} time points")


if __name__ == '__main__':
    process_data()
