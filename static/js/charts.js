/**
 * EpiVanguard — Charts Module
 * Chart.js visualizations for epidemic data
 */

const EpiCharts = {
    trendChart: null,
    forecastChart: null,
    shapChart: null,
    comparisonChart: null,

    /* Color palette */
    colors: {
        cyan: '#06d6a0',
        cyanAlpha: 'rgba(6, 214, 160, 0.15)',
        blue: '#118ab2',
        blueAlpha: 'rgba(17, 138, 178, 0.15)',
        purple: '#8338ec',
        purpleAlpha: 'rgba(131, 56, 236, 0.15)',
        pink: '#ef476f',
        pinkAlpha: 'rgba(239, 71, 111, 0.15)',
        yellow: '#ffd166',
        yellowAlpha: 'rgba(255, 209, 102, 0.15)',
        orange: '#f77f00',
        grid: 'rgba(255, 255, 255, 0.04)',
        gridBorder: 'rgba(255, 255, 255, 0.08)',
        text: '#94a3b8',
        textMuted: '#64748b',
    },

    /* Default chart config */
    getDefaultConfig() {
        return {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f1f5f9',
                    bodyColor: '#94a3b8',
                    borderColor: 'rgba(255, 255, 255, 0.06)',
                    borderWidth: 1,
                    cornerRadius: 8,
                    padding: 12,
                    titleFont: { family: 'Inter', weight: '600', size: 13 },
                    bodyFont: { family: 'JetBrains Mono', size: 12 },
                    displayColors: true,
                    boxPadding: 4,
                },
            },
            scales: {
                x: {
                    grid: { color: this.colors.grid, drawBorder: false },
                    ticks: { color: this.colors.textMuted, font: { family: 'Inter', size: 11 }, maxTicksLimit: 12 },
                    border: { display: false },
                },
                y: {
                    grid: { color: this.colors.grid, drawBorder: false },
                    ticks: {
                        color: this.colors.textMuted,
                        font: { family: 'JetBrains Mono', size: 11 },
                        callback: (val) => App.formatNumber(val),
                    },
                    border: { display: false },
                },
            },
        };
    },

    /* ---- Global Trend Chart ---- */
    initTrendChart(trendData) {
        const ctx = document.getElementById('trendChart');
        if (!ctx) return;

        if (this.trendChart) this.trendChart.destroy();

        const config = this.getDefaultConfig();
        config.plugins.legend = {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
                color: this.colors.text,
                font: { family: 'Inter', size: 11 },
                boxWidth: 12,
                boxHeight: 3,
                borderRadius: 2,
                useBorderRadius: true,
                padding: 16,
            },
        };

        this.trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: trendData.dates,
                datasets: [
                    {
                        label: 'Daily New Cases',
                        data: trendData.new_cases,
                        borderColor: this.colors.cyan,
                        backgroundColor: this.colors.cyanAlpha,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 0,
                        pointHoverRadius: 5,
                        borderWidth: 2,
                    },
                    {
                        label: 'Deaths',
                        data: trendData.new_deaths,
                        borderColor: this.colors.pink,
                        backgroundColor: this.colors.pinkAlpha,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 0,
                        pointHoverRadius: 5,
                        borderWidth: 2,
                    },
                ],
            },
            options: config,
        });
    },

    updateTrendChart(data, country) {
        if (!this.trendChart) return;
        this.trendChart.data.labels = data.dates;
        this.trendChart.data.datasets[0].data = data.new_cases;
        this.trendChart.data.datasets[0].label = `Daily Cases — ${country}`;
        this.trendChart.data.datasets[1].data = data.new_deaths;
        this.trendChart.data.datasets[1].label = `Deaths — ${country}`;
        this.trendChart.update('none');
    },

    /* ---- Forecast Chart ---- */
    initForecastChart(data) {
        const ctx = document.getElementById('forecastChart');
        if (!ctx) return;

        if (this.forecastChart) this.forecastChart.destroy();

        const config = this.getDefaultConfig();
        config.plugins.legend = {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
                color: this.colors.text,
                font: { family: 'Inter', size: 11 },
                boxWidth: 12,
                boxHeight: 3,
                borderRadius: 2,
                useBorderRadius: true,
                padding: 16,
            },
        };

        const allDates = [...(data.historical_dates || []), ...(data.forecast_dates || [])];
        const historicalPadded = [...(data.historical_values || []), ...Array(data.forecast_dates?.length || 0).fill(null)];
        const forecastPadded = [...Array(data.historical_dates?.length || 0).fill(null), ...(data.forecast_values || [])];
        const upperPadded = [...Array(data.historical_dates?.length || 0).fill(null), ...(data.upper_bound || [])];
        const lowerPadded = [...Array(data.historical_dates?.length || 0).fill(null), ...(data.lower_bound || [])];

        this.forecastChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: allDates,
                datasets: [
                    {
                        label: 'Actual Cases',
                        data: historicalPadded,
                        borderColor: this.colors.cyan,
                        backgroundColor: 'transparent',
                        tension: 0.3,
                        pointRadius: 0,
                        pointHoverRadius: 4,
                        borderWidth: 2,
                    },
                    {
                        label: 'Forecasted Cases',
                        data: forecastPadded,
                        borderColor: this.colors.purple,
                        backgroundColor: 'transparent',
                        borderDash: [6, 3],
                        tension: 0.3,
                        pointRadius: 0,
                        pointHoverRadius: 4,
                        borderWidth: 2,
                    },
                    {
                        label: 'Upper Bound (95% CI)',
                        data: upperPadded,
                        borderColor: 'transparent',
                        backgroundColor: this.colors.purpleAlpha,
                        fill: '+1',
                        tension: 0.3,
                        pointRadius: 0,
                        borderWidth: 0,
                    },
                    {
                        label: 'Lower Bound (95% CI)',
                        data: lowerPadded,
                        borderColor: 'transparent',
                        backgroundColor: this.colors.purpleAlpha,
                        fill: '-1',
                        tension: 0.3,
                        pointRadius: 0,
                        borderWidth: 0,
                    },
                ],
            },
            options: config,
        });
    },

    /* ---- SHAP Feature Importance ---- */
    initSHAPChart(features) {
        const ctx = document.getElementById('shapChart');
        if (!ctx) return;

        if (this.shapChart) this.shapChart.destroy();

        const sortedFeatures = [...features].sort((a, b) => b.importance - a.importance).slice(0, 10);

        const config = this.getDefaultConfig();
        config.indexAxis = 'y';
        config.plugins.legend = { display: false };
        config.scales.x.ticks = {
            ...config.scales.x.ticks,
            callback: (val) => val.toFixed(2),
        };

        this.shapChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: sortedFeatures.map(f => f.name),
                datasets: [{
                    data: sortedFeatures.map(f => f.importance),
                    backgroundColor: sortedFeatures.map((_, i) => {
                        const t = i / sortedFeatures.length;
                        return `rgba(6, 214, 160, ${1 - t * 0.6})`;
                    }),
                    borderColor: sortedFeatures.map((_, i) => {
                        const t = i / sortedFeatures.length;
                        return `rgba(6, 214, 160, ${1 - t * 0.4})`;
                    }),
                    borderWidth: 1,
                    borderRadius: 4,
                    barThickness: 24,
                }],
            },
            options: config,
        });
    },

    /* ---- Country Comparison Chart ---- */
    initComparisonChart(countries) {
        const ctx = document.getElementById('comparisonChart');
        if (!ctx) return;

        if (this.comparisonChart) this.comparisonChart.destroy();

        const config = this.getDefaultConfig();
        config.plugins.legend = {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
                color: this.colors.text,
                font: { family: 'Inter', size: 11 },
                boxWidth: 12,
                boxHeight: 3,
                borderRadius: 2,
                useBorderRadius: true,
                padding: 16,
            },
        };

        const palette = [this.colors.cyan, this.colors.purple, this.colors.pink, this.colors.yellow, this.colors.blue, this.colors.orange];

        this.comparisonChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: countries.map(c => c.country),
                datasets: [
                    {
                        label: 'Total Cases',
                        data: countries.map(c => c.total_cases),
                        backgroundColor: palette.map(c => c + '33'),
                        borderColor: palette,
                        borderWidth: 1,
                        borderRadius: 6,
                    },
                ],
            },
            options: config,
        });
    },

    /* ---- Sparklines ---- */
    initSparklines(summary) {
        this.drawSparkline('sparkCases', summary.cases_trend || [], '#06d6a0');
        this.drawSparkline('sparkDeaths', summary.deaths_trend || [], '#ef476f');
        this.drawSparkline('sparkRecovered', summary.recovered_trend || [], '#8338ec');
        this.drawSparkline('sparkRisk', summary.risk_trend || [], '#ffd166');
    },

    drawSparkline(canvasId, data, color) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || !data.length) return;

        const ctx = canvas.getContext('2d');
        const width = canvas.parentElement.offsetWidth || 80;
        const height = canvas.parentElement.offsetHeight || 40;
        canvas.width = width * 2;
        canvas.height = height * 2;
        ctx.scale(2, 2);

        const max = Math.max(...data);
        const min = Math.min(...data);
        const range = max - min || 1;
        const step = width / (data.length - 1);

        ctx.beginPath();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';

        data.forEach((val, i) => {
            const x = i * step;
            const y = height - ((val - min) / range) * (height - 4) - 2;
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.stroke();

        // Fill gradient
        const lastX = (data.length - 1) * step;
        const grad = ctx.createLinearGradient(0, 0, 0, height);
        grad.addColorStop(0, color + '30');
        grad.addColorStop(1, color + '00');

        ctx.lineTo(lastX, height);
        ctx.lineTo(0, height);
        ctx.closePath();
        ctx.fillStyle = grad;
        ctx.fill();
    },

    drawMiniTrend(canvas, data) {
        if (!canvas || !data || !data.length) return;
        const ctx = canvas.getContext('2d');
        const width = 60;
        const height = 24;
        canvas.width = width * 2;
        canvas.height = height * 2;
        ctx.scale(2, 2);

        const max = Math.max(...data);
        const min = Math.min(...data);
        const range = max - min || 1;
        const step = width / (data.length - 1);

        const isUp = data[data.length - 1] > data[0];
        const color = isUp ? '#ef476f' : '#06d6a0';

        ctx.beginPath();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';

        data.forEach((val, i) => {
            const x = i * step;
            const y = height - ((val - min) / range) * (height - 4) - 2;
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.stroke();
    },
};
