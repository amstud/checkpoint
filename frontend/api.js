<script>
  // Base URL de l'API — remplace par l’URL Render
  const API_BASE = "https://checkpoint-api.onrender.com";

  async function api(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options
    });
    if (!res.ok) throw new Error(`API ${res.status}`);
    return res.json();
  }

  // Exemple: ping à l’ouverture (peut servir à afficher un badge "API OK")
  api("/health").then(console.log).catch(console.error);

  // Exemple: changer le statut quand l’utilisateur clique dans ton panneau
  async function setStatus(status) {
    try {
      await api("/me/status", { method: "POST", body: JSON.stringify({ status }) });
      // mets à jour la pastille déjà gérée dans profile.js si besoin
    } catch(e) { console.error(e); }
  }
  window.setStatus = setStatus;

  // Exemple: inscription / login à brancher quand l’équipe "compte" sera prête
  async function register(email, password, username) {
    return api("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, username })
    });
  }
  async function login(email, password) {
    return api("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    });
  }
  window.register = register;
  window.login = login;
</script>
