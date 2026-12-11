// select the button and the menu
const btn_navbarToggle = document.querySelector('.btn-navbar-toggle');
const navbarMenu = document.querySelector('.nav-links');
// fonction permettant de connaitre la largeur de l'ecran et d'afficher ou non le menu de navigation
function verify_largeur() {
    const largeur = window.innerWidth;
    console.log(largeur);
    if (largeur > 800) {
        btn_navbarToggle.style.display = 'none';
        navbarMenu.style.display = 'flex';
        navbarMenu.classList.remove('is-open');
    } else {
        btn_navbarToggle.style.display = 'block';
        navbarMenu.style.display = 'flex';
        navbarMenu.classList.remove('is-open');
    }
}
// appel de la fonction verify_largeur() lorsque le document est chargé
document.addEventListener('DOMContentLoaded', () => {
    verify_largeur();
});
// appel de la fonction verify_largeur() lorsque la taille de l'ecran change
window.addEventListener('resize', verify_largeur);
// toggle the menu when the button is clicked
btn_navbarToggle.addEventListener('click', (e) => {
    e.stopPropagation();
    if (navbarMenu.classList.contains('is-open')) {
        navbarMenu.classList.remove('is-open');
    }
    else {
        navbarMenu.classList.add('is-open');
    }
})
// close the menu when clicking outside of it
window.addEventListener("click", (e) => {
    if (window.innerWidth <= 800) {
        if (navbarMenu.classList.contains('is-open')) {
            navbarMenu.classList.remove('is-open');
        }
    }
})

