/**
 * EpiVanguard — Map Module
 * Interactive Leaflet.js maps for outbreak visualization
 */

const EpiMap = {
    overviewMap: null,
    riskMap: null,
    hotspotMap: null,
    geoJsonLayer: null,

    TILE_URL: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
    TILE_ATTR: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',

    /* Color scale for risk */
    getRiskColor(score) {
        if (score > 75) return '#9b2226';
        if (score > 50) return '#ef476f';
        if (score > 25) return '#ffd166';
        return '#06d6a0';
    },

    getRiskColorGradient(score) {
        const t = Math.min(score / 100, 1);
        if (t < 0.25) return this.interpolateColor('#06d6a0', '#ffd166', t / 0.25);
        if (t < 0.50) return this.interpolateColor('#ffd166', '#ef476f', (t - 0.25) / 0.25);
        return this.interpolateColor('#ef476f', '#9b2226', (t - 0.50) / 0.50);
    },

    interpolateColor(c1, c2, t) {
        const r1 = parseInt(c1.slice(1, 3), 16), g1 = parseInt(c1.slice(3, 5), 16), b1 = parseInt(c1.slice(5, 7), 16);
        const r2 = parseInt(c2.slice(1, 3), 16), g2 = parseInt(c2.slice(3, 5), 16), b2 = parseInt(c2.slice(5, 7), 16);
        const r = Math.round(r1 + (r2 - r1) * t);
        const g = Math.round(g1 + (g2 - g1) * t);
        const b = Math.round(b1 + (b2 - b1) * t);
        return `rgb(${r},${g},${b})`;
    },

    createBaseMap(containerId) {
        const map = L.map(containerId, {
            center: [20, 0],
            zoom: 2,
            minZoom: 2,
            maxZoom: 8,
            zoomControl: true,
            attributionControl: true,
            worldCopyJump: true,
        });

        L.tileLayer(this.TILE_URL, {
            attribution: this.TILE_ATTR,
            subdomains: 'abcd',
            maxZoom: 19,
        }).addTo(map);

        return map;
    },

    /* ---- Overview Map ---- */
    initOverviewMap(riskData) {
        const container = document.getElementById('overviewMap');
        if (!container || this.overviewMap) return;

        this.overviewMap = this.createBaseMap('overviewMap');
        this.addCircleMarkers(this.overviewMap, riskData);
    },

    /* ---- Risk Map (Full) ---- */
    initRiskMap(riskData) {
        const container = document.getElementById('riskMap');
        if (!container) return;

        // Defer init until section is visible
        const observer = new MutationObserver(() => {
            if (container.offsetParent !== null && !this.riskMap) {
                this.riskMap = this.createBaseMap('riskMap');
                this.addCircleMarkers(this.riskMap, riskData);
                observer.disconnect();
            }
        });
        observer.observe(container.closest('.section'), { attributes: true, attributeFilter: ['class'] });
    },

    /* ---- Hotspot Map ---- */
    initHotspotMap(hotspots) {
        const container = document.getElementById('hotspotMap');
        if (!container) return;

        // Defer init until section is visible
        const observer = new MutationObserver(() => {
            if (container.offsetParent !== null && !this.hotspotMap) {
                this.hotspotMap = this.createBaseMap('hotspotMap');
                this.addHotspotMarkers(this.hotspotMap, hotspots);
                observer.disconnect();
            }
        });
        observer.observe(container.closest('.section'), { attributes: true, attributeFilter: ['class'] });
    },

    addCircleMarkers(map, data) {
        if (!data || !data.length) return;

        data.forEach(item => {
            if (!item.lat || !item.lng) return;

            const radius = Math.max(5, Math.min(30, Math.sqrt(item.total_cases / 10000)));
            const color = this.getRiskColorGradient(item.risk_score || 0);

            const circle = L.circleMarker([item.lat, item.lng], {
                radius: radius,
                fillColor: color,
                color: color,
                weight: 1,
                opacity: 0.8,
                fillOpacity: 0.35,
            }).addTo(map);

            circle.bindPopup(`
                <div class="popup-title">${item.country}</div>
                <div class="popup-stat">
                    <span class="popup-label">Total Cases</span>
                    <span class="popup-value">${App.formatNumber(item.total_cases)}</span>
                </div>
                <div class="popup-stat">
                    <span class="popup-label">Deaths</span>
                    <span class="popup-value">${App.formatNumber(item.total_deaths)}</span>
                </div>
                <div class="popup-stat">
                    <span class="popup-label">Risk Score</span>
                    <span class="popup-value" style="color:${color}">${item.risk_score}/100</span>
                </div>
                <div class="popup-stat">
                    <span class="popup-label">Growth Rate</span>
                    <span class="popup-value">${item.growth_rate || 0}%</span>
                </div>
            `, { maxWidth: 250 });

            circle.on('click', () => {
                App.selectCountry(item.country);
            });
        });
    },

    addHotspotMarkers(map, hotspots) {
        if (!hotspots || !hotspots.length) return;

        hotspots.forEach(h => {
            if (!h.lat || !h.lng) return;

            const icon = L.divIcon({
                className: 'hotspot-marker',
                iconSize: [20, 20],
                iconAnchor: [10, 10],
            });

            const marker = L.marker([h.lat, h.lng], { icon }).addTo(map);

            marker.bindPopup(`
                <div class="popup-title">🔥 ${h.region}</div>
                <div class="popup-stat">
                    <span class="popup-label">New Cases</span>
                    <span class="popup-value">${App.formatNumber(h.new_cases)}</span>
                </div>
                <div class="popup-stat">
                    <span class="popup-label">Growth Rate</span>
                    <span class="popup-value" style="color:var(--accent-pink)">${h.growth_rate}%</span>
                </div>
                <div class="popup-stat">
                    <span class="popup-label">Severity</span>
                    <span class="popup-value">${h.severity.toUpperCase()}</span>
                </div>
            `, { maxWidth: 250 });
        });

        // Fit bounds to hotspots
        if (hotspots.length > 0) {
            const bounds = L.latLngBounds(hotspots.map(h => [h.lat, h.lng]));
            map.fitBounds(bounds, { padding: [50, 50], maxZoom: 5 });
        }
    },
};
