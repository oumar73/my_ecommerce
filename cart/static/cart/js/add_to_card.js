document.addEventListener('DOMContentLoaded', () => {
    document.addEventListener('submit', async (event) => {
        const form = event.target.closest('.catalog-cart-form, .product-cart-form');

        // Laisse les autres formulaires du site fonctionner normalement.
        if (!form) {
            return;
        }

        event.preventDefault();
        const submitButton = form.querySelector('button[type="submit"]');
        submitButton.disabled = true;

        try {
            // Envoie les champs du formulaire, notamment le jeton CSRF, en POST.
            const response = await fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
            });

            // Transforme la réponse JSON de la vue add_to_cart en notification.
            const data = await response.json();
            showNotification(
                data.notification || 'Réponse reçue du panier.',
                data.success ? 'success' : 'error',
            );
        } catch (error) {
            // Informe l'utilisateur lorsqu'une erreur réseau empêche l'ajout.
            console.error("Erreur lors de l'ajout au panier :", error);
            showNotification("Erreur lors de l'ajout au panier.", 'error');
        } finally {
            // Réactive le bouton après la fin de la requête.
            submitButton.disabled = false;
        }
    });
});