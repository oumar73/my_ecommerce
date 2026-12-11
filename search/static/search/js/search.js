// Recupere les elements utilises pour la recherche AJAX.
const searchForm = document.querySelector('[data-search-form]');
const searchResults = document.querySelector('[data-search-results]');

function updateResultsContent(html, fallbackMessage) {
    if (searchResults.tagName === 'TBODY') {
        const row = document.createElement('tr');
        const cell = document.createElement('td');
        cell.colSpan = searchResults.closest('table')?.tHead?.rows[0]?.cells.length || 7;
        cell.textContent = fallbackMessage;
        row.appendChild(cell);
        searchResults.innerHTML = html || '';
        if (!html) {
            searchResults.appendChild(row);
        }
        return;
    }

    searchResults.innerHTML = html || `<p class="catalog-products-empty">${fallbackMessage}</p>`;
}

// Arrete le comportement HTML classique et remplace uniquement les resultats.
async function updateSearchResults() {
    const searchParameters = new URLSearchParams(new FormData(searchForm));
    const searchUrl = new URL(searchForm.action);
    searchUrl.search = searchParameters;

    try {
        const response = await fetch(searchUrl, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
        });

        if (!response.ok) {
            throw new Error('La recherche a echoue.');
        }

        const data = await response.json();
        updateResultsContent(data.html, 'Aucun produit disponible.');
    } catch (error) {
        updateResultsContent('', 'Impossible de charger les produits.');
    }
}

// Active la recherche par nom au clic sans recharger la page.
if (searchForm && searchResults) {
    searchForm.addEventListener('submit', (event) => {
        event.preventDefault();
        updateSearchResults();
    });

    // Actualise les resultats lors d'un changement de filtre ou de tri.
    searchForm.querySelectorAll('select, input[type="number"]').forEach((field) => {
        field.addEventListener('change', updateSearchResults);
    });

    // Charge automatiquement les produits de la categorie fournie par la page d'accueil.
    if (new URLSearchParams(window.location.search).has('category')) {
        updateSearchResults();
    }
}
