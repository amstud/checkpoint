const container = document.querySelector('.container')
const  registerBtn = document.querySelector('.register-btn')
const loginBtn = document.querySelector('.login-btn')

if (registerBtn) {
  registerBtn.addEventListener('click', () => container.classList.add('active'));
}
if (loginBtn) {
  loginBtn.addEventListener('click', () => container.classList.remove('active'));
}

/* ---------- Validation du formulaire d'inscription ---------- */
const registerForm = document.getElementById('registerForm');
const usernameInput = document.getElementById('registerUsername');
const passwordInput = document.getElementById('registerPassword');
const usernameError = document.getElementById('usernameError');
const passwordError = document.getElementById('passwordError');

/*
  Règles de mot de passe (recommandées):
  - minimum 8 caractères
  - au moins une minuscule
  - au moins une majuscule
  - au moins un chiffre
  - au moins un caractère spécial (non alphanumérique)
*/
const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,}$/;

function validateUsername() {
  const v = usernameInput.value.trim();
  if (v.length < 4) {
    usernameError.textContent = 'L’identifiant doit contenir au moins 4 caractères.';
    usernameInput.classList.add('invalid');
    return false;
  }
  usernameError.textContent = '';
  usernameInput.classList.remove('invalid');
  return true;
}

function validatePassword() {
  const p = passwordInput.value;
  if (!passwordRegex.test(p)) {
    passwordError.textContent = 'Mot de passe trop faible — min 8 caractères, 1 minuscule, 1 majuscule, 1 chiffre, 1 caractère spécial.';
    passwordInput.classList.add('invalid');
    return false;
  }
  passwordError.textContent = '';
  passwordInput.classList.remove('invalid');
  return true;
}

/* Validation en live pendant la saisie */
if (usernameInput) usernameInput.addEventListener('input', validateUsername);
if (passwordInput) passwordInput.addEventListener('input', validatePassword);

/* Validation au submit */
if (registerForm) {
  registerForm.addEventListener('submit', function (e) {
    const okUsername = validateUsername();
    const okPassword = validatePassword();

    if (!okUsername || !okPassword) {
      e.preventDefault(); // stop l'envoi si invalide
      if (!okUsername) usernameInput.focus();
      else passwordInput.focus();
    }
  });
}

function showTime() {
	document.getElementById('currentTime').innerHTML = new Date().toUTCString();
}
showTime();
setInterval(function () {
	showTime();
}, 1000);