const deleteModal = document.querySelector('[data-category-delete-modal]');
const deleteForm = document.querySelector('[data-category-delete-form]');

if (deleteModal && deleteForm) {
    const categorySlugInput = deleteForm.elements.namedItem('slug');
    const confirmationMessage = deleteModal.querySelector('[data-category-delete-message]');
    const errorMessage = deleteModal.querySelector('[data-category-delete-error]');
    const cancelButton = deleteModal.querySelector('[data-category-delete-cancel]');
    const confirmButton = deleteForm.querySelector('.category-delete-confirm');
    let selectedCategoryRow = null;
    let previouslyFocusedElement = null;

    function closeDeleteModal() {
        deleteModal.hidden = true;
        errorMessage.hidden = true;
        selectedCategoryRow = null;
        previouslyFocusedElement?.focus();
    }

    document.querySelectorAll('.management_category_delete').forEach((button) => {
        button.addEventListener('click', () => {
            selectedCategoryRow = button.closest('.management_category_card');
            previouslyFocusedElement = button;
            categorySlugInput.value = button.dataset.categorySlug;
            confirmationMessage.textContent =
                `Voulez-vous vraiment supprimer « ${button.dataset.categoryName} » ?`;
            errorMessage.hidden = true;
            deleteModal.hidden = false;
            confirmButton.focus();
        });
    });

    cancelButton.addEventListener('click', closeDeleteModal);

    deleteModal.addEventListener('click', (event) => {
        if (event.target === deleteModal) {
            closeDeleteModal();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !deleteModal.hidden) {
            closeDeleteModal();
        }
    });

    deleteForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorMessage.hidden = true;
        confirmButton.disabled = true;

        try {
            const response = await fetch(deleteForm.action, {
                method: 'POST',
                body: new FormData(deleteForm),
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
            });
            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.notification || 'La suppression de la catégorie a échoué.');
            }

            selectedCategoryRow.remove();
            const categoryList = document.querySelector('.management_categories_list');
            const remainingRows = categoryList.querySelectorAll('.management_category_card');
            const categoryCount = document.querySelector('.management_categories_heading span');
            categoryCount.textContent =
                `${remainingRows.length} catégorie${remainingRows.length === 1 ? '' : 's'}`;

            if (remainingRows.length === 0) {
                const emptyMessage = document.createElement('li');
                emptyMessage.className = 'management_categories_empty';
                emptyMessage.textContent = 'Aucune catégorie n’est encore enregistrée.';
                categoryList.appendChild(emptyMessage);
            }

            closeDeleteModal();
        } catch (error) {
            errorMessage.textContent = error.message;
            errorMessage.hidden = false;
        } finally {
            confirmButton.disabled = false;
        }
    });
}
