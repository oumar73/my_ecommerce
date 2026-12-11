document.addEventListener("DOMContentLoaded", () => {
    const img_principale = document.querySelector(".img_principale");
    const img_secondaires = document.querySelectorAll(".img_secondaires");

    // Marque la première vignette comme active car elle correspond à l'image principale initiale.
    const premiere_vignette = img_secondaires[0];
    if (premiere_vignette) {
        const premiere_vignette_conteneur = premiere_vignette.closest(".product-thumbnail");

        if (premiere_vignette_conteneur) {
            premiere_vignette_conteneur.classList.add("active");
        }
    }

    // Change l'image principale et déplace la bordure active vers la vignette sélectionnée.
    img_secondaires.forEach(img => {
        img.addEventListener("click", () => {
            const url_img_secondaire = img.src;

            const vignette_active = img.closest(".product-thumbnail");

            img_principale.src = url_img_secondaire;

            const ancienne_vignette_active = document.querySelector(".product-thumbnail.active");

            if (ancienne_vignette_active) {
                ancienne_vignette_active.classList.remove("active");
            }

            if (vignette_active) {
                vignette_active.classList.add("active");
            }
        });
    });
});