{
    const updates = document.querySelector('#answer-updates');
    const alert = updates.querySelector('[data-answer-alert]');
    const firstPage = updates.dataset.page === '1';
    const client = new Centrifuge(updates.dataset.socketUrl, {
        async getToken() {
            const response = await fetch(updates.dataset.tokenUrl);
            if (!response.ok) throw new Error('Не удалось получить токен WebSocket');
            return (await response.json()).token;
        },
    });

    let refreshing = false;
    let refreshRequested = false;

    async function refreshAnswers() {
        refreshRequested = true;
        if (refreshing) return;
        refreshing = true;
        try {
            while (refreshRequested) {
                refreshRequested = false;
                const response = await fetch(updates.dataset.fragmentUrl);
                if (!response.ok) throw new Error('Не удалось обновить ответы');
                const fragment = new DOMParser().parseFromString(await response.text(), 'text/html');
                for (const id of ['answer-list', 'answer-pagination']) {
                    document.getElementById(id).replaceWith(fragment.getElementById(id));
                }
                alert.hidden = true;
            }
        } catch (error) {
            alert.hidden = false;
        } finally {
            refreshing = false;
        }
    }

    const subscription = client.newSubscription(updates.dataset.channel);
    subscription.on('publication', () => {
        if (firstPage) refreshAnswers();
        else alert.hidden = false;
    });
    subscription.on('subscribed', () => {
        if (firstPage) refreshAnswers();
    });
    subscription.subscribe();
    client.connect();
}
