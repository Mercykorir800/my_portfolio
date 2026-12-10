(() => {
    function nairobiDate() {
        const parts = new Intl.DateTimeFormat('en-CA', {
            timeZone: 'Africa/Nairobi',
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
        }).formatToParts(new Date());
        const part = (type) => parts.find((value) => value.type === type).value;
        return `${part('year')}-${part('month')}-${part('day')}`;
    }

    document.querySelectorAll('.customer-reschedule-form').forEach((form) => {
        const date = form.querySelector('input[name="date"]');
        const time = form.querySelector('select[name="time"]');
        const status = form.querySelector('.reschedule-status');
        date.min = nairobiDate();

        date.addEventListener('change', async () => {
            time.disabled = true;
            status.textContent = '';
            time.replaceChildren(new Option('Checking available times…', ''));
            if (!date.value) {
                time.replaceChildren(new Option('Select a new date', ''));
                return;
            }
            try {
                const params = new URLSearchParams({
                    service: form.dataset.serviceId,
                    date: date.value,
                });
                const response = await fetch(`/api/availability/?${params}`, {
                    headers: { Accept: 'application/json' },
                    credentials: 'same-origin',
                });
                const result = await response.json();
                if (!response.ok) throw new Error(result.error || 'Could not load available times.');
                time.replaceChildren(new Option(
                    result.slots.length ? 'Choose a new time' : 'No available times on this date',
                    '',
                ));
                result.slots.forEach((slot) => time.add(new Option(slot, slot)));
                time.disabled = result.slots.length === 0;
            } catch (error) {
                time.replaceChildren(new Option(error.message, ''));
                status.textContent = error.message;
            }
        });

        form.addEventListener('submit', (event) => {
            if (!time.value) {
                event.preventDefault();
                status.textContent = 'Select an available time before continuing.';
            }
        });
    });
})();
