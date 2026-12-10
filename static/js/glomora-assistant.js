(() => {
    const panel = document.querySelector('#assistantPanel');
    const toggle = document.querySelector('#assistantToggle');
    const close = document.querySelector('#assistantClose');
    const form = document.querySelector('#assistantForm');
    const input = document.querySelector('#assistantInput');
    const messages = document.querySelector('#assistantMessages');
    if (!panel || !toggle || !form || !input || !messages) return;

    function setOpen(open) {
        panel.hidden = !open;
        toggle.setAttribute('aria-expanded', String(open));
        if (open) input.focus();
    }

    function addMessage(text, sender) {
        const message = document.createElement('p');
        message.className = sender === 'customer' ? 'assistant-question' : 'assistant-reply';
        message.textContent = text;
        messages.append(message);
        messages.scrollTop = messages.scrollHeight;
    }

    async function ask(question) {
        addMessage(question, 'customer');
        const data = new URLSearchParams({ question });
        const csrf = form.querySelector('[name="csrfmiddlewaretoken"]').value;
        try {
            const response = await fetch('/api/assistant/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'X-CSRFToken': csrf, Accept: 'application/json' },
                body: data,
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Please try asking again.');
            addMessage(result.answer, 'assistant');
        } catch (error) {
            addMessage(error.message, 'assistant');
        }
    }

    toggle.addEventListener('click', () => setOpen(panel.hidden));
    if (close) close.addEventListener('click', () => setOpen(false));
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        const question = input.value.trim();
        if (!question) return;
        input.value = '';
        ask(question);
    });
    document.querySelectorAll('[data-assistant-question]').forEach((button) => {
        button.addEventListener('click', () => ask(button.dataset.assistantQuestion));
    });
})();
