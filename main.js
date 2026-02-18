/**
 * DONNA FC: Underground Manager - main.js
 * Frontend completo: dashboard, rosa, classifiche, underground,
 * notizie, tattiche, allenamento, mercato, sponsor, coppa, allenatrici
 */

'use strict';

const API = 'http://localhost:5000/api';

// ─────────────────────────────────────────────────────────────
// STATO GLOBALE
// ─────────────────────────────────────────────────────────────
let gameActive              = false;
window.gameActive           = false;
window._myTeamName          = '';

let selectedTrainingPlayer  = null;
let selectedBuyPlayer       = null;
let selectedSellPlayer      = null;
let currentSponsorCat       = 'legitimate';
let sponsorsData            = null;
let currentMarketTab        = 'buy';
let currentSeriTab          = 'A';

// ─────────────────────────────────────────────────────────────
// UTILITY
// ─────────────────────────────────────────────────────────────
function fmt(n) {
    return new Intl.NumberFormat('it-IT').format(Math.round(n || 0));
}

function showLoading(on) {
    const el = document.getElementById('loadingOverlay');
    if (el) el.style.display = on ? 'flex' : 'none';
}

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    if (!toast) { console.log(message); return; }
    toast.textContent  = message;
    toast.className    = `toast toast-${type}`;
    toast.style.display= 'block';
    setTimeout(() => { toast.style.display = 'none'; }, 3500);
}
window.showToast = showToast;

function overallColor(v) {
    if (v >= 80) return '#f4c531';
    if (v >= 70) return '#34d399';
    if (v >= 60) return '#60a5fa';
    return '#94a3b8';
}

// ─────────────────────────────────────────────────────────────
// NAVIGAZIONE
// ─────────────────────────────────────────────────────────────
function showView(viewName) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    const el = document.getElementById(viewName + 'View') || document.getElementById(viewName + 'Screen');
    if (el) el.classList.add('active');

    document.querySelectorAll('.nav-btn').forEach(b => {
        b.classList.remove('active');
        if (b.dataset.view === viewName) b.classList.add('active');
    });

    if (!window.gameActive) return;

    switch (viewName) {
        case 'dashboard':   loadDashboard();  break;
        case 'squad':       loadSquad();      break;
        case 'standings':   loadStandings();  break;
        case 'underground': loadUnderground();break;
        case 'news':        loadNews();       break;
        case 'tactics':     loadTactics();    break;
        case 'training':    loadTraining();   break;
        case 'market':      loadMarketBuy(); loadMarketSell(); break;
        case 'sponsors':    loadSponsors();   break;
        case 'logos':       loadLogosView();  break;
        case 'coaches':     loadCoachesView();break;
        case 'coppa':       loadCoppa();      break;
    }
}
window.showView = showView;

// ─────────────────────────────────────────────────────────────
// START GAME
// ─────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // Navigazione
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => showView(btn.dataset.view));
    });

    // Start game
    const startBtn = document.getElementById('startGameBtn');
    if (startBtn) startBtn.addEventListener('click', startNewGame);

    // Play match
    const playBtn = document.getElementById('playMatchBtn');
    if (playBtn) playBtn.addEventListener('click', playMatch);

    // Market tabs
    document.querySelectorAll('.market-tab').forEach(btn => {
        btn.addEventListener('click', e => {
            const tab = e.target.dataset.tab;
            document.querySelectorAll('.market-tab').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            document.getElementById('marketBuyPanel').style.display  = tab === 'buy'  ? '' : 'none';
            document.getElementById('marketSellPanel').style.display = tab === 'sell' ? '' : 'none';
            if (tab === 'buy') loadMarketBuy(); else loadMarketSell();
        });
    });

    // Sponsor tabs
    document.querySelectorAll('.sponsor-tab').forEach(btn => {
        btn.addEventListener('click', e => {
            currentSponsorCat = e.target.dataset.cat;
            document.querySelectorAll('.sponsor-tab').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            renderSponsors();
        });
    });

    // Coppa / Standings: nav buttons aggiuntivi nella nav
    addNavBtn('🏆 Coppa', 'coppa');
    addNavBtn('🎽 Allenatrici', 'coaches');

    // Modal close
    const closeBtn = document.querySelector('.close');
    if (closeBtn) closeBtn.addEventListener('click', closeMatchModal);
});

function addNavBtn(label, viewName) {
    const nav = document.querySelector('nav.nav');
    if (!nav || document.querySelector(`[data-view="${viewName}"]`)) return;
    const btn = document.createElement('button');
    btn.className       = 'nav-btn';
    btn.dataset.view    = viewName;
    btn.textContent     = label;
    btn.addEventListener('click', () => showView(viewName));
    nav.appendChild(btn);
}

