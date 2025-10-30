// script_profile_panel.js

// ------- Références -------
const openBtn = document.getElementById('openProfile');
const panel = document.getElementById('profilePanel');
const backdrop = document.getElementById('profileBackdrop');
const closeBtn = document.getElementById('ppClose');

// Elements statut (mini-profil + panel)
const meBtn = document.getElementById('openProfile');
const meStatusDot = document.getElementById('meStatusDot');
const meStatusText = document.getElementById('meStatusText');
const ppStatusDot = document.getElementById('ppStatusDot');
const ppStatusText = document.getElementById('ppStatusText');

// ------- Helpers -------

// Positionne le panneau pour qu'il RECOUVRE le mini-profil
function positionPanelFromButton() {
    if (!openBtn || !panel) return;

    // on rend visible (sans animation) le temps de mesurer
    panel.hidden = false;
    panel.classList.remove('is-open');
    panel.style.visibility = 'hidden';

    const r = openBtn.getBoundingClientRect();

    // coordonnées pour couvrir le mini-profil :
    // - même gauche
    // - bas du panneau aligné sur le bas du mini-profil
    const desiredLeft = r.left;
    const desiredTop = r.top + r.height - panel.offsetHeight;

    // garde-fous (bords d’écran)
    const margin = 16;
    const left = Math.max(margin, Math.min(desiredLeft, window.innerWidth - panel.offsetWidth - margin));
    const top = Math.max(margin, Math.min(desiredTop, window.innerHeight - panel.offsetHeight - margin));

    panel.style.left = `${left}px`;
    panel.style.top = `${top}px`;

    // prêt pour l'animation
    panel.style.visibility = 'visible';
}

// Met à jour les indicateurs de statut (mini-profil + panel)
function updateStatusUI(status) {
    const map = {
        online: { cls: 'dot-online', text: 'Online' },
        idle: { cls: 'dot-idle', text: 'Idle' },
        dnd: { cls: 'dot-dnd', text: 'Do Not Disturb' },
        invisible: { cls: 'dot-invisible', text: 'Invisible' },
    };
    const info = map[status] || map.online;

    if (ppStatusDot) ppStatusDot.className = `dot ${info.cls}`;
    if (ppStatusText) ppStatusText.textContent = info.text;

    if (meStatusDot) meStatusDot.className = `dot ${info.cls}`;

    const ppAvatarDot = document.getElementById('ppAvatarDot');
    if (ppAvatarDot) ppAvatarDot.className = `pp-avatar-dot ${info.cls}`; // online/idle/dnd/invisible

    if (meStatusText) meStatusText.textContent = info.text;

    if (meBtn) {
        meBtn.classList.remove('status-online', 'status-idle', 'status-dnd', 'status-invisible');
        meBtn.classList.add(`status-${status}`);
    }
}

// ------- Open / Close -------
function openPanel() {
    positionPanelFromButton();

    // animation d'ouverture (transform-origin: bottom left en CSS)
    requestAnimationFrame(() => {
        backdrop.hidden = false;
        panel.classList.add('is-open');
    });
}

function closePanel() {
    panel.classList.remove('is-open');
    setTimeout(() => {
        backdrop.hidden = true;
        panel.hidden = true;
    }, 230); // durée > à la transition CSS (.22s)
}

if (openBtn) openBtn.addEventListener('click', openPanel);
if (backdrop) backdrop.addEventListener('click', closePanel);
if (closeBtn) closeBtn.addEventListener('click', closePanel);
window.addEventListener('keydown', (e) => { if (e.key === 'Escape') closePanel(); });

// ------- Changement de statut (UI + fermeture auto) -------
document.querySelectorAll('.pp-status').forEach((btn) => {
    btn.addEventListener('click', () => {
        const status = btn.dataset.status;

        document.querySelectorAll('.pp-status').forEach(b => b.classList.remove('is-current'));
        btn.classList.add('is-current');

        updateStatusUI(status);

        // Optionnel: POST serveur
        // fetch('/me/status', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status}) });

        closePanel();
    });
});

// Sync classe mini-profil au chargement (si statut déjà rendu côté serveur)
(() => {
    const initial =
        (meStatusText && meStatusText.textContent || 'Online').toLowerCase().replace(/\s+/g, '');
    if (['online', 'idle', 'dnd', 'invisible'].includes(initial)) {
        updateStatusUI(initial);
    }

    const ppHeaderDot = document.getElementById('ppHeaderDot');
    if (ppHeaderDot) {
        ppHeaderDot.className = `dot ${info.cls}`;
    }

})();
