// static/script_friends.js

document.addEventListener('DOMContentLoaded', function () {
    // ===============================
    // 1) Modal "Delete friend"
    // ===============================
    const deleteButtons = document.querySelectorAll('.delete-friend-btn');
    const backdrop = document.getElementById('deleteModalBackdrop');
    const modal = document.getElementById('deleteFriendModal');
    const friendNameSpan = document.getElementById('deleteFriendName');
    const deleteForm = document.getElementById('deleteFriendForm');
    const cancelBtn = document.getElementById('cancelDeleteBtn');

    function openDeleteModal(friendName, actionUrl) {
        if (!modal || !backdrop) return;

        friendNameSpan.textContent = friendName;
        deleteForm.setAttribute('action', actionUrl);

        backdrop.hidden = false;
        modal.hidden = false;
        document.body.classList.add("modal-open");
    }

    function closeDeleteModal() {
        if (!modal || !backdrop) return;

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

    if (cancelBtn) {
        cancelBtn.addEventListener('click', function (e) {
            e.preventDefault();
            closeDeleteModal();
        });
    }

    if (backdrop) {
        backdrop.addEventListener('click', closeDeleteModal);
    }

    // ===============================
    // 2) Barre de recherche DM
    // ===============================
    const dmSearchInput = document.getElementById('dmSearchInput');
    if (dmSearchInput) {
        const dmItems = Array.from(document.querySelectorAll('.dm-list .dm-item'));

        dmSearchInput.addEventListener('input', function () {
            const q = this.value.trim().toLowerCase();

            dmItems.forEach(li => {
                const name = (li.dataset.name || '').toLowerCase();
                li.style.display = (!q || name.includes(q)) ? '' : 'none';
            });
        });
    }
});
