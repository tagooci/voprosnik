{
    const form = document.querySelector('[data-question-search]');
    const input = form.elements.q;
    const results = document.querySelector('#search-results');
    let timer;
    let pending;

    function hideResults() {
        clearTimeout(timer);
        pending?.abort();
        results.hidden = true;
        results.classList.remove('show');
    }

    function showResults(matches, message) {
        results.replaceChildren();
        if (matches.length === 0) {
            const status = document.createElement('span');
            status.className = 'dropdown-item-text';
            status.textContent = message;
            results.append(status);
        }
        for (const match of matches) {
            const link = document.createElement('a');
            link.className = 'dropdown-item text-wrap';
            link.href = match.url;
            link.textContent = match.title;
            results.append(link);
        }
        results.hidden = false;
        results.classList.add('show');
    }

    async function search() {
        const query = input.value.trim();
        if (query.length < 2) return;
        const request = new AbortController();
        pending = request;
        const url = new URL(form.action);
        url.searchParams.set('q', query);
        try {
            const response = await fetch(url, {signal: request.signal});
            if (!response.ok) throw new Error('Search failed');
            const data = await response.json();
            if (!request.signal.aborted) showResults(data.results, 'Ничего не найдено.');
        } catch (error) {
            if (!request.signal.aborted) showResults([], 'Не удалось загрузить результаты.');
        }
    }

    input.addEventListener('input', () => {
        hideResults();
        if (input.value.trim().length >= 2) timer = setTimeout(search, 300);
    });
    form.addEventListener('submit', event => {
        event.preventDefault();
        hideResults();
        search();
    });
    form.addEventListener('keydown', event => {
        if (event.key === 'Escape') hideResults();
    });
    document.addEventListener('click', event => {
        if (!form.contains(event.target)) hideResults();
    });
}
