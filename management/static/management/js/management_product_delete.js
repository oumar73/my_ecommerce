const productDeleteModal = document.querySelector('[data-product-delete-modal]');
const productDeleteForm = document.querySelector('[data-product-delete-form]');

if (productDeleteModal && productDeleteForm) {
    const slugInput = productDeleteForm.elements.namedItem('slug');
    const confirmationMessage = productDeleteModal.querySelector('[data-product-delete-message]');
    const confirmationTitle = productDeleteModal.querySelector('#product-delete-title');
    const errorMessage = productDeleteModal.querySelector('[data-product-delete-error]');
    const cancelButton = productDeleteModal.querySelector('[data-product-delete-cancel]');
    const confirmButton = productDeleteForm.querySelector('.product-delete-confirm');
    const notice = document.querySelector('[data-product-delete-notice]');
    let selectedProductRow = null;
    let previouslyFocusedElement = null;

    function closeProductDeleteModal() {
        productDeleteModal.hidden = true;
        errorMessage.hidden = true;
        selectedProductRow = null;

        if (previouslyFocusedElement?.isConnected) {
            previouslyFocusedElement.focus();
        } else {
            notice.focus();
        }
    }

    document.addEventListener('click', (event) => {
        const button = event.target.closest('.btns_delete_product');
        if (!button) {
            return;
        }

        selectedProductRow = button.closest('.product_from_manager');
        previouslyFocusedElement = button;
        slugInput.value = button.dataset.slug;
        const hasOrders = button.dataset.hasOrders === 'true';
        confirmationTitle.textContent = hasOrders
            ? 'Archiver ce produit ?'
            : 'Supprimer ce produit ?';
        confirmationMessage.textContent = hasOrders
            ? `« ${button.dataset.productName} » figure dans l’historique des commandes. Il sera archivé, retiré de la vente et conservé dans les commandes existantes.`
            : `Aucune commande ne référence « ${button.dataset.productName} ». Il sera supprimé définitivement.`;
        confirmButton.textContent = hasOrders ? 'Archiver' : 'Oui, supprimer';
        errorMessage.hidden = true;
        notice.hidden = true;
        productDeleteModal.hidden = false;
        confirmButton.focus();
    });

    cancelButton.addEventListener('click', closeProductDeleteModal);

    productDeleteModal.addEventListener('click', (event) => {
        if (event.target === productDeleteModal) {
            closeProductDeleteModal();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !productDeleteModal.hidden) {
            closeProductDeleteModal();
        }
    });

    productDeleteForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorMessage.hidden = true;
        confirmButton.disabled = true;

        try {
            const response = await fetch(productDeleteForm.action, {
                method: 'POST',
                body: new FormData(productDeleteForm),
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
            });
            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.notification || 'La suppression du produit a échoué.');
            }

            if (result.archived) {
                selectedProductRow.dataset.archived = 'true';
                selectedProductRow.classList.add('product_archived');
                selectedProductRow.querySelector('.product-status').textContent = 'Archivé';
                selectedProductRow.querySelector('a[href*="product-detail"]')?.remove();
                selectedProductRow.querySelector('.btns_delete_product')?.remove();
            } else {
                selectedProductRow?.remove();
                const productBody = document.querySelector('[data-search-results]');
                if (!productBody.querySelector('.product_from_manager')) {
                    const emptyRow = document.createElement('tr');
                    const emptyCell = document.createElement('td');
                    emptyCell.colSpan = 6;
                    emptyCell.textContent = 'Aucun produit dans la base de données.';
                    emptyRow.appendChild(emptyCell);
                    productBody.replaceChildren(emptyRow);
                }
            }

            notice.textContent = result.notification;
            notice.hidden = false;
            closeProductDeleteModal();
        } catch (error) {
            errorMessage.textContent = error.message;
            errorMessage.hidden = false;
        } finally {
            confirmButton.disabled = false;
        }
    });
}
