document.addEventListener('DOMContentLoaded', function () {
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

    cancelBtn.addEventListener('click', function (e) {
        e.preventDefault();
        closeDeleteModal();
    });

    backdrop.addEventListener('click', closeDeleteModal);
});
