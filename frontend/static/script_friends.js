document.addEventListener('DOMContentLoaded', function () {
    /* ============================
       MODALE SUPPRESSION D'AMI
       ============================ */
    const deleteButtons = document.querySelectorAll('.delete-friend-btn');
    const backdrop = document.getElementById('deleteModalBackdrop');
    const modal = document.getElementById('deleteFriendModal');
    const friendNameSpan = document.getElementById('deleteFriendName');
    const deleteForm = document.getElementById('deleteFriendForm');
    const cancelBtn = document.getElementById('cancelDeleteBtn');

    function openDeleteModal(friendName, actionUrl) {
        friendNameSpan.textContent = friendName;
        deleteForm.setAttribute('action', actionUrl);

        backdrop.hidden = false;
        modal.hidden = false;
        document.body.classList.add("modal-open");
    }

    function closeDeleteModal() {
        backdrop.hidden = true;
        modal.hidden = true;
        document.body.classList.remove("modal-open");
    }

    deleteButtons.forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const friendName = this.dataset.friend;
            const parentForm = this.closest('form');
            const actionUrl = parentForm ? parentForm.getAttribute('action') : '#';
            openDeleteModal(friendName, actionUrl);
        });
    });

    if (cancelBtn && backdrop) {
        cancelBtn.addEventListener('click', function (e) {
            e.preventDefault();
            closeDeleteModal();
        });

        backdrop.addEventListener('click', closeDeleteModal);
    }

    /* ============================
       MENU "3 POINTS" + PLANNING
       ============================ */

    const menuToggles = document.querySelectorAll(".friend-menu-toggle");
    const menus = document.querySelectorAll(".friend-menu-dropdown");

    function closeAllMenus() {
        menus.forEach(menu => menu.classList.add("hidden"));
    }

    // Ouvrir / fermer le menu quand on clique sur les 3 points
    menuToggles.forEach(toggle => {
        toggle.addEventListener("click", (event) => {
            event.stopPropagation(); // ne remonte pas jusqu'au document

            const menu = toggle.parentElement.querySelector(".friend-menu-dropdown");
            const isOpen = !menu.classList.contains("hidden");

            // Fermer tous les autres menus
            closeAllMenus();

            // Ouvrir seulement celui sur lequel on vient de cliquer
            if (!isOpen) {
                menu.classList.remove("hidden");
            }
        });
    });

    // Cliquer n'importe où ailleurs ferme les menus
    document.addEventListener("click", () => {
        closeAllMenus();
    });

    // Bouton "Consulter planning"
    const planningButtons = document.querySelectorAll(".view-planning-btn");

    planningButtons.forEach(btn => {
        btn.addEventListener("click", (event) => {
            event.stopPropagation();

            const menu = btn.closest(".friend-menu-dropdown");
            const username = menu?.dataset.friendUsername;

            if (!username) {
                console.warn("Impossible de récupérer le username pour le planning.");
                return;
            }

            // 👉 URL de la page planning de l'ami
            const url = `/friends/${encodeURIComponent(username)}/planning`;

            window.location.href = url;
        });
    });
});
