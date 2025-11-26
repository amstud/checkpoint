// static/script_messages.js

document.addEventListener("DOMContentLoaded", () => {
    // ==========================
    // 1) Auto-scroll en bas
    // ==========================
    const messagesScroll = document.getElementById("messagesScroll");
    if (messagesScroll) {
        messagesScroll.scrollTop = messagesScroll.scrollHeight;
    }

    // ==========================
    // 2) Filtre de la liste DM
    // ==========================
    const dmSearchInput = document.getElementById("dmSearchInput");
    if (dmSearchInput) {
        dmSearchInput.addEventListener("input", () => {
            const query = dmSearchInput.value.trim().toLowerCase();
            const items = document.querySelectorAll(".dm-list .dm-item");

            items.forEach((item) => {
                const name = (item.dataset.name || "").toLowerCase();
                const match = !query || name.includes(query);
                item.classList.toggle("hidden", !match);
            });
        });
    }

    // ==========================
    // 3) Plus button (upload)
    // ==========================
    const plusBtn = document.querySelector(".message-plus-btn");
    if (plusBtn) {
        // Crée un input file caché si besoin
        let fileInput = document.getElementById("messageFileInput");
        if (!fileInput) {
            fileInput = document.createElement("input");
            fileInput.type = "file";
            fileInput.id = "messageFileInput";
            fileInput.multiple = true;
            fileInput.style.display = "none";
            document.body.appendChild(fileInput);
        }

        plusBtn.addEventListener("click", (e) => {
            e.preventDefault();
            fileInput.click();
        });

        // (facultatif) simple log quand des fichiers sont choisis
        fileInput.addEventListener("change", () => {
            if (fileInput.files && fileInput.files.length > 0) {
                console.log("Files selected:", Array.from(fileInput.files));
                // Ici plus tard : pré-visualisation / upload AJAX si tu veux
            }
        });
    }

    // ==========================
    // 4) Enter pour envoyer
    // ==========================
    const messageForm  = document.querySelector(".message-input-bar");
    const messageInput = document.getElementById("chatMessageInput");

    if (messageForm && messageInput) {
        // Si un jour tu passes l’input en <textarea>, ça gère aussi :
        messageInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                // Empêche le retour à la ligne dans un textarea
                e.preventDefault();
                const value = messageInput.value.trim();
                if (value !== "") {
                    messageForm.submit();
                }
            }
        });
    }
});
