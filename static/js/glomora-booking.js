(() => {
    const app = document.querySelector('#bookingApp');
    const form = document.querySelector('#marketBookingForm');
    if (!app || !form) return;

    const dateInput = form.querySelector('#booking-date');
    const timeSelect = form.querySelector('#booking-time');
    const status = form.querySelector('#bookingStatus');
    const submitButton = form.querySelector('[type="submit"]');
    const confirmation = document.querySelector('#bookingConfirmation');
    let activeKey = null;

    function currentNairobiDate() {
        const parts = new Intl.DateTimeFormat('en-CA', {
            timeZone: 'Africa/Nairobi',
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
        }).formatToParts(new Date());
        const part = (type) => parts.find((value) => value.type === type).value;
        return `${part('year')}-${part('month')}-${part('day')}`;
    }

    dateInput.min = currentNairobiDate();

    async function refreshSlots() {
        timeSelect.disabled = true;
        timeSelect.replaceChildren(new Option('Checking available times…', ''));
        if (!dateInput.value) {
            timeSelect.replaceChildren(new Option('Choose a date first', ''));
            return;
        }
        try {
            const params = new URLSearchParams({
                service: app.dataset.serviceId,
                date: dateInput.value,
            });
            const response = await fetch(`/api/availability/?${params}`, {
                headers: { Accept: 'application/json' },
                credentials: 'same-origin',
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Could not load available times.');
            timeSelect.replaceChildren(new Option(
                result.slots.length ? 'Choose an available time' : 'No available times on this date',
                '',
            ));
            result.slots.forEach((slot) => timeSelect.add(new Option(slot, slot)));
            timeSelect.disabled = result.slots.length === 0;
        } catch (error) {
            timeSelect.replaceChildren(new Option(error.message, ''));
            status.textContent = error.message;
        }
    }

    dateInput.addEventListener('change', refreshSlots);
    form.addEventListener('input', () => { activeKey = null; });

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        status.textContent = '';
        if (!form.reportValidity()) return;
        if (!timeSelect.value) {
            status.textContent = 'Choose an available appointment time.';
            return;
        }
        submitButton.disabled = true;
        submitButton.textContent = 'Sending request…';
        const data = new FormData(form);
        activeKey = activeKey || (window.crypto?.randomUUID
            ? window.crypto.randomUUID()
            : `${Date.now()}-${Math.random().toString(36).slice(2)}`);
        const csrf = form.querySelector('[name="csrfmiddlewaretoken"]').value;
        try {
            const response = await fetch('/api/bookings/', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrf,
                    'X-Idempotency-Key': activeKey,
                },
                body: JSON.stringify({
                    name: data.get('name'),
                    phone: data.get('phone'),
                    email: data.get('email'),
                    service: app.dataset.serviceId,
                    date: data.get('date'),
                    time: data.get('time'),
                    notes: data.get('notes'),
                }),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Could not submit your booking. Please try again.');
            const booking = result.booking;
            confirmation.innerHTML = `
                <div class="confirmation-icon"><i class="bi bi-check2"></i></div>
                <h2>Request received</h2>
                <p>Your appointment request is pending confirmation by the professional.</p>
                <dl>
                    <div><dt>Reference</dt><dd>${escapeHtml(booking.reference)}</dd></div>
                    <div><dt>Service</dt><dd>${escapeHtml(booking.service)}</dd></div>
                    <div><dt>Professional</dt><dd>${escapeHtml(booking.provider)}</dd></div>
                    <div><dt>Date &amp; time</dt><dd>${escapeHtml(booking.date)} at ${escapeHtml(booking.time)} (Nairobi time)</dd></div>
                    <div><dt>Status</dt><dd>${escapeHtml(booking.status)}</dd></div>
                    <div><dt>Price</dt><dd>KSh ${Number(booking.price).toLocaleString('en-KE')}</dd></div>
                    <div><dt>Location</dt><dd>${escapeHtml(booking.location)}</dd></div>
                </dl>
                <a class="btn btn-outline-glomora rounded-pill" href="/manage-booking/">Manage with reference and phone</a>`;
            form.hidden = true;
            confirmation.hidden = false;
        } catch (error) {
            status.textContent = error.message;
            if (error.message.includes('just been booked')) refreshSlots();
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = 'Request appointment';
        }
    });

    function escapeHtml(value) {
        return String(value ?? '').replace(/[&<>"']/g, (character) => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;',
        })[character]);
    }
})();
