/**
 * EpiVanguard — Main Application Controller
 * Handles dashboard initialization, navigation, search, and data fetching
 */

const App = {
    state: {
        currentSection: 'overview',
        selectedCountry: null,
        countries: [],
        globalData: null,
        isLoading: true,
    },

    API_BASE: '',

    init() {
        this.setupNavigation();
        this.setupSearch();
        this.setupMobileMenu();
        this.setDate();
        this.loadData();
    },

    /* ---- Navigation ---- */
    setupNavigation() {
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const section = item.dataset.section;
                this.switchSection(section);
            });
        });
    },

    switchSection(name) {
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        document.querySelector(`[data-section="${name}"]`)?.classList.add('active');

        document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
        const target = document.getElementById(`section-${name}`);
        if (target) {
            target.classList.add('active');
            // Reinitialize maps when switching to map-containing sections
            if (name === 'map' && EpiMap.riskMap) {
                setTimeout(() => EpiMap.riskMap.invalidateSize(), 100);
            }
            if (name === 'hotspots' && EpiMap.hotspotMap) {
                setTimeout(() => EpiMap.hotspotMap.invalidateSize(), 100);
            }
        }
        this.state.currentSection = name;
    },

    /* ---- Mobile Menu ---- */
    setupMobileMenu() {
        const toggle = document.getElementById('menuToggle');
        const sidebar = document.getElementById('sidebar');
        if (toggle && sidebar) {
            toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
        }
    },

    /* ---- Date Display ---- */
    setDate() {
        const el = document.getElementById('dateDisplay');
        if (el) {
            const now = new Date();
            el.textContent = now.toLocaleDateString('en-US', {
                weekday: 'short', month: 'short', day: 'numeric', year: 'numeric'
            });
        }
    },

    /* ---- Search ---- */
    setupSearch() {
        const input = document.getElementById('countrySearch');
        const dropdown = document.getElementById('searchDropdown');
        if (!input || !dropdown) return;

        input.addEventListener('input', () => {
            const q = input.value.toLowerCase().trim();
            if (q.length < 1) {
                dropdown.classList.remove('visible');
                return;
            }
            const matches = this.state.countries
                .filter(c => c.country.toLowerCase().includes(q))
                .slice(0, 8);

            if (matches.length === 0) {
                dropdown.classList.remove('visible');
                return;
            }

            dropdown.innerHTML = matches.map(c => `
                <div class="search-result" data-country="${c.country}">
                    <div class="country-name">${c.country}</div>
                    <div class="country-cases">${App.formatNumber(c.total_cases)} cases · Risk: ${c.risk_score}</div>
                </div>
            `).join('');
            dropdown.classList.add('visible');

            dropdown.querySelectorAll('.search-result').forEach(el => {
                el.addEventListener('click', () => {
                    this.selectCountry(el.dataset.country);
                    input.value = el.dataset.country;
                    dropdown.classList.remove('visible');
                });
            });
        });

        input.addEventListener('blur', () => {
            setTimeout(() => dropdown.classList.remove('visible'), 200);
        });
    },

    selectCountry(name) {
        this.state.selectedCountry = name;
        // Update forecast dropdown
        const sel = document.getElementById('forecastCountry');
        if (sel) sel.value = name;
        // Fetch country-specific data
        this.loadCountryData(name);
    },

    /* ---- Data Loading ---- */
    async loadData() {
        try {
            const [summaryRes, countriesRes, riskRes] = await Promise.all([
                fetch(`${this.API_BASE}/api/summary`),
                fetch(`${this.API_BASE}/api/countries`),
                fetch(`${this.API_BASE}/api/risk-map`),
            ]);

            const summary = await summaryRes.json();
            const countries = await countriesRes.json();
            const riskData = await riskRes.json();

            this.state.countries = countries;
            this.state.globalData = summary;

            // Update metric cards
            this.updateMetrics(summary);

            // Populate country dropdown for forecast
            this.populateCountryDropdown(countries);

            // Populate countries table
            this.populateCountriesTable(countries);

            // Initialize charts
            EpiCharts.initTrendChart(summary.global_trend);
            EpiCharts.initSparklines(summary);

            // Initialize maps
            EpiMap.initOverviewMap(riskData);
            EpiMap.initRiskMap(riskData);

            // Load hotspots
            this.loadHotspots();

            // Load analytics
            this.loadAnalytics();

            // Update timestamp
            document.getElementById('lastUpdated').textContent =
                `Updated: ${new Date().toLocaleTimeString()}`;

            // Setup forecast button
            document.getElementById('runForecast')?.addEventListener('click', () => this.runForecast());

            // Setup sort
            document.getElementById('sortBy')?.addEventListener('change', (e) => {
                this.sortCountries(e.target.value);
            });

            // Setup trend period
            document.getElementById('trendPeriod')?.addEventListener('change', (e) => {
                this.loadTrendData(parseInt(e.target.value));
            });

            // Toggle map layers
            document.querySelectorAll('.toggle-btn[data-layer]').forEach(btn => {
                btn.addEventListener('click', () => {
                    document.querySelectorAll('.toggle-btn[data-layer]').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                });
            });

        } catch (err) {
            console.error('Failed to load data:', err);
        } finally {
            // Hide loading overlay
            setTimeout(() => {
                document.getElementById('loadingOverlay')?.classList.add('hidden');
                this.state.isLoading = false;
            }, 1500);
        }
    },

    async loadCountryData(country) {
        try {
            const res = await fetch(`${this.API_BASE}/api/timeseries/${encodeURIComponent(country)}`);
            const data = await res.json();
            EpiCharts.updateTrendChart(data, country);
        } catch (err) {
            console.error(`Failed to load data for ${country}:`, err);
        }
    },

    async loadHotspots() {
        try {
            const res = await fetch(`${this.API_BASE}/api/hotspots`);
            const hotspots = await res.json();
            this.renderHotspotList(hotspots);
            EpiMap.initHotspotMap(hotspots);
        } catch (err) {
            console.error('Failed to load hotspots:', err);
        }
    },

    async loadAnalytics() {
        try {
            const res = await fetch(`${this.API_BASE}/api/features/global`);
            const features = await res.json();
            EpiCharts.initSHAPChart(features);
            EpiCharts.initComparisonChart(this.state.countries.slice(0, 6));
            this.renderIndicators();
        } catch (err) {
            console.error('Failed to load analytics:', err);
        }
    },

    async loadTrendData(days) {
        try {
            const res = await fetch(`${this.API_BASE}/api/summary?days=${days}`);
            const data = await res.json();
            EpiCharts.initTrendChart(data.global_trend);
        } catch (err) {
            console.error('Failed to load trend data:', err);
        }
    },

    async runForecast() {
        const country = document.getElementById('forecastCountry')?.value || 'global';
        const model = document.getElementById('forecastModel')?.value || 'ensemble';
        const horizon = document.getElementById('forecastHorizon')?.value || 30;

        try {
            const res = await fetch(
                `${this.API_BASE}/api/forecast/${encodeURIComponent(country)}?model=${model}&horizon=${horizon}`
            );
            const data = await res.json();
            EpiCharts.initForecastChart(data);

            // Update model metrics
            if (data.metrics) {
                document.getElementById('forecastRMSE').textContent = data.metrics.rmse?.toFixed(0) || '—';
                document.getElementById('forecastMAE').textContent = data.metrics.mae?.toFixed(0) || '—';
                document.getElementById('forecastR2').textContent = data.metrics.r2?.toFixed(3) || '—';
            }
        } catch (err) {
            console.error('Failed to run forecast:', err);
        }
    },

    /* ---- UI Rendering ---- */
    updateMetrics(summary) {
        this.animateCounter('totalCases', summary.total_cases);
        this.animateCounter('totalDeaths', summary.total_deaths);
        this.animateCounter('totalRecovered', summary.total_recovered);

        const riskEl = document.getElementById('globalRisk');
        if (riskEl) riskEl.textContent = summary.global_risk_score || '—';

        const casesChange = document.getElementById('casesChange');
        if (casesChange) {
            const pct = summary.cases_change_pct || 0;
            casesChange.textContent = `${pct >= 0 ? '▲' : '▼'} ${Math.abs(pct).toFixed(1)}% (7d)`;
            casesChange.className = `metric-change ${pct >= 0 ? 'negative' : 'positive'}`;
        }

        const deathsChange = document.getElementById('deathsChange');
        if (deathsChange) {
            const pct = summary.deaths_change_pct || 0;
            deathsChange.textContent = `${pct >= 0 ? '▲' : '▼'} ${Math.abs(pct).toFixed(1)}% (7d)`;
            deathsChange.className = `metric-change ${pct >= 0 ? 'negative' : 'positive'}`;
        }

        const recoveredChange = document.getElementById('recoveredChange');
        if (recoveredChange) {
            recoveredChange.textContent = `${this.formatNumber(summary.total_recovered)} total`;
            recoveredChange.className = 'metric-change positive';
        }

        const riskLevel = document.getElementById('riskLevel');
        if (riskLevel) {
            const score = summary.global_risk_score || 0;
            let level = 'Low';
            if (score > 75) level = 'Critical';
            else if (score > 50) level = 'High';
            else if (score > 25) level = 'Medium';
            riskLevel.textContent = `${level} Risk`;
            riskLevel.className = `metric-change ${score > 50 ? 'negative' : score > 25 ? 'neutral' : 'positive'}`;
        }
    },

    animateCounter(elementId, target) {
        const el = document.getElementById(elementId);
        if (!el || !target) return;
        const duration = 1500;
        const start = performance.now();
        const initial = 0;

        const step = (timestamp) => {
            const progress = Math.min((timestamp - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
            const current = Math.floor(initial + (target - initial) * eased);
            el.textContent = this.formatNumber(current);
            if (progress < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
    },

    populateCountryDropdown(countries) {
        const sel = document.getElementById('forecastCountry');
        if (!sel) return;
        countries.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.country;
            opt.textContent = c.country;
            sel.appendChild(opt);
        });
    },

    populateCountriesTable(countries) {
        const tbody = document.getElementById('countriesTableBody');
        if (!tbody) return;

        const sorted = [...countries].sort((a, b) => b.total_cases - a.total_cases).slice(0, 20);

        tbody.innerHTML = sorted.map((c, i) => {
            const riskClass = c.risk_score > 75 ? 'critical' :
                              c.risk_score > 50 ? 'high' :
                              c.risk_score > 25 ? 'medium' : 'low';
            const riskLabel = riskClass.charAt(0).toUpperCase() + riskClass.slice(1);
            const cfr = c.total_deaths && c.total_cases
                ? ((c.total_deaths / c.total_cases) * 100).toFixed(2) + '%'
                : '—';

            return `
                <tr data-country="${c.country}">
                    <td>${i + 1}</td>
                    <td><div class="country-cell">${c.country}</div></td>
                    <td>${this.formatNumber(c.total_cases)}</td>
                    <td>${this.formatNumber(c.new_cases_7d || 0)}</td>
                    <td>${this.formatNumber(c.total_deaths)}</td>
                    <td>${cfr}</td>
                    <td><span class="risk-badge ${riskClass}">${riskLabel}</span></td>
                    <td><canvas class="trend-canvas" data-country="${c.country}" width="60" height="24"></canvas></td>
                </tr>
            `;
        }).join('');

        // Add click handlers
        tbody.querySelectorAll('tr').forEach(row => {
            row.addEventListener('click', () => {
                this.selectCountry(row.dataset.country);
            });
        });

        // Draw mini trends
        setTimeout(() => {
            tbody.querySelectorAll('.trend-canvas').forEach(canvas => {
                const country = countries.find(c => c.country === canvas.dataset.country);
                if (country && country.trend) {
                    EpiCharts.drawMiniTrend(canvas, country.trend);
                }
            });
        }, 100);
    },

    renderHotspotList(hotspots) {
        const el = document.getElementById('hotspotList');
        if (!el) return;

        el.innerHTML = hotspots.map((h, i) => {
            const sevClass = h.severity === 'critical' ? 'severity-critical' :
                             h.severity === 'high' ? 'severity-high' : 'severity-moderate';
            return `
                <div class="hotspot-item" data-lat="${h.lat}" data-lng="${h.lng}">
                    <div class="hotspot-rank">${i + 1}</div>
                    <div class="hotspot-info">
                        <div class="hotspot-name">${h.region}</div>
                        <div class="hotspot-detail">${this.formatNumber(h.new_cases)} new cases · ${h.growth_rate}% growth</div>
                    </div>
                    <span class="hotspot-severity ${sevClass}">${h.severity.toUpperCase()}</span>
                </div>
            `;
        }).join('');
    },

    renderIndicators() {
        const el = document.getElementById('indicatorsGrid');
        if (!el) return;

        const indicators = [
            { label: 'Global R₀', value: '1.12', color: 'var(--accent-cyan)' },
            { label: 'Avg CFR', value: '1.8%', color: 'var(--accent-pink)' },
            { label: 'Doubling Time', value: '42d', color: 'var(--accent-purple)' },
            { label: 'Vaccinated', value: '68.4%', color: 'var(--accent-cyan)' },
            { label: 'Active Cases', value: '2.1M', color: 'var(--accent-yellow)' },
            { label: 'Recovery Rate', value: '97.2%', color: 'var(--accent-cyan)' },
            { label: 'Tests/Million', value: '842K', color: 'var(--accent-blue)' },
            { label: 'Countries', value: '195', color: 'var(--text-primary)' },
        ];

        el.innerHTML = indicators.map(ind => `
            <div class="indicator-card">
                <span class="indicator-value" style="color:${ind.color}">${ind.value}</span>
                <span class="indicator-label">${ind.label}</span>
            </div>
        `).join('');
    },

    sortCountries(by) {
        const sorted = [...this.state.countries];
        switch (by) {
            case 'cases': sorted.sort((a, b) => b.total_cases - a.total_cases); break;
            case 'deaths': sorted.sort((a, b) => b.total_deaths - a.total_deaths); break;
            case 'risk': sorted.sort((a, b) => b.risk_score - a.risk_score); break;
            case 'growth': sorted.sort((a, b) => (b.growth_rate || 0) - (a.growth_rate || 0)); break;
        }
        this.populateCountriesTable(sorted);
    },

    /* ---- Utilities ---- */
    formatNumber(num) {
        if (num === null || num === undefined) return '—';
        if (num >= 1e9) return (num / 1e9).toFixed(1) + 'B';
        if (num >= 1e6) return (num / 1e6).toFixed(1) + 'M';
        if (num >= 1e3) return (num / 1e3).toFixed(1) + 'K';
        return num.toLocaleString();
    },
};

// Boot
document.addEventListener('DOMContentLoaded', () => App.init());