async function startNewGame() {
    const name       = document.getElementById('teamNameInput').value.trim() || 'FC Underground Queens';
    const difficulty = document.getElementById('difficultySelect').value;
    showLoading(true);
    try {
        const res = await fetch(`${API}/new-game`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ team_name: name, difficulty })
        }).then(r => r.json());

        if (res.success) {
            window.gameActive   = true;
            gameActive          = true;
            window._myTeamName  = name;
            showView('dashboard');
            showToast('🎮 Gioco avviato! Buona fortuna, allenatrice!', 'success');
        } else {
            showToast('❌ ' + res.message, 'error');
        }
    } catch (e) {
        showToast('❌ Errore di connessione al server', 'error');
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.startNewGame = startNewGame;

// ─────────────────────────────────────────────────────────────
// DASHBOARD
// ─────────────────────────────────────────────────────────────
async function loadDashboard() {
    showLoading(true);
    try {
        const [dashRes, tacRes, spRes] = await Promise.all([
            fetch(`${API}/dashboard`).then(r => r.json()),
            fetch(`${API}/tactics`).then(r => r.json()),
            fetch(`${API}/sponsors/available`).then(r => r.json()),
        ]);

        if (!dashRes.success) return;
        const d = dashRes.data;

        window._myTeamName = d.team.name;

        // Header
        document.getElementById('teamName').textContent       = d.team.name;
        document.getElementById('budget').textContent         = `€${fmt(d.team.budget)}`;
        document.getElementById('ugBudget').textContent       = `🕶️ €${fmt(d.team.underground_budget)}`;
        document.getElementById('reputation').textContent     = `${d.reputation.level} (${d.reputation.value})`;

        // Stats card
        document.getElementById('teamPosition').textContent   = `🏆 ${d.position}° / ${d.total_teams}`;
        document.getElementById('teamBudget').textContent     = `€${fmt(d.team.budget)}`;
        document.getElementById('undergroundBudget').textContent = `€${fmt(d.team.underground_budget)}`;
        document.getElementById('teamReputation').textContent = `${d.reputation.level} (${d.reputation.value})`;

        // Formazione
        if (tacRes.success && tacRes.data.current) {
            const fName = tacRes.data.formations[tacRes.data.current.formation]?.name || tacRes.data.current.formation;
            document.getElementById('dashFormation').textContent = fName;
        }

        // Sponsor
        const spEl = document.getElementById('dashSponsor');
        const spBadge = document.getElementById('sponsorBadge');
        if (spRes.success && spRes.data.current) {
            spEl.textContent    = spRes.data.current.sponsor_name;
            spBadge.textContent = `📺 ${spRes.data.current.sponsor_name}`;
        } else {
            spEl.textContent    = 'Nessuno';
            spBadge.textContent = '';
        }

        // Prossima partita
        const nm    = d.next_match;
        const nmDiv = document.getElementById('nextMatchInfo');
        if (nm) {
            const isHome = nm.home_team_id === d.team.id;
            nmDiv.innerHTML = `
                <div class="match-preview">
                    <p><strong>Turno ${nm.round}</strong></p>
                    <p class="match-teams">${nm.home_name} vs ${nm.away_name}</p>
                    <p>${isHome ? '🏠 Casa' : '✈️ Trasferta'}</p>
                </div>`;
        } else {
            nmDiv.innerHTML = '<p>🏁 Stagione terminata!</p>';
        }

        // Allenatrice nel dashboard
        renderDashCoach(d.coach);

        // News
        const newsDiv = document.getElementById('recentNews');
        if (d.recent_news && d.recent_news.length) {
            newsDiv.innerHTML = d.recent_news.slice(0, 5).map(n => `
                <div class="news-item ${n.type}">
                    <div class="news-title">${n.title}</div>
                    <div class="news-content">${n.content}</div>
                </div>`).join('');
        } else {
            newsDiv.innerHTML = '<p>Nessuna notizia recente</p>';
        }

        updateHeaderLogo();

    } catch (e) {
        console.error(e);
        showToast('❌ Errore caricamento dashboard', 'error');
    } finally {
        showLoading(false);
    }
}

function renderDashCoach(coach) {
    // Aggiunge un piccolo box allenatrice nel dashboard (se l'elemento esiste)
    let box = document.getElementById('dashCoachBox');
    if (!box) {
        // Inserisci dopo il card info squadra
        const grid = document.querySelector('.dashboard-grid');
        if (!grid) return;
        box = document.createElement('div');
        box.id        = 'dashCoachBox';
        box.className = 'card';
        grid.insertBefore(box, grid.children[1]);
    }
    if (!coach) {
        box.innerHTML = `<h3>🎽 Allenatrice</h3><p style="color:#64748b">Nessuna allenatrice. <button class="btn btn-primary" onclick="showView('coaches')">Ingaggia</button></p>`;
        return;
    }
    const ab = coach.ability_data || {};
    box.innerHTML = `
        <h3>🎽 Allenatrice</h3>
        <div class="stat-item"><span class="stat-label">Nome</span><span class="stat-value">${coach.name} ${coach.surname}</span></div>
        <div class="stat-item"><span class="stat-label">Overall</span><span class="stat-value" style="color:${overallColor(coach.overall)}">${coach.overall}</span></div>
        <div class="stat-item"><span class="stat-label">Abilità</span><span class="stat-value" style="color:#a78bfa">${ab.name || coach.special_ability || '—'}</span></div>
        <div class="stat-item"><span class="stat-label">Stipendio</span><span class="stat-value">€${fmt(coach.salary)}/sett.</span></div>
        <div style="margin-top:10px;display:flex;gap:8px">
            <button class="btn btn-primary" onclick="showView('coaches')" style="flex:1">👁️ Scheda</button>
            <button class="btn btn-danger" onclick="fireCoach()" style="flex:1">🚪 Esonera</button>
        </div>`;
}

// ─────────────────────────────────────────────────────────────
// GIOCA PARTITA
// ─────────────────────────────────────────────────────────────
async function playMatch() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/next-match`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        }).then(r => r.json());

        if (res.success) {
            const pr = res.data.player_result;
            showMatchModal(pr, res.data);
            loadDashboard();
        } else {
            showToast('❌ ' + res.message, 'error');
        }
    } catch (e) {
        showToast('❌ Errore durante la partita', 'error');
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.playMatch = playMatch;

function showMatchModal(result, fullData) {
    const modal  = document.getElementById('matchModal');
    const resDiv = document.getElementById('matchResult');
    if (!modal || !result) return;

    if (result.season_ended) {
        resDiv.innerHTML = `
            <div style="text-align:center;padding:20px">
                <h3 style="color:#f4c531">🏁 Fine Stagione ${fullData.old_season}!</h3>
                <p>Inizia la Stagione ${fullData.new_season}</p>
                ${result.coppa_winner ? `<p>🏆 Coppa vinta da: <strong>${result.coppa_winner}</strong></p>` : ''}
                ${result.new_serie ? `<p>La tua squadra è ora in <strong>Serie ${result.new_serie}</strong></p>` : ''}
            </div>`;
    } else {
        const events = result.events || [];
        const goals  = events.filter(e => e.type === 'goal');
        resDiv.innerHTML = `
            <div class="match-score">
                <span class="match-home">${result.home_team}</span>
                <span class="match-scoreline">${result.home_score} – ${result.away_score}</span>
                <span class="match-away">${result.away_team}</span>
            </div>
            <div class="match-events">
                ${goals.map(e => `<div class="event-goal">⚽ ${e.minute}' — ${e.player} (${e.team})</div>`).join('') || '<p style="color:#64748b;text-align:center">Nessun gol</p>'}
            </div>
            ${fullData.all_results && fullData.all_results.length > 1 ? `
            <details style="margin-top:12px"><summary style="cursor:pointer;color:#a78bfa">Altri risultati del turno</summary>
            <div style="margin-top:8px;font-size:.8rem">
                ${fullData.all_results.filter(r => r.match_id !== result.match_id).map(r =>
                    `<div style="padding:4px 0;border-bottom:1px solid #1e1e40">${r.home_team} ${r.home_score}-${r.away_score} ${r.away_team}</div>`
                ).join('')}
            </div></details>` : ''}`;
    }

    modal.style.display = 'flex';
}

function closeMatchModal() {
    const modal = document.getElementById('matchModal');
    if (modal) modal.style.display = 'none';
}
window.closeMatchModal = closeMatchModal;

// ─────────────────────────────────────────────────────────────
// ROSA
// ─────────────────────────────────────────────────────────────
async function loadSquad() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/squad`).then(r => r.json());
        if (!res.success) return;

        const list   = document.getElementById('squadList');
        const sorted = res.data.sort((a, b) => b.overall - a.overall);

        list.innerHTML = sorted.map(p => `
            <div class="player-card" data-pos="${posGroup(p.position)}">
                <div class="player-position">${p.position}</div>
                <div class="player-info">
                    <h4>${p.name} ${p.surname}
                        ${p.fitness < 50 ? '<span class="badge-inj">🤕 Infortunata</span>' : p.fitness < 70 ? '<span class="badge-inj">😴 Stanca</span>' : ''}
                    </h4>
                    <div class="player-details">
                        <span>⭐ OVR <strong style="color:${overallColor(p.overall)}">${p.overall}</strong></span>
                        <span>💪 ${p.fitness}%</span>
                        <span>😊 ${p.morale}%</span>
                        <span>💰 €${fmt(p.value)}</span>
                    </div>
                    <div class="player-attrs">
                        PAC ${p.pace} | SHO ${p.shooting} | PAS ${p.passing} | DRI ${p.dribbling} | DEF ${p.defending} | PHY ${p.physical}
                    </div>
                </div>
                <div class="player-ovr" style="color:${overallColor(p.overall)}">${p.overall}</div>
            </div>`).join('');

        // Filtri posizione
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                const pos = btn.dataset.position;
                document.querySelectorAll('.player-card[data-pos]').forEach(el => {
                    el.style.display = (pos === 'all' || el.dataset.pos === pos) ? '' : 'none';
                });
            });
        });
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

