"""
EpiVanguard — Data Download Script
Downloads COVID-19 datasets from Johns Hopkins and Our World in Data.
"""

import os
import requests
import sys

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw')

DATASETS = {
    'confirmed_global': {
        'url': 'https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv',
        'filename': 'confirmed_global.csv',
    },
    'deaths_global': {
        'url': 'https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_deaths_global.csv',
        'filename': 'deaths_global.csv',
    },
    'recovered_global': {
        'url': 'https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_recovered_global.csv',
        'filename': 'recovered_global.csv',
    },
    'owid': {
        'url': 'https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/owid-covid-data.csv',
        'filename': 'owid_covid_data.csv',
    },
}


def download_file(url, filepath):
    """Download a file with progress indicator."""
    print(f"  Downloading: {os.path.basename(filepath)}")
    try:
        resp = requests.get(url, stream=True, timeout=60)
        resp.raise_for_status()
        total = int(resp.headers.get('content-length', 0))
        downloaded = 0

        with open(filepath, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = (downloaded / total) * 100
                    print(f"\r  Progress: {pct:.1f}%", end='', flush=True)
        print(f"\r  ✅ Downloaded: {os.path.basename(filepath)} ({downloaded / 1024 / 1024:.1f} MB)")
        return True
    except Exception as e:
        print(f"\n  ❌ Failed: {e}")
        return False


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    print("=" * 50)
    print("EpiVanguard — Data Download")
    print("=" * 50)

    success_count = 0
    for name, info in DATASETS.items():
        filepath = os.path.join(DATA_DIR, info['filename'])
        if os.path.exists(filepath):
            print(f"  ⏭️  Skipping {info['filename']} (already exists)")
            success_count += 1
            continue
        if download_file(info['url'], filepath):
            success_count += 1

    print(f"\n{'=' * 50}")
    print(f"Downloaded {success_count}/{len(DATASETS)} datasets to {DATA_DIR}")

    if success_count < 2:
        print("\n⚠️  Not enough data downloaded. The app will use synthetic data.")
        sys.exit(1)


if __name__ == '__main__':
    main()
