/**
 * DONNA FC - logos.js
 * Sistema loghi squadre: generazione SVG, editor, persistenza localStorage
 */

// ─────────────────────────────────────────────────────────────
// GENERATORE LOGHI SVG
// Crea un logo SVG unico per ogni squadra basandosi sul nome
// ─────────────────────────────────────────────────────────────

const LOGO_COLORS = [
    ['#a78bfa','#4c1d95'], ['#f4c531','#92400e'], ['#34d399','#064e3b'],
    ['#f87171','#7f1d1d'], ['#60a5fa','#1e3a8a'], ['#fb923c','#7c2d12'],
    ['#e879f9','#701a75'], ['#2dd4bf','#134e4a'], ['#facc15','#713f12'],
    ['#a3e635','#365314'], ['#38bdf8','#0c4a6e'], ['#c084fc','#581c87'],
];

const LOGO_SHAPES = ['hexagon', 'shield', 'circle', 'diamond', 'star'];

function getLogoSeed(name) {
    let hash = 0;
    for (let i = 0; i < name.length; i++) {
        hash = ((hash << 5) - hash) + name.charCodeAt(i);
        hash |= 0;
    }
    return Math.abs(hash);
}

function getInitials(name) {
    const words = name.replace(/[^a-zA-Z\s]/g, '').trim().split(/\s+/);
    if (words.length === 1) return words[0].substring(0, 2).toUpperCase();
    return (words[0][0] + (words[1] ? words[1][0] : words[0][1])).toUpperCase();
}

