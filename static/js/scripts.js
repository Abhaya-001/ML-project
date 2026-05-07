// ─── Global Utilities ────────────────────────────────────────────────────────

// Mobile sidebar toggle
document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('menuToggle');
    const sidebar = document.getElementById('sidebar');

    if (toggle && sidebar) {
        toggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
        });

        // Close sidebar on outside click (mobile)
        document.addEventListener('click', (e) => {
            if (sidebar.classList.contains('open') &&
                !sidebar.contains(e.target) && e.target !== toggle) {
                sidebar.classList.remove('open');
            }
        });
    }
});

// Format currency
function formatCurrency(value, currency = 'USD') {
    if (value === null || value === undefined || isNaN(value)) return 'N/A';
    if (Math.abs(value) >= 1e9) return `${currency === 'INR' ? '₹' : '$'}${(value / 1e9).toFixed(2)}B`;
    if (Math.abs(value) >= 1e6) return `${currency === 'INR' ? '₹' : '$'}${(value / 1e6).toFixed(2)}M`;
    return `${currency === 'INR' ? '₹' : '$'}${Number(value).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function formatNum(value, decimals = 2) {
    if (value === null || value === undefined || isNaN(value)) return 'N/A';
    return Number(value).toFixed(decimals);
}

// Render Plotly chart from JSON string
function renderChart(containerId, chartJson) {
    const container = document.getElementById(containerId);
    if (!container || !chartJson) return;
    try {
        const fig = JSON.parse(chartJson);
        Plotly.newPlot(container, fig.data, fig.layout, {
            responsive: true,
            displayModeBar: true,
            scrollZoom: true
        }).then((gd) => {
            // Fix Plotly 'tozeroy' autorange to 0 bug (only for line/scatter charts with y-data)
            if (!gd.data || gd.data.length === 0 || !gd.data[0].y || !gd.data[0].x) {
                return; // Not a compatible chart, skip the fix
            }
            
            gd.on('plotly_relayout', function(eventData) {
                if (!gd.data || gd.data.length === 0 || !gd.data[0].y || !gd.data[0].x) return;
                
                if (eventData['xaxis.range[0]'] || eventData['xaxis.autorange']) {
                    let minX, maxX;
                    if (eventData['xaxis.autorange']) {
                        minX = new Date(gd.data[0].x[0]).getTime();
                        maxX = new Date(gd.data[0].x[gd.data[0].x.length - 1]).getTime();
                    } else {
                        minX = new Date(eventData['xaxis.range[0]']).getTime();
                        maxX = new Date(eventData['xaxis.range[1]']).getTime();
                    }

                    const xData = gd.data[0].x;
                    const yData = gd.data[0].y;
                    let minY = Infinity;
                    let maxY = -Infinity;

                    for (let i = 0; i < xData.length; i++) {
                        const xTime = new Date(xData[i]).getTime();
                        if (xTime >= minX && xTime <= maxX) {
                            if (yData[i] < minY) minY = yData[i];
                            if (yData[i] > maxY) maxY = yData[i];
                        }
                    }

                    if (minY !== Infinity && maxY !== -Infinity) {
                        const range = maxY - minY || 1;
                        const update = {
                            'yaxis.range': [minY - range * 0.1, maxY + range * 0.1],
                            'yaxis.autorange': false
                        };
                        // Prevent infinite loop by checking if we actually need to update
                        if (!eventData['yaxis.range[0]']) {
                            Plotly.relayout(gd, update);
                        }
                    }
                }
            });

            // Trigger initial rescale to fix initial load
            const initY = gd.data[0].y.filter(y => y !== null && y !== undefined);
            if (initY.length > 0) {
                const initMin = Math.min(...initY);
                const initMax = Math.max(...initY);
                const rng = initMax - initMin || 1;
                Plotly.relayout(gd, {
                    'yaxis.range': [initMin - rng * 0.1, initMax + rng * 0.1],
                    'yaxis.autorange': false
                });
            }
        });
    } catch (e) {
        console.error("Error rendering chart:", e);
        container.innerHTML = `<div class="empty-state"><div class="empty-state-icon">📊</div><div class="empty-state-text">Chart unavailable</div></div>`;
    }
}

// Show loading state
function showLoader(containerId, message = 'Loading...') {
    const el = document.getElementById(containerId);
    if (el) {
        el.innerHTML = `<div class="loader"><div class="spinner"></div>${message}</div>`;
    }
}

// Basic markdown to HTML
function markdownToHtml(text) {
    if (!text) return '';
    return text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`(.+?)`/g, '<code>$1</code>')
        .replace(/^### (.+)$/gm, '<h4>$1</h4>')
        .replace(/^## (.+)$/gm, '<h3>$1</h3>')
        .replace(/^- (.+)$/gm, '<li>$1</li>')
        .replace(/(<li>.*<\/li>)/gs, (match) => `<ul>${match}</ul>`)
        .replace(/\n\n/g, '</p><p>')
        .replace(/\n/g, '<br>')
        .replace(/^(.+)$/, '<p>$1</p>');
}

// ─── Chatbot ──────────────────────────────────────────────────────────────────

function initChat() {
    const form = document.getElementById('chatForm');
    const input = document.getElementById('chatInput');
    const messages = document.getElementById('chatMessages');
    const sendBtn = document.getElementById('sendBtn');

    if (!form) return;

    function addMessage(role, text, isHtml = false) {
        const msg = document.createElement('div');
        msg.className = `message ${role}`;

        const avatar = role === 'ai' ? '🤖' : '👤';
        const contentHtml = isHtml ? text : markdownToHtml(text);

        msg.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">${contentHtml}</div>
        `;
        messages.appendChild(msg);
        messages.scrollTop = messages.scrollHeight;
    }

    function setLoading(loading) {
        sendBtn.disabled = loading;
        sendBtn.innerHTML = loading
            ? '<div class="spinner" style="width:16px;height:16px;border-width:2px"></div>'
            : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>';
    }

    async function sendMessage(text) {
        if (!text.trim()) return;

        addMessage('user', text);
        input.value = '';
        input.style.height = 'auto';
        setLoading(true);

        // Loading indicator
        const loadingId = 'msg-loading-' + Date.now();
        const loadingEl = document.createElement('div');
        loadingEl.className = 'message ai';
        loadingEl.id = loadingId;
        loadingEl.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content"><div class="loader" style="padding:8px"><div class="spinner"></div>Thinking...</div></div>
        `;
        messages.appendChild(loadingEl);
        messages.scrollTop = messages.scrollHeight;

        try {
            const res = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            });
            const data = await res.json();
            document.getElementById(loadingId)?.remove();

            if (data.success) {
                addMessage('ai', data.response);
            } else {
                addMessage('ai', `⚠️ ${data.response || 'Something went wrong. Please try again.'}`);
            }
        } catch (e) {
            document.getElementById(loadingId)?.remove();
            addMessage('ai', '⚠️ Network error. Please check your connection.');
        } finally {
            setLoading(false);
        }
    }

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        sendMessage(input.value);
    });

    // Auto-resize textarea
    input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 120) + 'px';
    });

    // Shift+Enter for newline, Enter to send
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage(input.value);
        }
    });

    // Suggestion chips
    document.querySelectorAll('.suggestion-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            input.value = chip.textContent;
            sendMessage(chip.textContent);
        });
    });
}

// ─── Stock Analyzer ───────────────────────────────────────────────────────────

function initStock() {
    const form = document.getElementById('stockForm');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const ticker = document.getElementById('tickerInput').value.trim().toUpperCase();
        const period = document.getElementById('periodSelect').value;

        if (!ticker) return;

        showLoader('stockResults', 'Fetching stock data...');
        document.getElementById('stockResults').style.display = 'block';

        try {
            const res = await fetch('/stock/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ticker, period })
            });
            const data = await res.json();

            if (data.error) {
                document.getElementById('stockResults').innerHTML =
                    `<div class="card"><div class="empty-state"><div class="empty-state-icon">⚠️</div><div class="empty-state-text">${data.error}</div></div></div>`;
                return;
            }

            renderStockResults(data);
        } catch (e) {
            document.getElementById('stockResults').innerHTML =
                `<div class="card"><div class="empty-state"><div class="empty-state-icon">❌</div><div class="empty-state-text">Network error. Please try again.</div></div></div>`;
        }
    });
}

function renderStockResults(data) {
    const { chart, info, indicators, forecast, piotroski, ticker } = data;
    const changeClass = (indicators.change_pct || 0) >= 0 ? 'positive' : 'negative';
    const changeSign = (indicators.change_pct || 0) >= 0 ? '+' : '';

    const piotScore = piotroski?.score;

    let piotDetailsHtml = '';
    if (piotroski?.details) {
        piotDetailsHtml = Object.entries(piotroski.details).map(([key, val]) => `
            <div class="score-row">
                <span class="score-dot ${val.pass ? 'pass' : 'fail'}"></span>
                <span class="score-label">${key}</span>
                <span class="score-val">${val.value}</span>
            </div>
        `).join('');
    }

    const forecastHtml = forecast?.error ? `
        <div class="empty-state"><div class="empty-state-text">Forecast unavailable: ${forecast.error}</div></div>
    ` : `
        <div class="grid-3 metric-gap-bottom">
            <div class="indicator-pill">
                <div class="indicator-pill-label">Current</div>
                <div class="indicator-pill-value">${formatCurrency(forecast.current_price, 'INR')}</div>
            </div>
            <div class="indicator-pill">
                <div class="indicator-pill-label">Predicted (30d)</div>
                <div class="indicator-pill-value">${formatCurrency(forecast.predicted_price, 'INR')}</div>
            </div>
            <div class="indicator-pill">
                <div class="indicator-pill-label">Expected Change</div>
                <div class="indicator-pill-value">${forecast.change_pct >= 0 ? '+' : ''}${forecast.change_pct}%</div>
            </div>
        </div>
        <div class="chart-container" id="forecastChart"></div>
        <div class="method-note">Method: ${forecast.method}</div>
    `;

    document.getElementById('stockResults').innerHTML = `
        <div class="fade-in page-stack-tight">
            <!-- Header -->
            <div class="card">
                <div class="inline-row-top">
                    <div>
                        <div class="ticker-headline">
                            <span class="ticker-symbol">${ticker}</span>
                            <span class="badge badge-${changeClass}">${changeSign}${formatNum(indicators.change_pct)}%</span>
                        </div>
                        <div class="muted-line">${info.name || ticker} · ${info.sector || 'N/A'}</div>
                    </div>
                    <div class="text-right">
                        <div class="price-xl">${formatCurrency(indicators.current_price, 'INR')}</div>
                        <div class="muted-small">${info.currency === 'INR' ? 'Prices in INR' : 'Prices shown in INR'}</div>
                    </div>
                </div>

                <div class="grid-4 metric-gap-top">
                    <div class="indicator-pill"><div class="indicator-pill-label">Market Cap</div><div class="indicator-pill-value value-sm">${info.market_cap ? formatCurrency(info.market_cap, 'INR') : 'N/A'}</div></div>
                    <div class="indicator-pill"><div class="indicator-pill-label">P/E Ratio</div><div class="indicator-pill-value">${info.pe_ratio ? formatNum(info.pe_ratio) : 'N/A'}</div></div>
                    <div class="indicator-pill"><div class="indicator-pill-label">52W High</div><div class="indicator-pill-value">${info['52w_high'] ? formatCurrency(info['52w_high'], 'INR') : 'N/A'}</div></div>
                    <div class="indicator-pill"><div class="indicator-pill-label">52W Low</div><div class="indicator-pill-value">${info['52w_low'] ? formatCurrency(info['52w_low'], 'INR') : 'N/A'}</div></div>
                </div>
            </div>

            <!-- Price Chart -->
            <div class="card">
                <div class="card-title">Price Chart</div>
                <div class="chart-container" id="mainChart"></div>
            </div>

            <div class="grid-2">
                <!-- Technical Indicators -->
                <div class="card">
                    <div class="card-title">Technical Indicators</div>
                    <div class="indicators-grid">
                        <div class="indicator-pill">
                            <div class="indicator-pill-label">RSI (14)</div>
                            <div class="indicator-pill-value">${formatNum(indicators.rsi)}</div>
                            <div class="metric-caption">${indicators.rsi_signal}</div>
                        </div>
                        <div class="indicator-pill">
                            <div class="indicator-pill-label">MACD</div>
                            <div class="indicator-pill-value">${indicators.macd_signal}</div>
                        </div>
                        <div class="indicator-pill">
                            <div class="indicator-pill-label">Bollinger</div>
                            <div class="indicator-pill-value value-sm">${indicators.bb_position}</div>
                        </div>
                        <div class="indicator-pill">
                            <div class="indicator-pill-label">Beta</div>
                            <div class="indicator-pill-value">${info.beta ? formatNum(info.beta) : 'N/A'}</div>
                        </div>
                    </div>
                    <div class="divider"></div>
                    <div class="detail-row">
                        <span>Volume: ${indicators.volume ? indicators.volume.toLocaleString() : 'N/A'}</span>
                        <span>Avg Vol: ${indicators.avg_volume ? indicators.avg_volume.toLocaleString() : 'N/A'}</span>
                    </div>
                </div>

                <!-- Piotroski Score -->
                <div class="card">
                    <div class="card-title">Piotroski F-Score</div>
                    ${piotScore !== null ? `
                        <div class="score-header">
                            <div class="score-big">${piotScore}</div>
                            <div>
                                <div class="score-rating">${piotroski.rating}</div>
                                <div class="muted-small">out of 9 points</div>
                            </div>
                        </div>
                        <div class="score-bar-container">${piotDetailsHtml}</div>
                    ` : `<div class="empty-state empty-state-compact"><div class="empty-state-text">Score unavailable for this ticker</div></div>`}
                </div>
            </div>

            <!-- Forecast -->
            <div class="card">
                <div class="card-title">Price Forecast</div>
                ${forecastHtml}
            </div>

        </div>
    `;

    // Render charts after DOM update
    setTimeout(() => {
        renderChart('mainChart', chart);
        if (forecast && !forecast.error) {
            renderChart('forecastChart', forecast.chart);
        }
    }, 50);
}

// ─── News Sentiment ───────────────────────────────────────────────────────────

function initNews() {
    const form = document.getElementById('newsForm');
    if (!form) return;

    // Auto-load on page load
    loadNews('finance stock market investment');

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const query = document.getElementById('newsQuery').value.trim() || 'finance stock market';
        loadNews(query);
    });
}

async function loadNews(query) {
    showLoader('newsSummary', 'Analyzing sentiment...');
    showLoader('newsGrid', 'Fetching news...');

    try {
        const res = await fetch('/news/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });
        const data = await res.json();
        renderNews(data.articles, data.summary);
    } catch (e) {
        document.getElementById('newsGrid').innerHTML = `<div class="empty-state"><div class="empty-state-icon">❌</div><div class="empty-state-text">Failed to load news</div></div>`;
    }
}

function renderNews(articles, summary) {
    // Summary
    const summaryEl = document.getElementById('newsSummary');
    if (summaryEl && summary) {
        summaryEl.innerHTML = `
            <div class="fade-in">
                <div class="summary-header">
                    <span class="summary-sentiment">${summary.overall_sentiment}</span>
                    <span class="muted-line">based on ${summary.total} articles</span>
                </div>
                <div class="sentiment-bar-wrapper">
                    <div class="sentiment-bar-seg" style="width:${summary.positive_pct}%"></div>
                    <div class="sentiment-bar-seg" style="width:${summary.neutral_pct}%"></div>
                    <div class="sentiment-bar-seg" style="width:${summary.negative_pct}%"></div>
                </div>
                <div class="summary-breakdown">
                    <span>▲ Positive ${summary.positive_pct}%</span>
                    <span>● Neutral ${summary.neutral_pct}%</span>
                    <span>▼ Negative ${summary.negative_pct}%</span>
                </div>
            </div>
        `;
    }

    // Articles grid
    const gridEl = document.getElementById('newsGrid');
    if (!gridEl) return;

    if (!articles || articles.length === 0) {
        gridEl.innerHTML = `<div class="empty-state"><div class="empty-state-icon">📰</div><div class="empty-state-text">No articles found</div></div>`;
        return;
    }

    const sentimentMap = {
        'Positive': { cls: 'badge-positive' },
        'Negative': { cls: 'badge-negative' },
        'Neutral': { cls: 'badge-neutral' },
    };

    gridEl.className = 'news-grid fade-in';
    gridEl.innerHTML = articles.map(a => {
        const s = sentimentMap[a.sentiment] || sentimentMap['Neutral'];
        const scoreBar = Math.round((a.sentiment_score || 0.5) * 100);
        return `
            <div class="news-card">
                <div class="news-source">
                    <span>${a.source || 'Unknown'}</span>
                    <span>${a.publishedAt || ''}</span>
                </div>
                <div class="news-title">${a.title || ''}</div>
                <div class="news-desc">${a.description || ''}</div>
                <div class="news-footer">
                    <span class="badge ${s.cls}">${a.sentiment}</span>
                    <a href="${a.url || '#'}" target="_blank" class="news-read-link">Read →</a>
                </div>
            </div>
        `;
    }).join('');
}

// ─── Recommendation ───────────────────────────────────────────────────────────

function initRecommend() {
    const form = document.getElementById('recommendForm');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const risk = document.getElementById('riskLevel').value;
        const duration = document.getElementById('duration').value;
        const liquidity = document.getElementById('liquidity').value;
        const taxPref = document.getElementById('taxPref').value;

        showLoader('recommendResults', 'Generating recommendation...');
        document.getElementById('recommendResults').style.display = 'block';

        try {
            const res = await fetch('/recommend/get', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ risk, duration, liquidity, tax_pref: taxPref })
            });
            const data = await res.json();
            renderRecommendation(data);
        } catch (e) {
            document.getElementById('recommendResults').innerHTML = `<div class="card"><div class="empty-state"><div class="empty-state-text">Failed to get recommendation</div></div></div>`;
        }
    });
}

function renderRecommendation(data) {
    const { portfolio, inputs } = data;
    const allocHtml = portfolio.allocations.map(a => `
        <div class="allocation-item">
            <div class="alloc-icon">${a.icon}</div>
            <div class="alloc-info">
                <div class="alloc-type">${a.type}</div>
                <div class="alloc-examples">${a.examples}</div>
            </div>
            <div class="alloc-pct">${a.pct}%</div>
        </div>
    `).join('');

    const altHtml = portfolio.alternatives.map(alt => `
        <span class="alt-chip">${alt}</span>
    `).join('');

    document.getElementById('recommendResults').innerHTML = `
        <div class="card fade-in">
            <div class="recommend-head">
                <div>
                    <div class="recommend-title">${portfolio.name} Portfolio</div>
                    <div class="muted-line">${portfolio.description}</div>
                </div>
                <div class="text-right">
                    <div class="muted-small">Expected Return</div>
                    <div class="recommend-return">${portfolio.expected_return}</div>
                    <div class="muted-small">Risk: ${portfolio.risk_level}</div>
                </div>
            </div>

            <div class="divider"></div>
            <div class="card-title card-title-spaced">Recommended Allocation</div>
            <div class="alloc-list">${allocHtml}</div>

            <div class="divider"></div>
            <div class="card-title card-title-tight">Alternative Investments</div>
            <div>${altHtml}</div>
        </div>
    `;
}

// ─── Financial Planner ────────────────────────────────────────────────────────

function initPlanner() {
    const form = document.getElementById('plannerForm');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const salary = parseFloat(document.getElementById('salary').value);
        const growthRate = parseFloat(document.getElementById('growthRate').value);
        const investPct = parseFloat(document.getElementById('investPct').value);
        const years = parseInt(document.getElementById('years').value);
        const annualReturn = parseFloat(document.getElementById('annualReturn').value);

        showLoader('plannerResults', 'Calculating wealth projection...');
        document.getElementById('plannerResults').style.display = 'block';

        try {
            const res = await fetch('/planner/calculate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ salary, growth_rate: growthRate, invest_pct: investPct, years, annual_return: annualReturn })
            });
            const data = await res.json();
            if (data.error) {
                document.getElementById('plannerResults').innerHTML = `<div class="card"><div class="empty-state"><div class="empty-state-text">Error: ${data.error}</div></div></div>`;
                return;
            }
            renderPlannerResults(data);
        } catch (e) {
            document.getElementById('plannerResults').innerHTML = `<div class="card"><div class="empty-state"><div class="empty-state-text">Calculation failed</div></div></div>`;
        }
    });
}

function renderPlannerResults(data) {
    const { chart, summary } = data;
    document.getElementById('plannerResults').innerHTML = `
        <div class="fade-in page-stack-tight">
            <div class="grid-4">
                <div class="stat-card">
                    <div class="stat-label">Total Invested</div>
                    <div class="stat-value value-md">${formatCurrency(summary.total_invested, 'INR')}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Total Wealth</div>
                    <div class="stat-value value-md">${formatCurrency(summary.total_wealth, 'INR')}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Total Returns</div>
                    <div class="stat-value value-md">${formatCurrency(summary.total_returns, 'INR')}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Return Multiple</div>
                    <div class="stat-value value-md">${summary.return_multiple}x</div>
                </div>
            </div>
            <div class="card">
                <div class="card-title">Wealth Growth Projection</div>
                <div class="chart-container" id="plannerChart"></div>
            </div>
        </div>
    `;
    setTimeout(() => renderChart('plannerChart', chart), 50);
}

// ─── Gold Predictor ───────────────────────────────────────────────────────────

function initGold() {
    const form = document.getElementById('goldForm');
    if (!form) return;

    // Auto-load
    loadGold(30);

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const days = parseInt(document.getElementById('goldDays').value);
        loadGold(days);
    });
}

async function loadGold(days) {
    showLoader('goldResults', 'Fetching gold data and predicting...');
    document.getElementById('goldResults').style.display = 'block';

    try {
        const res = await fetch('/gold/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ days })
        });
        const data = await res.json();
        if (data.error) {
            document.getElementById('goldResults').innerHTML = `<div class="card"><div class="empty-state"><div class="empty-state-text">Error: ${data.error}</div></div></div>`;
            return;
        }
        renderGoldResults(data);
    } catch (e) {
        document.getElementById('goldResults').innerHTML = `<div class="card"><div class="empty-state"><div class="empty-state-text">Failed to load gold data</div></div></div>`;
    }
}

function renderGoldResults(data) {
    const explanationHtml = data.explanation ? `
        <div class="card">
            <div class="card-title">AI Analysis</div>
            <div class="analysis-text">${markdownToHtml(data.explanation)}</div>
        </div>
    ` : '';

    document.getElementById('goldResults').innerHTML = `
        <div class="fade-in page-stack-tight">
            <div class="grid-4">
                <div class="stat-card">
                    <div class="stat-label">Current Price</div>
                    <div class="stat-value">${formatCurrency(data.current_price, 'INR')}</div>
                    <div class="stat-change">per troy oz (approx.)</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">7-Day Forecast</div>
                    <div class="stat-value">${formatCurrency(data.predicted_7d, 'INR')}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">30-Day Forecast</div>
                    <div class="stat-value">${formatCurrency(data.predicted_30d, 'INR')}</div>
                    <div class="stat-change ${data.change_pct >= 0 ? 'positive' : 'negative'}">${data.change_pct >= 0 ? '▲' : '▼'} ${Math.abs(data.change_pct)}%</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Trend</div>
                    <div class="stat-value value-sm">${data.trend}</div>
                    <div class="muted-small spacing-top-4">52W: ${formatCurrency(data.yearly_low, 'INR')} – ${formatCurrency(data.yearly_high, 'INR')}</div>
                </div>
            </div>
            <div class="card">
                <div class="card-title">Gold Price Chart & Forecast</div>
                <div class="chart-container" id="goldChart"></div>
            </div>
            ${explanationHtml}
        </div>
    `;
    setTimeout(() => renderChart('goldChart', data.chart), 50);
}

// ─── Initialize ───────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initChat();
    initStock();
    initNews();
    initRecommend();
    initPlanner();
    initGold();
});
