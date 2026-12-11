document.querySelectorAll('.order-status-filter').forEach((form) => {
    const statusSelect = form.elements.namedItem('status');
    const errorMessage = document.querySelector('.order-filter-error');
    let activeRequest;

    async function loadOrders(url, updateHistory = true) {
        activeRequest?.abort();
        const requestController = new AbortController();
        activeRequest = requestController;
        errorMessage.hidden = true;

        try {
            const response = await fetch(url, {
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    Accept: 'text/html',
                },
                signal: requestController.signal,
            });

            if (!response.ok) {
                throw new Error(`La requête a échoué avec le statut ${response.status}.`);
            }

            const responseDocument = new DOMParser().parseFromString(
                await response.text(),
                'text/html',
            );
            const updatedResults = responseDocument.querySelector('.order-filter-results');
            const currentResults = document.querySelector('.order-filter-results');

            if (!updatedResults || !currentResults) {
                throw new Error('Les résultats de commandes sont absents de la réponse.');
            }

            currentResults.replaceWith(updatedResults);
            statusSelect.value = url.searchParams.get('status') || '';

            if (updateHistory) {
                window.history.pushState({}, '', url);
            }
        } catch (error) {
            if (error.name === 'AbortError') {
                return;
            }

            console.error('Échec du chargement des commandes filtrées.', error);
            errorMessage.hidden = false;
            statusSelect.value = window.location.search
                ? new URLSearchParams(window.location.search).get('status') || ''
                : '';
        } finally {
            if (activeRequest === requestController) {
                activeRequest = null;
            }
        }
    }

    function urlForStatus(status) {
        const url = new URL(form.action || window.location.href);

        if (status) {
            url.searchParams.set('status', status);
        } else {
            url.searchParams.delete('status');
        }

        return url;
    }

    form.addEventListener('change', (event) => {
        if (event.target === statusSelect) {
            loadOrders(urlForStatus(statusSelect.value));
        }
    });

    form.querySelector('.order-filter-reset').addEventListener('click', (event) => {
        event.preventDefault();
        loadOrders(new URL(event.currentTarget.href));
    });

    window.addEventListener('popstate', () => {
        loadOrders(new URL(window.location.href), false);
    });
});
