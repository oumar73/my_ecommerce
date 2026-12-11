// Additionne les sous-totaux visibles et actualise la valeur totale du panier.
function updateCartTotal() {
    const subtotalElements = document.querySelectorAll('.cart-item-subtotal-value');
    const cartTotalElement = document.querySelector('[data-cart-total]');
    let cartTotal = 0;

    subtotalElements.forEach((subtotalElement) => {
        const subtotal = Number(subtotalElement.textContent.trim().replace(',', '.'));
        if (Number.isFinite(subtotal)) {
            cartTotal += subtotal;
        }
    });

    if (cartTotalElement) {
        cartTotalElement.textContent = cartTotal.toFixed(2);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Calcule le total initial à partir des lignes affichées par Django.
    updateCartTotal();

    document.addEventListener('submit', async (event) => {
        const form = event.target.closest('.cart-increase-form, .cart-decrease-form, .cart-remove-form');

        // Laisse les autres formulaires fonctionner normalement.
        if (!form) {
            return;
        }

        event.preventDefault();
        const submitButton = form.querySelector('button[type="submit"]');
        const cartItem = form.closest('.cart-item');
        submitButton.disabled = true;

        try {
            // Envoie le formulaire en POST avec le jeton CSRF.
            const response = await fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
            });

            // Récupère la réponse JSON de la vue du panier.
            const data = await response.json();

            if (data.success) {
                if (form.classList.contains('cart-remove-form')) {
                    // Retire la carte supprimée sans recharger la page.
                    cartItem.remove();

                    // Recalcule le nombre de produits différents encore affichés.
                    const cartItemsContainer = document.querySelector('.cart-items');
                    const remainingItems = cartItemsContainer.querySelectorAll('.cart-item').length;
                    const cartItemCount = document.querySelector('[data-cart-item-count]');

                    // Adapte le libellé selon le nombre de produits restants.
                    if (remainingItems > 1) {
                        cartItemCount.textContent = `${remainingItems} produits`;
                    } else {
                        cartItemCount.textContent = `${remainingItems} produit`;
                    }

                    // Remplace la liste par l'état vide lorsque le dernier article est supprimé.
                    if (remainingItems === 0) {
                        // Conserve le conteneur et remplace uniquement son contenu.
                        cartItemsContainer.innerHTML = '<p class="cart-empty">Votre panier est vide.</p>';
                        // Cache le lien de commande lorsque le panier ne contient plus d'article.
                        const checkoutButton = document.querySelector('.cart-checkout-button');
                        if (checkoutButton) {
                            checkoutButton.remove();
                        }
                    }
                } else {
                    // Met à jour la quantité et le sous-total sans recharger la page.
                    cartItem.querySelector('.cart-item-quantity').textContent = data.quantity;
                    cartItem.querySelector('.cart-item-subtotal-value').textContent = data.subtotal;
                }

                // Recalcule la valeur du panier après toute modification réussie.
                updateCartTotal();
            } else {
                // Informe l'utilisateur lorsque la quantité ne peut pas changer.
                showNotification(
                    data.notification || 'La quantité ne peut pas être mise à jour.',
                    'error',
                );
            }
        } catch (error) {
            // Informe l'utilisateur lorsqu'une erreur réseau empêche la mise à jour.
            console.error('Erreur lors de la mise à jour du panier :', error);
            showNotification('Erreur lors de la mise à jour du panier.', 'error');
        } finally {
            // Réactive le bouton après la fin de la requête.
            submitButton.disabled = false;
        }
    });
});
