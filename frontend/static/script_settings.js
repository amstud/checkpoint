const avatarInput = document.getElementById('avatar');

if (avatarInput) {
  avatarInput.addEventListener('change', function() {
    const file = this.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = function(e) {
        document.querySelector('.profile img').src = e.target.result;
      };
      reader.readAsDataURL(file);
    }
  });
}