function generateLogoSVG(name, size = 60) {
    const seed    = getLogoSeed(name);
    const colors  = LOGO_COLORS[seed % LOGO_COLORS.length];
    const shape   = LOGO_SHAPES[seed % LOGO_SHAPES.length];
    const initials= getInitials(name);
    const c       = size / 2;
    const r       = size * 0.42;
    const primary = colors[0];
    const dark    = colors[1];

    let shapePath = '';

    if (shape === 'shield') {
        const w = size * 0.82, h = size * 0.88;
        const x = (size - w) / 2, y = (size - h) / 2;
        shapePath = `<path d="M${c},${y+h} Q${x},${y+h*0.6} ${x},${y+h*0.35} L${x},${y} L${c},${y+h*0.12} L${x+w},${y} L${x+w},${y+h*0.35} Q${x+w},${y+h*0.6} ${c},${y+h}Z" fill="${dark}" stroke="${primary}" stroke-width="${size*0.04}"/>`;
    } else if (shape === 'hexagon') {
        const pts = [];
        for (let i = 0; i < 6; i++) {
            const angle = (Math.PI / 3) * i - Math.PI / 6;
            pts.push(`${c + r * Math.cos(angle)},${c + r * Math.sin(angle)}`);
        }
        shapePath = `<polygon points="${pts.join(' ')}" fill="${dark}" stroke="${primary}" stroke-width="${size*0.04}"/>`;
    } else if (shape === 'diamond') {
        const pad = size * 0.08;
        shapePath = `<polygon points="${c},${pad} ${size-pad},${c} ${c},${size-pad} ${pad},${c}" fill="${dark}" stroke="${primary}" stroke-width="${size*0.04}"/>`;
    } else if (shape === 'star') {
        const pts = [];
        for (let i = 0; i < 10; i++) {
            const angle  = (Math.PI / 5) * i - Math.PI / 2;
            const radius = i % 2 === 0 ? r : r * 0.45;
            pts.push(`${c + radius * Math.cos(angle)},${c + radius * Math.sin(angle)}`);
        }
        shapePath = `<polygon points="${pts.join(' ')}" fill="${dark}" stroke="${primary}" stroke-width="${size*0.04}"/>`;
    } else {
        // circle
        shapePath = `<circle cx="${c}" cy="${c}" r="${r}" fill="${dark}" stroke="${primary}" stroke-width="${size*0.04}"/>`;
    }

    const fontSize = size * 0.28;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
        <defs>
            <radialGradient id="bg_${seed}" cx="50%" cy="30%" r="70%">
                <stop offset="0%" stop-color="${primary}" stop-opacity="0.25"/>
                <stop offset="100%" stop-color="transparent"/>
            </radialGradient>
        </defs>
        ${shapePath}
        <rect x="0" y="0" width="${size}" height="${size}" fill="url(#bg_${seed})" rx="${size*0.1}"/>
        <text x="${c}" y="${c + fontSize*0.38}" text-anchor="middle" dominant-baseline="middle"
              font-family="'Arial Black',Arial,sans-serif" font-weight="900"
              font-size="${fontSize}" fill="${primary}" letter-spacing="1">${initials}</text>
    </svg>`;
}

// ─────────────────────────────────────────────────────────────
// LOGO CON OVERRIDE PERSONALIZZATO
// ─────────────────────────────────────────────────────────────

function loadLogoOverrides() {
    try {
        return JSON.parse(localStorage.getItem('donnafc_logos') || '{}');
    } catch(e) { return {}; }
}

function saveLogoOverride(teamName, svgString) {
    const overrides = loadLogoOverrides();
    overrides[teamName] = svgString;
    localStorage.setItem('donnafc_logos', JSON.stringify(overrides));
}

function getLogo(teamName, size = 60) {
    const overrides = loadLogoOverrides();
    if (overrides[teamName]) {
        // Logo personalizzato: rescala
        return overrides[teamName].replace(/width="\d+"/, `width="${size}"`).replace(/height="\d+"/, `height="${size}"`);
    }
    return generateLogoSVG(teamName, size);
}
window.getLogo = getLogo;
window.loadLogoOverrides = loadLogoOverrides;

// ─────────────────────────────────────────────────────────────
// EDITOR LOGHI (per la squadra del giocatore)
// ─────────────────────────────────────────────────────────────

let _editingTeam = null;

function openLogoEditor(teamName) {
    _editingTeam = teamName;

    // Crea modal on-the-fly se non esiste
    let modal = document.getElementById('logoEditorModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'logoEditorModal';
        modal.style.cssText = `position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.7);z-index:9999;display:flex;align-items:center;justify-content:center`;
        modal.innerHTML = `
            <div style="background:#0d0d2b;border:1px solid #a78bfa;border-radius:16px;padding:28px;max-width:420px;width:90%;color:#e2e8f0">
                <h3 style="margin:0 0 6px;color:#a78bfa">🛡️ Personalizza Logo</h3>
                <p id="logoEditorTeamName" style="color:#94a3b8;font-size:.85rem;margin:0 0 18px"></p>
                <div style="display:flex;gap:12px;align-items:center;margin-bottom:18px">
                    <div id="logoEditorPreview" style="flex-shrink:0"></div>
                    <div style="flex:1;font-size:.8rem;color:#64748b">Anteprima del logo attuale.<br>Puoi caricare un'immagine SVG o PNG per personalizzarlo.</div>
                </div>
                <div style="margin-bottom:14px">
                    <label style="font-size:.82rem;color:#94a3b8;display:block;margin-bottom:6px">Carica immagine (SVG o PNG, max 200KB)</label>
                    <input type="file" id="logoFileInput" accept=".svg,.png,.jpg,.jpeg"
                           style="width:100%;padding:8px;background:#1e1e40;border:1px solid #2d2d60;border-radius:8px;color:#e2e8f0;font-size:.82rem">
                </div>
                <div style="display:flex;gap:10px">
                    <button onclick="applyLogoUpload()" class="btn btn-primary" style="flex:1">✅ Applica</button>
                    <button onclick="resetLogo()" class="btn" style="flex:1">🔄 Reset Default</button>
                    <button onclick="closeLogoEditor()" class="btn" style="flex:1">✕ Chiudi</button>
                </div>
            </div>`;
        document.body.appendChild(modal);
    }

    document.getElementById('logoEditorTeamName').textContent = teamName;
    document.getElementById('logoEditorPreview').innerHTML = getLogo(teamName, 80);
    modal.style.display = 'flex';
}
window.openLogoEditor = openLogoEditor;

function closeLogoEditor() {
    const m = document.getElementById('logoEditorModal');
    if (m) m.style.display = 'none';
}
window.closeLogoEditor = closeLogoEditor;

function applyLogoUpload() {
    const file = document.getElementById('logoFileInput').files[0];
    if (!file) { alert('Seleziona un file prima.'); return; }
    if (file.size > 200 * 1024) { alert('File troppo grande (max 200KB).'); return; }

    const reader = new FileReader();
    reader.onload = (e) => {
        let content = e.target.result;
        if (file.type === 'image/svg+xml' || file.name.endsWith('.svg')) {
            saveLogoOverride(_editingTeam, content);
        } else {
            // Converti in SVG wrapper
            const svgWrapper = `<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80" viewBox="0 0 80 80">
                <image href="${content}" width="80" height="80" clip-path="circle(38px at 40px 40px)"/>
            </svg>`;
            saveLogoOverride(_editingTeam, svgWrapper);
        }
        document.getElementById('logoEditorPreview').innerHTML = getLogo(_editingTeam, 80);
        // Aggiorna header se è la squadra del giocatore
        updateHeaderLogo();
        closeLogoEditor();
    };

    if (file.type === 'image/svg+xml' || file.name.endsWith('.svg')) {
        reader.readAsText(file);
    } else {
        reader.readAsDataURL(file);
    }
}
window.applyLogoUpload = applyLogoUpload;

function resetLogo() {
    if (!_editingTeam) return;
    const overrides = loadLogoOverrides();
    delete overrides[_editingTeam];
    localStorage.setItem('donnafc_logos', JSON.stringify(overrides));
    document.getElementById('logoEditorPreview').innerHTML = getLogo(_editingTeam, 80);
    updateHeaderLogo();
    closeLogoEditor();
}
window.resetLogo = resetLogo;

function updateHeaderLogo() {
    const name  = window._myTeamName;
    if (!name) return;
    let logoEl = document.getElementById('headerLogo');
    if (!logoEl) {
        logoEl = document.createElement('span');
        logoEl.id = 'headerLogo';
        logoEl.style.cssText = 'display:inline-flex;align-items:center;vertical-align:middle;margin-right:8px';
        const header = document.getElementById('teamName');
        if (header && header.parentNode) header.parentNode.insertBefore(logoEl, header);
    }
    logoEl.innerHTML = getLogo(name, 32);
}
window.updateHeaderLogo = updateHeaderLogo;

console.log('✅ logos.js caricato');