function posGroup(pos) {
    if (pos === 'GK') return 'GK';
    if (['CB','LB','RB'].includes(pos)) return 'DEF';
    if (['CDM','CM','CAM','LM','RM','LW','RW'].includes(pos)) return 'MID';
    return 'ATT';
}

// ─────────────────────────────────────────────────────────────
// CLASSIFICA
// ─────────────────────────────────────────────────────────────
async function loadStandings() {
    showLoading(true);
    try {
        await switchSeriTab(currentSeriTab);
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

async function switchSeriTab(serie) {
    currentSeriTab = serie;
    document.querySelectorAll('.serie-tab').forEach(b => {
        b.classList.toggle('active', b.dataset.serie === serie);
    });
    const label = document.getElementById('serieLabel');
    if (label) label.textContent = `Serie ${serie}`;

    const res = await fetch(`${API}/standings?serie=${serie}`).then(r => r.json());
    if (!res.success) return;

    const tbody = document.querySelector('#standingsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = res.data.map((t, i) => `
        <tr class="${t.is_player_team ? 'my-team' : ''} ${i < 2 ? 'promotion' : i >= res.data.length - 2 ? 'relegation' : ''}">
            <td>${i + 1}</td>
            <td>${t.is_player_team ? '⭐ ' : ''}${t.name}</td>
            <td>${t.played}</td><td>${t.wins}</td><td>${t.draws}</td><td>${t.losses}</td>
            <td>${t.goals_for}</td><td>${t.goals_against}</td>
            <td>${t.goal_diff > 0 ? '+' : ''}${t.goal_diff}</td>
            <td><strong>${t.points}</strong></td>
        </tr>`).join('');

    const infoEl = document.getElementById('promotionInfo');
    if (infoEl) {
        const promLabel = serie === 'A' ? '' : '⬆️ Prime 2: promosse in Serie superiore | ';
        const relLabel  = serie === 'D' ? '' : '⬇️ Ultime 2: retrocesse';
        infoEl.innerHTML = promLabel + relLabel;
    }
}
window.switchSeriTab = switchSeriTab;

// ─────────────────────────────────────────────────────────────
// UNDERGROUND
// ─────────────────────────────────────────────────────────────
async function loadUnderground() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/underground/operations`).then(r => r.json());
        if (!res.success) return;

        const { team, operations } = res.data;
        const view = document.getElementById('undergroundView');
        if (!view) return;

        view.innerHTML = `
            <div class="card" style="margin-bottom:16px">
                <h3>🕶️ Operazioni Underground</h3>
                <div class="stat-item"><span class="stat-label">Budget Underground</span>
                    <span class="stat-value underground">€${fmt(team.underground_budget)}</span></div>
                <p style="color:#64748b;font-size:.82rem;margin-top:8px">
                    ⚠️ Attenzione: queste operazioni sono illegali. Il rischio di scandalo è reale.</p>
            </div>
            <div class="operations-grid">
                ${operations.map(op => `
                <div class="op-card risk-${op.risk_level}">
                    <div class="op-header">
                        <span class="op-name">${op.name}</span>
                        <span class="op-risk risk-${op.risk_level}">${op.risk_level.toUpperCase()}</span>
                    </div>
                    <div class="op-desc">${op.description}</div>
                    <div class="op-meta">
                        <span>💰 Costo: €${fmt(op.base_cost)}</span>
                        <span>✅ Successo: ${Math.round(op.success_rate * 100)}%</span>
                    </div>
                    <button class="btn ${op.affordable ? 'btn-danger' : ''}"
                        ${!op.affordable ? 'disabled title="Fondi underground insufficienti"' : ''}
                        onclick="executeOp('${op.id}', '${op.name.replace(/'/g,"\\'")}')">
                        ${op.affordable ? '🚀 Esegui' : '❌ Fondi insufficienti'}
                    </button>
                </div>`).join('')}
            </div>`;
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

async function executeOp(opId, opName) {
    if (!confirm(`Eseguire "${opName}"?\n\nQuesta operazione è illegale e può causare scandali.`)) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/underground/execute`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ operation_type: opId })
        }).then(r => r.json());

        if (res.success) {
            showToast(res.data.message, res.data.success ? 'success' : 'error');
            loadUnderground();
            loadDashboard();
        }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.executeOp = executeOp;

// ─────────────────────────────────────────────────────────────
// NEWS
// ─────────────────────────────────────────────────────────────
async function loadNews() {
    showLoading(true);
    try {
        const res  = await fetch(`${API}/news`).then(r => r.json());
        const view = document.getElementById('newsView');
        if (!view) return;
        if (!res.success || !res.data.length) {
            view.innerHTML = '<div class="card"><p>Nessuna notizia disponibile.</p></div>';
            return;
        }
        view.innerHTML = `<div class="card"><h3>📰 Tutte le Notizie</h3>
            ${res.data.map(n => `
            <div class="news-item ${n.type}" style="margin-bottom:10px;padding:10px;border-radius:8px;background:#0d0d2b">
                <div class="news-title" style="font-weight:700;margin-bottom:4px">${n.title}</div>
                <div class="news-content" style="font-size:.82rem;color:#94a3b8">${n.content}</div>
                <div style="font-size:.72rem;color:#4b5563;margin-top:4px">Settimana ${n.week}</div>
            </div>`).join('')}
        </div>`;
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

// ─────────────────────────────────────────────────────────────
// TATTICHE
// ─────────────────────────────────────────────────────────────
async function loadTactics() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/tactics`).then(r => r.json());
        if (!res.success) return;
        const { formations, current } = res.data;

        document.getElementById('formationsList').innerHTML = Object.entries(formations).map(([id, f]) => {
            const isActive = current.formation === id;
            return `
            <div class="formation-card ${isActive ? 'active' : ''}" onclick="setFormation('${id}')">
                <div class="formation-header">
                    <span class="formation-name">${id} — ${f.name}</span>
                    ${isActive ? '<span class="active-badge">✅ Attiva</span>' : ''}
                </div>
                <div class="formation-desc">${f.description}</div>
                <div class="formation-stats">
                    <span class="${f.attack_bonus > 0 ? 'bonus-pos' : f.attack_bonus < 0 ? 'bonus-neg' : ''}">⚔️ ATK ${f.attack_bonus > 0 ? '+' : ''}${f.attack_bonus}</span>
                    <span class="${f.defense_bonus > 0 ? 'bonus-pos' : f.defense_bonus < 0 ? 'bonus-neg' : ''}">🛡️ DEF ${f.defense_bonus > 0 ? '+' : ''}${f.defense_bonus}</span>
                </div>
            </div>`;
        }).join('');

        const cf = formations[current.formation] || {};
        document.getElementById('tacticsCurrentInfo').innerHTML = `
            <div class="stat-item"><span class="stat-label">Formazione</span><span class="stat-value">${current.formation}</span></div>
            <div class="stat-item"><span class="stat-label">Nome</span><span class="stat-value">${cf.name || '-'}</span></div>
            <div class="stat-item"><span class="stat-label">Attacco</span><span class="stat-value ${cf.attack_bonus > 0 ? 'bonus-pos' : 'bonus-neg'}">${cf.attack_bonus > 0 ? '+' : ''}${cf.attack_bonus || 0}</span></div>
            <div class="stat-item"><span class="stat-label">Difesa</span><span class="stat-value ${cf.defense_bonus > 0 ? 'bonus-pos' : 'bonus-neg'}">${cf.defense_bonus > 0 ? '+' : ''}${cf.defense_bonus || 0}</span></div>
            <div class="stat-item"><span class="stat-label">Stile</span><span class="stat-value">${cf.style || '-'}</span></div>`;
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

async function setFormation(formation) {
    showLoading(true);
    try {
        const res = await fetch(`${API}/tactics/set-formation`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ formation })
        }).then(r => r.json());
        showToast(res.success ? `✅ Formazione ${formation} impostata!` : `❌ ${res.message}`, res.success ? 'success' : 'error');
        if (res.success) { loadTactics(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.setFormation = setFormation;

// ─────────────────────────────────────────────────────────────
// ALLENAMENTO
// ─────────────────────────────────────────────────────────────
const TRAINING_TYPES_LOCAL = {
    fitness:   { name: 'Preparazione Fisica',  desc: 'Migliora velocità e forza fisica',         attrs: 'pace, physical',      cost: 5000,  injRisk: '5%'  },
    technical: { name: 'Tecnica Individuale',  desc: 'Migliora dribbling e tiro',                attrs: 'dribbling, shooting', cost: 7000,  injRisk: '2%'  },
    tactical:  { name: 'Tattica',              desc: 'Migliora visione di gioco e passaggi',     attrs: 'passing',             cost: 6000,  injRisk: '1%'  },
    defensive: { name: 'Allenamento Difensivo',desc: 'Migliora marcatura e contrasti',           attrs: 'defending, physical', cost: 6000,  injRisk: '3%'  },
    finishing: { name: 'Finalizzazione',       desc: 'Migliora precisione e potenza del tiro',  attrs: 'shooting',            cost: 8000,  injRisk: '2%'  },
    intensive: { name: 'Ritiro Intensivo',     desc: 'Migliora tutto, alto rischio infortuni',  attrs: 'tutti gli attributi', cost: 20000, injRisk: '15%' },
};

async function loadTraining() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/squad`).then(r => r.json());
        if (!res.success) return;
        selectedTrainingPlayer = null;
        document.getElementById('selectedPlayerInfo').style.display = 'none';

        document.getElementById('trainingSquadList').innerHTML = res.data.sort((a, b) => b.overall - a.overall).map(p => `
            <div class="player-card training-player" id="tp_${p.id}" onclick="selectTrainingPlayer(${JSON.stringify(p).replace(/"/g, '&quot;')})">
                <div class="player-position">${p.position}</div>
                <div class="player-info">
                    <h4>${p.name} ${p.surname}${p.fitness < 70 ? ' <span class="badge-inj">😴 Stanca</span>' : ''}</h4>
                    <div class="player-details">
                        <span>⭐ OVR ${p.overall}</span>
                        <span>💪 ${p.fitness}%</span>
                        <span>😊 ${p.morale}%</span>
                    </div>
                </div>
                <div class="player-ovr">${p.overall}</div>
            </div>`).join('');
        renderTrainingTypes(null);
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

function renderTrainingTypes(player) {
    document.getElementById('trainingTypesList').innerHTML = Object.entries(TRAINING_TYPES_LOCAL).map(([id, tr]) => {
        const canUse = player && player.fitness >= 70;
        return `
        <div class="training-card">
            <div class="training-header">
                <span class="training-name">${tr.name}</span>
                <span class="training-cost">€${fmt(tr.cost)}</span>
            </div>
            <div class="training-desc">${tr.desc}</div>
            <div class="training-meta">
                <span>📈 ${tr.attrs}</span>
                <span class="inj-risk">⚠️ Rischio: ${tr.injRisk}</span>
            </div>
            <button class="btn ${canUse ? 'btn-primary' : ''}"
                ${!player ? 'disabled' : !canUse ? 'disabled' : ''}
                onclick="assignTraining(${player ? player.id : 0}, '${id}')">
                ${!player ? '← Seleziona giocatrice' : !canUse ? '😴 Troppo stanca' : `🏋️ Allena (€${fmt(tr.cost)})`}
            </button>
        </div>`;
    }).join('');
}

function selectTrainingPlayer(player) {
    selectedTrainingPlayer = player;
    document.querySelectorAll('.training-player').forEach(el => el.classList.remove('selected'));
    const el = document.getElementById(`tp_${player.id}`);
    if (el) el.classList.add('selected');
    const box = document.getElementById('selectedPlayerInfo');
    box.style.display = 'block';
    box.innerHTML = `
        <div class="selected-player-name">✅ ${player.name} ${player.surname}</div>
        <div class="selected-player-stats">OVR ${player.overall} | PAC ${player.pace} | SHO ${player.shooting} | PAS ${player.passing} | DRI ${player.dribbling} | DEF ${player.defending} | PHY ${player.physical}</div>
        <div class="selected-player-stats">💪 Fitness: ${player.fitness}% | 😊 Morale: ${player.morale}%</div>
        ${player.fitness < 70 ? '<div style="color:#ef4444;font-size:.8rem;margin-top:4px">⚠️ Fitness troppo bassa per allenarsi!</div>' : ''}`;
    renderTrainingTypes(player);
}
window.selectTrainingPlayer = selectTrainingPlayer;

async function assignTraining(playerId, trainingType) {
    if (!playerId) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/training/assign`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ player_id: playerId, training_type: trainingType })
        }).then(r => r.json());
        showToast(res.message, res.injured ? 'warning' : (res.success ? 'success' : 'error'));
        if (res.success) { loadTraining(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.assignTraining = assignTraining;

// ─────────────────────────────────────────────────────────────
// MERCATO – ACQUISTA
// ─────────────────────────────────────────────────────────────
async function loadMarketBuy() {
    try {
        const res = await fetch(`${API}/market/available`).then(r => r.json());
        if (!res.success) return;
        selectedBuyPlayer = null;
        document.getElementById('buyOfferPanel').innerHTML = '<p class="section-hint">← Seleziona una giocatrice dalla lista per fare un\'offerta.</p>';
        document.getElementById('marketList').innerHTML = res.data.map(p => `
            <div class="player-card market-player" id="mp_${p.id}" onclick="selectBuyPlayer(${JSON.stringify(p).replace(/"/g, '&quot;')})">
                <div class="player-position">${p.position}</div>
                <div class="player-info">
                    <h4>${p.name} ${p.surname}</h4>
                    <div class="player-details">
                        <span>🏟️ ${p.team_name || '—'}</span>
                        <span>⭐ OVR ${p.overall}</span>
                        <span>💰 €${fmt(p.value)}</span>
                    </div>
                </div>
                <div class="player-ovr">${p.overall}</div>
            </div>`).join('');
    } catch (e) { console.error(e); }
}

function selectBuyPlayer(player) {
    selectedBuyPlayer = player;
    document.querySelectorAll('.market-player').forEach(el => el.classList.remove('selected'));
    const el = document.getElementById(`mp_${player.id}`);
    if (el) el.classList.add('selected');
    document.getElementById('buyOfferPanel').innerHTML = `
        <div class="offer-player-info">
            <strong>${player.name} ${player.surname}</strong><br>
            <span>${player.position} | OVR ${player.overall} | Valore: €${fmt(player.value)}</span><br>
            <span style="font-size:.8rem;color:#94a3b8">PAC ${player.pace} | SHO ${player.shooting} | PAS ${player.passing} | DRI ${player.dribbling} | DEF ${player.defending} | PHY ${player.physical}</span>
        </div>
        <div class="form-group" style="margin-top:12px">
            <label>La tua offerta (€)</label>
            <input type="number" id="buyOfferInput" placeholder="Consigliato: €${fmt(player.value)}" oninput="updateOfferChance(${player.value})">
        </div>
        <div id="offerChanceInfo" style="font-size:.82rem;color:#64748b;margin-bottom:10px"></div>
        <button class="btn btn-primary" style="width:100%" onclick="submitBuyOffer(${player.id},${player.value})">💰 Invia Offerta</button>`;
}
window.selectBuyPlayer = selectBuyPlayer;

function updateOfferChance(value) {
    const offer = parseFloat(document.getElementById('buyOfferInput')?.value);
    if (!offer || isNaN(offer)) { document.getElementById('offerChanceInfo').textContent = ''; return; }
    const ratio = offer / value;
    const chance = ratio >= 1.3 ? '95%' : ratio >= 1.15 ? '75%' : ratio >= 1.0 ? '50%' : ratio >= 0.85 ? '25%' : '10%';
    const color  = ratio >= 1.15 ? '#10b981' : ratio >= 1.0 ? '#f59e0b' : '#ef4444';
    document.getElementById('offerChanceInfo').innerHTML = `<span style="color:${color}">Probabilità di accettazione: <strong>${chance}</strong></span>`;
}
window.updateOfferChance = updateOfferChance;

async function submitBuyOffer(playerId, value) {
    const offer = parseFloat(document.getElementById('buyOfferInput').value);
    if (!offer || isNaN(offer) || offer <= 0) { showToast('❌ Inserisci un\'offerta valida', 'error'); return; }
    showLoading(true);
    try {
        const res = await fetch(`${API}/market/buy`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ player_id: playerId, offer_amount: offer })
        }).then(r => r.json());
        showToast(res.message || (res.accepted ? '✅ Acquistata!' : '❌ Rifiutata'), res.accepted ? 'success' : 'warning');
        if (res.accepted) { loadMarketBuy(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.submitBuyOffer = submitBuyOffer;

// ─────────────────────────────────────────────────────────────
// MERCATO – VENDI
// ─────────────────────────────────────────────────────────────
async function loadMarketSell() {
    try {
        const res = await fetch(`${API}/squad`).then(r => r.json());
        if (!res.success) return;
        selectedSellPlayer = null;
        document.getElementById('sellOfferPanel').innerHTML = '<p class="section-hint">← Seleziona una giocatrice dalla lista.</p>';
        document.getElementById('sellSquadList').innerHTML = res.data.sort((a, b) => b.overall - a.overall).map(p => `
            <div class="player-card sell-player" id="sp_${p.id}" onclick="selectSellPlayer(${JSON.stringify(p).replace(/"/g, '&quot;')})">
                <div class="player-position">${p.position}</div>
                <div class="player-info">
                    <h4>${p.name} ${p.surname}</h4>
                    <div class="player-details">
                        <span>⭐ OVR ${p.overall}</span>
                        <span>💰 Valore: €${fmt(p.value)}</span>
                    </div>
                </div>
                <div class="player-ovr">${p.overall}</div>
            </div>`).join('');
    } catch (e) { console.error(e); }
}

function selectSellPlayer(player) {
    selectedSellPlayer = player;
    document.querySelectorAll('.sell-player').forEach(el => el.classList.remove('selected'));
    const el = document.getElementById(`sp_${player.id}`);
    if (el) el.classList.add('selected');
    document.getElementById('sellOfferPanel').innerHTML = `
        <div class="offer-player-info">
            <strong>${player.name} ${player.surname}</strong><br>
            <span>${player.position} | OVR ${player.overall} | Valore stimato: €${fmt(player.value)}</span>
        </div>
        <div class="form-group" style="margin-top:12px">
            <label>Prezzo richiesto (€)</label>
            <input type="number" id="sellPriceInput" placeholder="Es: €${fmt(player.value)}" oninput="updateSellChance(${player.value})">
        </div>
        <div id="sellChanceInfo" style="font-size:.82rem;color:#64748b;margin-bottom:10px"></div>
        <button class="btn btn-danger" style="width:100%" onclick="submitSellOffer(${player.id})">💸 Metti in Vendita</button>`;
}
window.selectSellPlayer = selectSellPlayer;

function updateSellChance(value) {
    const price = parseFloat(document.getElementById('sellPriceInput')?.value);
    if (!price || isNaN(price)) { document.getElementById('sellChanceInfo').textContent = ''; return; }
    const ratio = price / value;
    const chance = ratio <= 0.8 ? '90%' : ratio <= 1.0 ? '65%' : ratio <= 1.2 ? '35%' : '10%';
    const color  = ratio <= 0.9 ? '#10b981' : ratio <= 1.1 ? '#f59e0b' : '#ef4444';
    document.getElementById('sellChanceInfo').innerHTML = `<span style="color:${color}">Probabilità di vendita: <strong>${chance}</strong></span>`;
}
window.updateSellChance = updateSellChance;

async function submitSellOffer(playerId) {
    const price = parseFloat(document.getElementById('sellPriceInput').value);
    if (!price || isNaN(price) || price <= 0) { showToast('❌ Inserisci un prezzo valido', 'error'); return; }
    showLoading(true);
    try {
        const res = await fetch(`${API}/market/sell`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ player_id: playerId, asking_price: price })
        }).then(r => r.json());
        showToast(res.message, res.sold ? 'success' : 'warning');
        if (res.sold) { loadMarketSell(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.submitSellOffer = submitSellOffer;

// ─────────────────────────────────────────────────────────────
// SPONSOR
// ─────────────────────────────────────────────────────────────
async function loadSponsors() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/sponsors/available`).then(r => r.json());
        if (!res.success) return;
        sponsorsData = res.data;

        const currentDiv = document.getElementById('currentSponsorInfo');
        if (res.data.current) {
            const s = res.data.current;
            currentDiv.innerHTML = `
                <div class="current-sponsor-box">
                    <div class="sponsor-name">📺 ${s.sponsor_name}</div>
                    <div class="sponsor-payment">💰 €${fmt(s.payment_per_week)}/settimana</div>
                    <button class="btn btn-danger" onclick="cancelSponsorV3()">❌ Cancella Contratto</button>
                </div>`;
        } else {
            currentDiv.innerHTML = '<p>Nessuno sponsor attivo. Firma un contratto qui sotto!</p>';
        }
        renderSponsors();
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}

function renderSponsors() {
    if (!sponsorsData) return;
    const catLabels    = { legitimate:'✅ Legittimi', questionable:'⚠️ Dubbi', underground:'🕶️ Underground', criminal:'☠️ Criminali', absurd:'🤪 Assurdi' };
    const catBadgeCls  = { legitimate:'badge-leg', questionable:'badge-que', underground:'badge-ug', criminal:'badge-cri', absurd:'badge-abs' };
    const list         = document.getElementById('sponsorsList');
    const available    = sponsorsData.available.filter(s => s.category === currentSponsorCat);
    const hasCurrent   = !!sponsorsData.current;

    list.innerHTML = available.map(s => `
        <div class="sponsor-card cat-${s.category}">
            <div class="sponsor-header">
                <span class="sponsor-name-small">${s.name}</span>
                <span class="sponsor-pay">€${fmt(s.payment)}/sett.</span>
            </div>
            <div class="sponsor-desc">${s.description}</div>
            <div class="sponsor-meta">
                <span>📊 Rep min: ${s.reputation_required}</span>
                ${s.reputation_loss ? `<span class="rep-loss">⚠️ Rep: ${s.reputation_loss}/sett.</span>` : ''}
                <span class="badge ${catBadgeCls[s.category] || ''}">${catLabels[s.category]}</span>
            </div>
            <button class="btn btn-primary" ${hasCurrent ? 'disabled' : ''}
                onclick="signSponsorV3('${s.name.replace(/'/g, "\\'")}')">
                ${hasCurrent ? '📋 Hai già uno sponsor' : '✍️ Firma Contratto'}
            </button>
        </div>`).join('') || '<p style="color:#64748b">Nessuno sponsor disponibile in questa categoria.</p>';
}

async function signSponsorV3(name) {
    if (!confirm(`Firmare contratto con ${name}?`)) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/sponsors/sign`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ sponsor_name: name })
        }).then(r => r.json());
        showToast(res.message, res.success ? 'success' : 'error');
        if (res.success) { loadSponsors(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.signSponsorV3 = signSponsorV3;

async function cancelSponsorV3() {
    if (!confirm('Annullare il contratto sponsor?')) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/sponsors/cancel`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }
        }).then(r => r.json());
        showToast(res.message, res.success ? 'success' : 'error');
        if (res.success) { loadSponsors(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.cancelSponsorV3 = cancelSponsorV3;

// ─────────────────────────────────────────────────────────────
// COPPA NAZIONALE – Eliminazione diretta andata/ritorno
// ─────────────────────────────────────────────────────────────
async function loadCoppa() {
    showLoading(true);
    try {
        const res = await fetch(`${API}/coppa`).then(r => r.json());
        if (!res.success) { showToast('❌ Errore coppa', 'error'); return; }
        const { bracket, winner, status } = res.data;

        const view = document.getElementById('coppaView');
        if (!view) return;

        // Sostituisce tutto il contenuto della view
        view.innerHTML = `
            <div class="card" style="margin-bottom:16px">
                <h3>🏆 Coppa Nazionale</h3>
                <p style="color:#64748b;font-size:.82rem">
                    32 squadre · Eliminazione diretta andata/ritorno ·
                    Gol in trasferta doppi in caso di parità · Rigori se ancora pari
                </p>
                ${winner ? `<div style="margin-top:12px;padding:12px;background:#1a1a3e;border-radius:10px;text-align:center">
                    <div style="font-size:1.5rem">🏆</div>
                    <div style="font-size:1.1rem;font-weight:700;color:#f4c531">${winner}</div>
                    <div style="font-size:.8rem;color:#94a3b8">Vincitrice della Coppa Nazionale</div>
                </div>` : ''}
                ${status && status.current_stage ? `<div style="margin-top:8px;font-size:.82rem;color:#a78bfa">
                    ⚡ Turno in corso: <strong>${status.current_stage}</strong>
                </div>` : ''}
            </div>
            <div id="coppaStagesContainer"></div>`;

        // Ordine di visualizzazione dei turni
        const stageOrder = ['Primo Turno','Ottavi','Quarti','Semifinali','Finale'];
        const container  = document.getElementById('coppaStagesContainer');

        stageOrder.forEach(stageName => {
            const pairs = bracket[stageName];
            if (!pairs || pairs.length === 0) return;

            const stageDiv = document.createElement('div');
            stageDiv.className = 'card';
            stageDiv.style.marginBottom = '16px';
            stageDiv.innerHTML = `<h3 style="color:#a78bfa;margin-bottom:14px">📋 ${stageName}</h3>
                <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px">
                    ${pairs.map(pair => renderCoppaPair(pair)).join('')}
                </div>`;
            container.appendChild(stageDiv);
        });

    } catch (e) {
        console.error(e);
        showToast('❌ Errore caricamento coppa', 'error');
    } finally {
        showLoading(false);
    }
}

function renderCoppaPair(pair) {
    const andata  = pair.andata  || {};
    const ritorno = pair.ritorno || {};
    const agg     = pair.aggregate;

    // Nomi squadre (dalla partita di andata: home=squadra A, away=squadra B)
    const teamA = andata.home || ritorno.away || '?';
    const teamB = andata.away || ritorno.home || '?';

    const andataStr  = andata.played
        ? `<span style="color:#e2e8f0;font-weight:700">${andata.home_score} – ${andata.away_score}</span>`
        : `<span style="color:#4b5563">da giocare</span>`;

    const ritornoStr = ritorno.played
        ? `<span style="color:#e2e8f0;font-weight:700">${ritorno.home_score} – ${ritorno.away_score}</span>`
        : `<span style="color:#4b5563">da giocare</span>`;

    // Sezione aggregato (solo se entrambe giocate)
    let aggHtml = '';
    if (agg) {
        const winnerStyle = 'color:#f4c531;font-weight:700';
        let decisionLabel = '';
        if (agg.rigori) {
            decisionLabel = `<span style="color:#f87171;font-size:.72rem">🎯 Rigori</span>`;
        } else if (agg.totale_home !== agg.totale_away) {
            decisionLabel = `<span style="color:#34d399;font-size:.72rem">✅ Aggregato</span>`;
        } else {
            decisionLabel = `<span style="color:#f59e0b;font-size:.72rem">⚽ Gol trasferta</span>`;
        }

        aggHtml = `
            <div style="margin-top:10px;padding:8px;background:#1a1a3e;border-radius:8px;text-align:center">
                <div style="font-size:.72rem;color:#64748b;margin-bottom:4px">AGGREGATO ${decisionLabel}</div>
                <div style="font-size:1rem;font-weight:700">
                    <span style="${agg.winner === teamA ? winnerStyle : 'color:#94a3b8'}">${agg.totale_home}</span>
                    <span style="color:#4b5563;margin:0 6px">–</span>
                    <span style="${agg.winner === teamB ? winnerStyle : 'color:#94a3b8'}">${agg.totale_away}</span>
                </div>
                ${agg.totale_home === agg.totale_away ? `
                <div style="font-size:.72rem;color:#64748b;margin-top:4px">
                    Gol trasferta: ${teamA} ${agg.traf_home} – ${agg.traf_away} ${teamB}
                </div>` : ''}
                <div style="margin-top:6px;font-size:.8rem;color:#f4c531">
                    🏅 Passa: <strong>${agg.winner}</strong>
                </div>
            </div>`;
    }

    return `
    <div style="background:#0d0d2b;border:1px solid #1e1e40;border-radius:10px;padding:14px">
        <!-- Nomi squadre -->
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
            <span style="font-size:.88rem;font-weight:700;color:#e2e8f0;flex:1">${teamA}</span>
            <span style="color:#4b5563;font-size:.72rem;margin:0 8px">VS</span>
            <span style="font-size:.88rem;font-weight:700;color:#e2e8f0;flex:1;text-align:right">${teamB}</span>
        </div>
        <!-- Andata -->
        <div style="display:flex;justify-content:space-between;font-size:.78rem;padding:5px 0;border-bottom:1px solid #1e1e40">
            <span style="color:#64748b">🏠 Andata <span style="font-size:.68rem">(${teamA} in casa)</span></span>
            ${andataStr}
        </div>
        <!-- Ritorno -->
        <div style="display:flex;justify-content:space-between;font-size:.78rem;padding:5px 0">
            <span style="color:#64748b">✈️ Ritorno <span style="font-size:.68rem">(${teamB} in casa)</span></span>
            ${ritornoStr}
        </div>
        ${aggHtml}
    </div>`;
}
window.switchCoppaTab = function(){}; // Compatibilità con index.html (tab non più usate)

// ─────────────────────────────────────────────────────────────
// LOGHI VIEW
// ─────────────────────────────────────────────────────────────
async function loadLogosView() {
    const grid = document.getElementById('allLogosGrid');
    if (!grid) return;
    try {
        const res   = await fetch(`${API}/teams/all`).then(r => r.json());
        const teams = res.success ? res.data : [];
        grid.innerHTML = teams.map(t => {
            const isMine   = t.is_player_team;
            const overrides= window.loadLogoOverrides ? window.loadLogoOverrides() : {};
            const isCustom = !!overrides[t.name];
            return `<div style="background:#0a0a1a;border:1px solid ${isMine ? '#f4c531' : '#1e1e40'};border-radius:12px;
                        padding:18px 12px 14px;display:flex;flex-direction:column;align-items:center;gap:10px;
                        cursor:${isMine ? 'pointer' : 'default'}"
                     ${isMine ? `onclick="openLogoEditor('${t.name.replace(/'/g, "\\'")}')"` : ''}>
                ${window.getLogo ? window.getLogo(t.name, 80) : ''}
                <div style="font-size:.78rem;font-weight:600;text-align:center;color:#e2e8f0">${t.name}</div>
                ${isMine    ? '<span style="font-size:.68rem;color:#f4c531;font-weight:700">✏️ TUA SQUADRA</span>' : ''}
                ${isCustom  ? '<span style="font-size:.65rem;color:#10b981">✅ Personalizzato</span>' : ''}
            </div>`;
        }).join('');
    } catch (e) {
        if (grid) grid.innerHTML = '<p style="color:#64748b">Avvia prima il gioco per vedere i loghi.</p>';
    }
}

// ─────────────────────────────────────────────────────────────
// ALLENATRICI
// ─────────────────────────────────────────────────────────────
async function loadCoachesView() {
    showLoading(true);
    const view = document.getElementById('coachesView');
    if (!view) {
        // Crea la view se non esiste nel DOM
        const main = document.querySelector('main.main-content');
        if (main) {
            const div    = document.createElement('div');
            div.id       = 'coachesView';
            div.className= 'view';
            main.appendChild(div);
        }
    }
    try {
        const [myRes, rankRes, marketRes] = await Promise.all([
            fetch(`${API}/coach/my`).then(r => r.json()),
            fetch(`${API}/coach/ranking`).then(r => r.json()),
            fetch(`${API}/coach/market`).then(r => r.json()),
        ]);

        const el = document.getElementById('coachesView');
        if (!el) return;
        el.classList.add('active');
        document.querySelectorAll('.view').forEach(v => { if (v.id !== 'coachesView') v.classList.remove('active'); });

        const coach  = myRes.success ? myRes.data : null;
        const rank   = rankRes.success ? rankRes.data : [];
        const market = marketRes.success ? marketRes.data : [];

        el.innerHTML = `
            <!-- La tua allenatrice -->
            <div class="card" style="margin-bottom:16px">
                <h3>🎽 La Tua Allenatrice</h3>
                ${coach ? renderCoachCard(coach, true) : `
                    <p style="color:#64748b">Nessuna allenatrice ingaggiata.</p>`}
            </div>

            <!-- Classifica allenatrici -->
            <div class="card" style="margin-bottom:16px">
                <h3>🏆 Classifica Allenatrici</h3>
                <table style="width:100%;border-collapse:collapse;font-size:.82rem">
                    <thead><tr style="color:#64748b;text-align:left">
                        <th style="padding:6px">#</th>
                        <th>Nome</th>
                        <th>Squadra</th>
                        <th>OVR</th>
                        <th>Abilità</th>
                        <th>V-P-S</th>
                        <th>Pt</th>
                    </tr></thead>
                    <tbody>
                    ${rank.slice(0, 15).map(r => `
                        <tr style="border-bottom:1px solid #1e1e40;color:${r.team_name === (coach?.team_name || '') ? '#f4c531' : '#e2e8f0'}">
                            <td style="padding:6px">${r.rank}</td>
                            <td>${r.name}</td>
                            <td style="color:#94a3b8;font-size:.75rem">${r.team_name}</td>
                            <td><span style="color:${overallColor(r.overall)};font-weight:700">${r.overall}</span></td>
                            <td style="color:#a78bfa;font-size:.75rem">${r.special_ability || '—'}</td>
                            <td>${r.wins}-${r.draws}-${r.losses}</td>
                            <td><strong>${r.points}</strong></td>
                        </tr>`).join('')}
                    </tbody>
                </table>
            </div>

            <!-- Mercato allenatrici -->
            <div class="card">
                <h3>💼 Mercato Allenatrici</h3>
                <p style="color:#64748b;font-size:.82rem;margin-bottom:12px">
                    Ingaggiare una nuova allenatrice costerà il suo stipendio mensile anticipato e licenzierà quella attuale (con buonuscita).
                </p>
                <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px">
                    ${market.slice(0, 20).map(c => renderCoachCard(c, false)).join('')}
                </div>
            </div>`;
    } catch (e) {
        console.error(e);
        showToast('❌ Errore caricamento allenatrici', 'error');
    } finally {
        showLoading(false);
    }
}

function renderCoachCard(coach, isMine) {
    const ab   = coach.ability_data || {};
    const tier = ab.tier || 1;
    const tierColor = tier === 3 ? '#ef4444' : tier === 2 ? '#f59e0b' : '#34d399';
    const tierLabel = tier === 3 ? '☠️ Underground' : tier === 2 ? '⚠️ Grigia' : '✅ Pulita';

    const palmaresHtml = coach.palmares && coach.palmares.length
        ? coach.palmares.map(p => `<li>${p.year} — ${p.trophy} (${p.club})</li>`).join('')
        : '<li style="color:#64748b">Nessun trofeo</li>';

    const expHtml = coach.experience && coach.experience.length
        ? coach.experience.slice(0, 3).map(e => `<li>${e.club} (${e.from_year}–${e.to_year})</li>`).join('')
        : '';

    return `
    <div style="background:#0d0d2b;border:1px solid ${isMine ? '#f4c531' : '#1e1e40'};border-radius:12px;padding:16px">
        ${isMine ? '<div style="color:#f4c531;font-size:.75rem;font-weight:700;margin-bottom:8px">⭐ TUA ALLENATRICE</div>' : ''}
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px">
            <div>
                <div style="font-size:1rem;font-weight:700;color:#e2e8f0">${coach.name} ${coach.surname}</div>
                <div style="font-size:.78rem;color:#94a3b8">${coach.age} anni | ${coach.nationality}</div>
            </div>
            <div style="font-size:1.4rem;font-weight:900;color:${overallColor(coach.overall)}">${coach.overall}</div>
        </div>

        <!-- Abilità speciale -->
        <div style="background:#1a1a3e;border-radius:8px;padding:10px;margin-bottom:10px">
            <div style="font-size:.75rem;color:${tierColor};font-weight:700;margin-bottom:4px">
                ⚡ ABILITÀ: ${ab.name || coach.special_ability} <span style="float:right">${tierLabel}</span>
            </div>
            <div style="font-size:.78rem;color:#94a3b8">${ab.description || '—'}</div>
            ${ab.flavor ? `<div style="font-size:.7rem;color:#4b5563;margin-top:4px;font-style:italic">${ab.flavor}</div>` : ''}
        </div>

        <!-- Stats -->
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:.78rem;margin-bottom:10px">
            <div><span style="color:#64748b">Stipendio</span><br><strong>€${fmt(coach.salary)}/sett.</strong></div>
            <div><span style="color:#64748b">Reputazione</span><br><strong>${coach.reputation}/100</strong></div>
            <div><span style="color:#64748b">Contratto</span><br><strong>${coach.contract_years} anni</strong></div>
            <div><span style="color:#64748b">Trofei</span><br><strong>${coach.palmares ? coach.palmares.length : 0} 🏆</strong></div>
        </div>

        <!-- Filosofia -->
        ${coach.philosophy ? `<div style="font-size:.72rem;color:#64748b;font-style:italic;margin-bottom:8px">"${coach.philosophy}"</div>` : ''}

        <!-- Palmares (collassabile) -->
        <details style="font-size:.75rem;margin-bottom:8px">
            <summary style="cursor:pointer;color:#a78bfa">🏆 Palmares (${coach.palmares ? coach.palmares.length : 0} trofei)</summary>
            <ul style="margin:6px 0 0 16px;color:#94a3b8">${palmaresHtml}</ul>
        </details>

        ${expHtml ? `<details style="font-size:.75rem;margin-bottom:10px">
            <summary style="cursor:pointer;color:#a78bfa">🏟️ Esperienze</summary>
            <ul style="margin:6px 0 0 16px;color:#94a3b8">${expHtml}</ul>
        </details>` : ''}

        <!-- Azione -->
        ${!isMine
            ? `<button class="btn btn-primary" style="width:100%" onclick="hireCoach(${coach.id}, '${(coach.name+' '+coach.surname).replace(/'/g,"\\'")}', ${coach.salary})">
                💼 Ingaggia (€${fmt(coach.salary)}/sett.)
               </button>`
            : `<button class="btn btn-danger" style="width:100%" onclick="fireCoach()">🚪 Esonera</button>`
        }
    </div>`;
}

async function hireCoach(coachId, name, salary) {
    if (!confirm(`Ingaggiare ${name}?\n\nCosto: €${fmt(salary)} subito + stipendio settimanale.\nL'allenatrice attuale sarà licenziata (con buonuscita).`)) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/coach/hire`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ coach_id: coachId })
        }).then(r => r.json());
        showToast(res.message || (res.success ? '✅ Ingaggiata!' : '❌ Errore'), res.success ? 'success' : 'error');
        if (res.success) { loadCoachesView(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.hireCoach = hireCoach;

async function fireCoach() {
    if (!confirm('Esonerare l\'allenatrice attuale?\n\nVerrà pagata la buonuscita contrattuale.')) return;
    showLoading(true);
    try {
        const res = await fetch(`${API}/coach/fire`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }
        }).then(r => r.json());
        showToast(res.message || (res.success ? '👋 Esonerata' : '❌ Errore'), res.success ? 'success' : 'error');
        if (res.success) { loadCoachesView(); loadDashboard(); }
    } catch (e) {
        console.error(e);
    } finally {
        showLoading(false);
    }
}
window.fireCoach = fireCoach;

// ─────────────────────────────────────────────────────────────
console.log('✅ DONNA FC main.js caricato – tutto operativo!');
