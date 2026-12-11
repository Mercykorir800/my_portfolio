const API = '/api';
const serviceCache = [];
let businessConfig = {};

const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[character]));

function csrfToken() {
    const cookie = document.cookie.split('; ').find((part) => part.startsWith('csrftoken='));
    return cookie ? decodeURIComponent(cookie.slice('csrftoken='.length)) : '';
}

function safeExternalUrl(value) {
    try {
        const url = new URL(value);
        return url.protocol === 'https:' ? url.href : '';
    } catch {
        return '';
    }
}

function isGoogleMapsUrl(value) {
    try {
        const url = new URL(value);
        return url.protocol === 'https:'
            && ['google.com', 'www.google.com', 'maps.google.com', 'google.co.ke', 'www.google.co.ke', 'maps.google.co.ke'].includes(url.hostname)
            && url.pathname.startsWith('/maps');
    } catch {
        return false;
    }
}

async function apiRequest(path, options = {}) {
    const headers = { Accept: 'application/json', ...(options.headers || {}) };
    if (options.body) {
        headers['Content-Type'] = 'application/json';
        headers['X-CSRFToken'] = csrfToken();
    }
    const response = await fetch(`${API}${path}`, { ...options, headers, credentials: 'same-origin' });
    let result;
    try {
        result = await response.json();
    } catch {
        throw new Error('The booking service could not respond. Please try again shortly.');
    }
    if (!response.ok) {
        throw new Error(result.error || 'Something went wrong. Please try again.');
    }
    return result;
}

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

function safeImageUrl(value) {
    if (value.startsWith('/media/')) return value;
    try {
        const url = new URL(value, window.location.origin);
        return ['https:', 'http:'].includes(url.protocol) ? url.href : '';
    } catch {
        return '';
    }
}

function priceText(service) {
    if (!service.price_configured) return 'Price to be configured';
    if (service.display_price) return service.display_price;
    return `KSh ${Number(service.price || 0).toLocaleString('en-KE')}`;
}

function durationText(service) {
    if (!service.duration_configured || !service.duration_minutes) return 'Duration to be configured';
    const hours = Math.floor(service.duration_minutes / 60);
    const minutes = service.duration_minutes % 60;
    return [hours ? `${hours} hr${hours === 1 ? '' : 's'}` : '', minutes ? `${minutes} min` : '']
        .filter(Boolean).join(' ');
}

async function loadBusinessData() {
    try {
        const [config, catalogue] = await Promise.all([
            apiRequest('/config/'),
            apiRequest('/services/'),
        ]);
        businessConfig = config;
        serviceCache.splice(0, serviceCache.length, ...catalogue.services);
        renderBusinessDetails();
        renderServiceCatalogue();
        populateServiceSelect();
        renderAssistant();
        loadManagedGallery().catch((error) => {
            const note = document.querySelector('#managedGalleryStatus');
            if (note) note.textContent = error.message;
        });
    } catch {
        const summary = document.querySelector('#serviceSummary');
        if (summary) summary.textContent = 'We could not load booking details. Please refresh or contact Mercy.';
        const select = document.querySelector('#hairstyle');
        if (select) select.innerHTML = '<option value="">Services are temporarily unavailable</option>';
    }
}

function renderServiceCatalogue() {
    const catalogue = document.querySelector('#serviceCatalogue');
    if (!catalogue || !serviceCache.length) return;
    catalogue.replaceChildren();
    serviceCache.forEach((service, index) => {
        const image = service.images.find((item) => safeImageUrl(item.url));
        const video = service.images.find((item) => safeImageUrl(item.video));
        const imageUrl = image ? safeImageUrl(image.url) : '';
        const videoUrl = video ? safeImageUrl(video.video) : '';
        const column = document.createElement('div');
        column.className = 'col-md-6 col-lg-4';
        column.innerHTML = `
            <article class="service-card">
                <div class="service-image">
                    ${videoUrl ? `<video src="${escapeHtml(videoUrl)}" muted autoplay loop playsinline preload="metadata" aria-label="${escapeHtml(video.alt)}"></video>` : imageUrl ? `<img src="${escapeHtml(imageUrl)}" alt="${escapeHtml(image.alt)}${image.is_inspiration ? ' — inspiration' : ''}" loading="lazy">` : '<div class="service-image-placeholder"><i class="bi bi-stars"></i></div>'}
                    <span class="service-number">${String(index + 1).padStart(2, '0')}</span>
                </div>
                <div class="service-info">
                    <h3>${escapeHtml(service.name)}</h3>
                    <p>${escapeHtml(service.description || 'A thoughtful style, finished with care.')}</p>
                    <div class="service-meta"><span>${escapeHtml(priceText(service))}</span><span>${escapeHtml(durationText(service))}</span></div>
                    <a href="/book/?service=${encodeURIComponent(service.id)}">${service.bookable ? 'Book this style' : 'View booking details'} <i class="bi bi-arrow-up-right"></i></a>
                </div>
            </article>`;
        catalogue.append(column);
    });
    const note = document.querySelector('#catalogueNote');
    if (note) note.textContent = 'Inspiration images are marked. Service prices and durations are set by Mercy in the booking dashboard.';
}

function populateServiceSelect() {
    const select = document.querySelector('#hairstyle');
    if (!select) return;
    const requestedService = new URLSearchParams(window.location.search).get('service');
    select.replaceChildren(new Option('Choose a style', ''));
    serviceCache.forEach((service) => {
        const suffix = service.bookable ? ` — ${priceText(service)} · ${durationText(service)}` : ' — booking setup in progress';
        const option = new Option(`${service.name}${suffix}`, String(service.id));
        option.disabled = !service.bookable;
        select.add(option);
    });
    if (requestedService && serviceCache.some((item) => String(item.id) === requestedService)) {
        select.value = requestedService;
        select.dispatchEvent(new Event('change'));
    }
}

function renderBusinessDetails() {
    const address = businessConfig.address || 'Location to be confirmed';
    const phone = businessConfig.phone || '';
    ['#salonAddress', '#contactAddress'].forEach((selector) => {
        const element = document.querySelector(selector);
        if (element) element.textContent = address;
    });
    const phoneElement = document.querySelector('#contactPhone');
    if (phoneElement) phoneElement.textContent = phone || 'Contact details to be confirmed';

    const hoursText = (businessConfig.working_hours || [])
        .filter((entry) => entry.is_open)
        .map((entry) => `${entry.name}: ${entry.opens_at}–${entry.closes_at}`)
        .join(' · ');
    const hoursElement = document.querySelector('#salonHours');
    if (hoursElement) hoursElement.textContent = hoursText || 'Opening hours not set yet.';

    const instagram = document.querySelector('#instagramLink');
    const instagramContact = document.querySelector('#instagramContact');
    const instagramPlaceholder = document.querySelector('#instagramPlaceholder');
    if (instagram && businessConfig.instagram_url) {
        const profile = safeExternalUrl(businessConfig.instagram_url);
        if (profile) {
            instagram.href = profile;
            instagram.hidden = false;
            if (instagramContact) {
                instagramContact.href = profile;
                instagramContact.textContent = new URL(profile).hostname.replace(/^www\./, '');
                instagramContact.hidden = false;
            }
            if (instagramPlaceholder) instagramPlaceholder.hidden = true;
        } else {
            instagram.hidden = true;
        }
    } else if (instagram) {
        instagram.hidden = true;
        if (instagramContact) instagramContact.hidden = true;
    }

    const whatsappNumber = String(businessConfig.whatsapp_number || '').replace(/\D/g, '');
    document.querySelectorAll('.business-whatsapp').forEach((link) => {
        if (!whatsappNumber) {
            link.hidden = true;
            link.removeAttribute('href');
            return;
        }
        link.href = `https://wa.me/${whatsappNumber}?text=${encodeURIComponent('Hi Mercy, I have a question about a hair appointment.')}`;
        link.hidden = false;
    });

    const actions = document.querySelector('#visitActions');
    if (actions) {
        actions.replaceChildren();
        const mapUrl = businessConfig.maps_url || (businessConfig.address
            ? `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(businessConfig.address)}`
            : '');
        if (isGoogleMapsUrl(mapUrl)) {
            const directions = document.createElement('a');
            directions.className = 'btn btn-dark rounded-pill';
            directions.href = mapUrl;
            directions.target = '_blank';
            directions.rel = 'noopener noreferrer';
            directions.textContent = 'Get directions';
            actions.append(directions);
        }
        if (phone) {
            const call = document.createElement('a');
            call.className = 'btn btn-outline-dark rounded-pill';
            call.href = `tel:${phone.replace(/[^\d+]/g, '')}`;
            call.textContent = 'Call Mercy';
            actions.append(call);
        }
        if (whatsappNumber) {
            const whatsapp = document.createElement('a');
            whatsapp.className = 'btn btn-outline-dark rounded-pill';
            whatsapp.href = `https://wa.me/${whatsappNumber}?text=${encodeURIComponent('Hi Mercy, I have a question.')}`;
            whatsapp.target = '_blank';
            whatsapp.rel = 'noopener noreferrer';
            whatsapp.textContent = 'WhatsApp';
            actions.append(whatsapp);
        }
    }

    const assistantContact = document.querySelector('#assistantContact');
    if (assistantContact) {
        assistantContact.replaceChildren();
        if (whatsappNumber) {
            const link = document.createElement('a');
            link.href = `https://wa.me/${whatsappNumber}?text=${encodeURIComponent('Hi Mercy, I have a question.')}`;
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            link.textContent = 'Message Mercy on WhatsApp';
            assistantContact.append(link);
        } else if (phone) {
            const link = document.createElement('a');
            link.href = `tel:${phone.replace(/[^\d+]/g, '')}`;
            link.textContent = 'Call Mercy';
            assistantContact.append(link);
        }
        assistantContact.hidden = assistantContact.childElementCount === 0;
    }

    const map = document.querySelector('#salonMap');
    if (map && businessConfig.address) {
        const iframe = document.createElement('iframe');
        iframe.src = `https://www.google.com/maps?q=${encodeURIComponent(businessConfig.address)}&output=embed`;
        iframe.title = `Map for ${businessConfig.address}`;
        iframe.loading = 'lazy';
        iframe.referrerPolicy = 'no-referrer-when-downgrade';
        map.replaceChildren(iframe);
    }
}

async function loadAvailability(serviceId, date, select) {
    select.disabled = true;
    select.replaceChildren(new Option('Checking available times…', ''));
    try {
        const response = await apiRequest(`/availability/?service=${encodeURIComponent(serviceId)}&date=${encodeURIComponent(date)}`);
        select.replaceChildren(new Option(response.slots.length ? 'Choose an available time' : 'No available times for this date', ''));
        response.slots.forEach((slot) => select.add(new Option(slot, slot)));
        select.disabled = response.slots.length === 0;
    } catch (error) {
        select.replaceChildren(new Option(error.message, ''));
        select.disabled = true;
    }
}

const appointmentDate = document.querySelector('#appointmentDate');
if (appointmentDate) appointmentDate.min = nairobiDate();

document.querySelectorAll('[data-current-year]').forEach((element) => {
    element.textContent = new Date().getFullYear();
});

const appointmentForm = document.querySelector('#appointmentForm');
if (appointmentForm) {
    const serviceSelect = appointmentForm.querySelector('#hairstyle');
    const dateInput = appointmentForm.querySelector('#appointmentDate');
    const timeSelect = appointmentForm.querySelector('#appointmentTime');
    const status = appointmentForm.querySelector('#formStatus');
    const submitButton = appointmentForm.querySelector('[type="submit"]');
    const summary = appointmentForm.querySelector('#serviceSummary');
    const confirmation = document.querySelector('#bookingConfirmation');
    let activeIdempotencyKey = null;
    appointmentForm.addEventListener('input', () => {
        if (!submitButton.disabled) activeIdempotencyKey = null;
    });
    appointmentForm.addEventListener('change', () => {
        if (!submitButton.disabled) activeIdempotencyKey = null;
    });

    function refreshSlots() {
        if (!serviceSelect.value || !dateInput.value) {
            timeSelect.disabled = true;
            timeSelect.replaceChildren(new Option('Select a style and date first', ''));
            return;
        }
        loadAvailability(serviceSelect.value, dateInput.value, timeSelect);
    }

    serviceSelect.addEventListener('change', () => {
        const service = serviceCache.find((item) => String(item.id) === serviceSelect.value);
        if (service) {
            const samples = service.images.map((item) => {
                const url = safeImageUrl(item.url);
                return url
                    ? `<img src="${escapeHtml(url)}" alt="${escapeHtml(item.alt)}${item.is_inspiration ? ' — inspiration' : ''}" loading="lazy">`
                    : '';
            }).join('');
            summary.innerHTML = `
                <strong>${escapeHtml(service.name)}</strong>
                <span>${escapeHtml(priceText(service))}</span>
                <span>${escapeHtml(durationText(service))}</span>
                <p>${escapeHtml(service.description || 'A thoughtful style, finished with care.')}</p>
                ${samples ? `<div class="service-summary-images">${samples}</div>` : ''}
                ${service.bookable ? '' : '<small>Mercy is still setting up this service for online booking. Please contact her for help.</small>'}`;
        }
        refreshSlots();
    });
    dateInput.addEventListener('change', refreshSlots);

    appointmentForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        status.textContent = '';
        if (!appointmentForm.reportValidity()) return;
        const service = serviceCache.find((item) => String(item.id) === serviceSelect.value);
        if (!service || !service.bookable || !timeSelect.value) {
            status.textContent = 'Choose a service and an available time before continuing.';
            return;
        }
        submitButton.disabled = true;
        submitButton.textContent = 'Sending your request…';
        const formData = new FormData(appointmentForm);
        const idempotencyKey = activeIdempotencyKey || (window.crypto?.randomUUID
                ? window.crypto.randomUUID()
                : `${Date.now()}-${Math.random().toString(36).slice(2)}`);
        activeIdempotencyKey = idempotencyKey;
        try {
            const result = await apiRequest('/bookings/', {
                method: 'POST',
                headers: { 'X-Idempotency-Key': idempotencyKey },
                body: JSON.stringify({
                    name: formData.get('fullName'),
                    phone: formData.get('phoneNumber'),
                    email: formData.get('email'),
                    service: formData.get('service'),
                    date: formData.get('date'),
                    time: formData.get('time'),
                    notes: formData.get('notes'),
                    website: formData.get('website'),
                }),
            });
            const booking = result.booking;
            confirmation.hidden = false;
            const whatsappNumber = String(businessConfig.whatsapp_number || '').replace(/\D/g, '');
            const whatsappMessage = `Hi Mercy, I have a question about ${booking.service} on ${booking.date} at ${booking.time}.`;
            const whatsappLink = whatsappNumber
                ? `<a class="btn btn-outline-dark rounded-pill ms-2" href="https://wa.me/${whatsappNumber}?text=${encodeURIComponent(whatsappMessage)}" target="_blank" rel="noopener noreferrer">Ask about this time on WhatsApp</a>`
                : '';
            confirmation.innerHTML = `
                <p class="eyebrow eyebrow-dark"><span></span> REQUEST RECEIVED</p>
                <h3>Your hair day is on the calendar.</h3>
                <p>Mercy will confirm your appointment. Save your booking reference to manage it later.</p>
                <dl>
                    <div><dt>Reference</dt><dd>${escapeHtml(booking.reference)}</dd></div>
                    <div><dt>Style</dt><dd>${escapeHtml(booking.service)}</dd></div>
                    <div><dt>Date &amp; time</dt><dd>${escapeHtml(booking.date)} at ${escapeHtml(booking.time)} (Nairobi time)</dd></div>
                    <div><dt>Price</dt><dd>KSh ${Number(booking.price).toLocaleString('en-KE')}</dd></div>
                    <div><dt>Location</dt><dd>${escapeHtml(booking.location)}</dd></div>
                    <div><dt>Status</dt><dd>${escapeHtml(booking.status)}</dd></div>
                </dl>
                <a class="btn btn-dark rounded-pill" href="/manage-booking/">Manage this appointment</a>
                ${whatsappLink}`;
            activeIdempotencyKey = null;
            appointmentForm.reset();
            timeSelect.replaceChildren(new Option('Select a style and date first', ''));
            timeSelect.disabled = true;
        } catch (error) {
            status.textContent = error.message;
            if (error.message.includes('just been booked')) refreshSlots();
        } finally {
            submitButton.disabled = false;
            submitButton.innerHTML = 'Request appointment <i class="bi bi-arrow-right ms-2"></i>';
        }
    });
}

async function renderManagedBooking(booking, identity) {
    const panel = document.querySelector('#managedBooking');
    panel.hidden = false;
    const cancelable = ['Pending', 'Confirmed'].includes(booking.status);
    panel.innerHTML = `
        <p class="eyebrow eyebrow-dark"><span></span> BOOKING FOUND</p>
        <h3>${escapeHtml(booking.service)}</h3>
        <dl>
            <div><dt>Reference</dt><dd>${escapeHtml(booking.reference)}</dd></div>
            <div><dt>Date &amp; time</dt><dd>${escapeHtml(booking.date)} at ${escapeHtml(booking.time)} (Nairobi time)</dd></div>
            <div><dt>Status</dt><dd>${escapeHtml(booking.status)}</dd></div>
            <div><dt>Price</dt><dd>KES ${Number(booking.price).toLocaleString('en-KE')}</dd></div>
            <div><dt>Location</dt><dd>${escapeHtml(booking.location)}</dd></div>
        </dl>
        ${cancelable ? `
            <div class="manage-actions">
                <button class="btn btn-outline-dark rounded-pill" id="showReschedule" type="button">Reschedule</button>
                <button class="btn btn-outline-danger rounded-pill" id="cancelBooking" type="button">Cancel appointment</button>
            </div>
            <div id="rescheduleFields" hidden>
                <label class="form-label mt-3" for="rescheduleDate">Choose a new date</label>
                <input class="form-control" id="rescheduleDate" type="date" min="${nairobiDate()}">
                <label class="form-label mt-3" for="rescheduleTime">Available time</label>
                <select class="form-select" id="rescheduleTime" disabled><option>Select a new date</option></select>
                <button class="btn btn-dark rounded-pill w-100 mt-3" id="saveReschedule" type="button">Request new time</button>
            </div>` : ''}`;

    const sendUpdate = async (action, date = '', time = '') => apiRequest('/customer-bookings/update/', {
        method: 'POST',
        body: JSON.stringify({ ...identity, action, date, time }),
    });
    const cancel = panel.querySelector('#cancelBooking');
    if (cancel) cancel.addEventListener('click', async () => {
        cancel.disabled = true;
        try {
            const result = await sendUpdate('cancel');
            await renderManagedBooking(result.booking, identity);
        } catch (error) {
            document.querySelector('#manageStatus').textContent = error.message;
            cancel.disabled = false;
        }
    });
    const showReschedule = panel.querySelector('#showReschedule');
    if (showReschedule) showReschedule.addEventListener('click', () => {
        panel.querySelector('#rescheduleFields').hidden = false;
    });
    const newDate = panel.querySelector('#rescheduleDate');
    const newTime = panel.querySelector('#rescheduleTime');
    if (newDate) newDate.addEventListener('change', () => {
        loadAvailability(booking.service_id, newDate.value, newTime);
    });
    const saveReschedule = panel.querySelector('#saveReschedule');
    if (saveReschedule) saveReschedule.addEventListener('click', async () => {
        saveReschedule.disabled = true;
        try {
            const result = await sendUpdate('reschedule', newDate.value, newTime.value);
            await renderManagedBooking(result.booking, identity);
        } catch (error) {
            document.querySelector('#manageStatus').textContent = error.message;
            saveReschedule.disabled = false;
        }
    });
}

const lookupForm = document.querySelector('#lookupForm');
if (lookupForm) {
    lookupForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const status = document.querySelector('#manageStatus');
        status.textContent = '';
        if (!lookupForm.reportValidity()) return;
        const formData = new FormData(lookupForm);
        const identity = { reference: formData.get('reference'), phone: formData.get('phone') };
        try {
            const result = await apiRequest('/customer-bookings/lookup/', {
                method: 'POST',
                body: JSON.stringify(identity),
            });
            await renderManagedBooking(result.booking, identity);
        } catch (error) {
            status.textContent = error.message;
            document.querySelector('#managedBooking').hidden = true;
        }
    });
}

function setupGallery() {
    const dialog = document.querySelector('#galleryDialog');
    if (!dialog) return;
    const image = dialog.querySelector('img');
    document.querySelectorAll('.gallery-section .gallery-item').forEach((item) => {
        item.addEventListener('click', (event) => {
            event.preventDefault();
            const thumbnail = item.querySelector('img');
            image.src = item.href;
            image.alt = thumbnail.alt;
            dialog.querySelector('.gallery-dialog-caption').textContent = thumbnail.alt;
            dialog.showModal();
        });
    });
    dialog.querySelector('.gallery-dialog-close').addEventListener('click', () => dialog.close());
}

async function loadManagedGallery() {
    const grid = document.querySelector('#managedGallery');
    const filters = document.querySelector('#galleryFilters');
    if (!grid || !filters) return;
    const result = await apiRequest('/gallery/');
    const images = result.images;
    if (!images.length) return;
    const categories = ['all', ...new Set(images.map((image) => image.category))];
    filters.replaceChildren();
    const renderImages = (category) => {
        grid.replaceChildren();
        images.filter((item) => category === 'all' || item.category === category).forEach((item) => {
            const url = safeImageUrl(item.url);
            if (!url) return;
            const link = document.createElement('a');
            link.className = 'gallery-item';
            link.href = url;
            link.dataset.service = item.service;
            link.innerHTML = `<img src="${escapeHtml(url)}" alt="${escapeHtml(item.title)}${item.is_inspiration ? ' — inspiration' : ''}" loading="lazy"><span class="gallery-zoom"><i class="bi bi-arrows-angle-expand"></i></span><span class="gallery-category">${escapeHtml(item.category)}</span>`;
            link.addEventListener('click', (event) => {
                event.preventDefault();
                const dialog = document.querySelector('#galleryDialog');
                const dialogImage = dialog.querySelector('img');
                dialogImage.src = url;
                dialogImage.alt = item.title;
                dialog.querySelector('.gallery-dialog-caption').textContent = `${item.title}${item.is_inspiration ? ' · inspiration' : ''}`;
                const bookingLink = dialog.querySelector('a');
                const service = serviceCache.find((entry) => entry.name === item.service);
                bookingLink.href = service ? `/book/?service=${service.id}` : '/book/';
                dialog.showModal();
            });
            grid.append(link);
        });
    };
    categories.forEach((category) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'gallery-filter';
        button.textContent = category === 'all' ? 'All styles' : category;
        button.addEventListener('click', () => {
            filters.querySelectorAll('button').forEach((item) => item.classList.remove('active'));
            button.classList.add('active');
            renderImages(category);
        });
        filters.append(button);
    });
    filters.querySelector('button')?.click();
}

async function loadReviews() {
    const catalogue = document.querySelector('#reviewCatalogue');
    if (!catalogue) return;
    const result = await apiRequest('/reviews/');
    if (!result.reviews.length) return;
    catalogue.replaceChildren();
    result.reviews.forEach((review) => {
        const column = document.createElement('div');
        column.className = 'col-md-4';
        const stars = '★'.repeat(Math.max(1, Math.min(5, Number(review.rating))));
        column.innerHTML = `
            <figure class="testimonial-card h-100">
                <div class="stars" aria-label="${Number(review.rating)} out of 5 stars">${stars}</div>
                <blockquote>“${escapeHtml(review.quote)}”</blockquote>
                <figcaption><strong>${escapeHtml(review.customer_name)}</strong><span>${escapeHtml(review.service__name || 'Client review')}</span></figcaption>
            </figure>`;
        catalogue.append(column);
    });
}

function assistantAnswer(question) {
    const text = question.toLowerCase();
    const service = serviceCache.find((item) => text.includes(item.name.toLowerCase()));
    if (text.includes('available') || text.includes('what hairstyle') || text.includes('services') || text.includes('styles')) {
        return serviceCache.length
            ? `Mercy offers: ${serviceCache.map((item) => item.name).join(', ')}. Choose “Book an appointment” to see which styles are ready to book.`
            : 'I could not load the current service menu. Please contact Mercy directly.';
    }
    if (service && (text.includes('price') || text.includes('cost') || text.includes('much') || text.includes('long') || text.includes('duration') || text.includes('take'))) {
        return `${service.name}: ${priceText(service)}; estimated time: ${durationText(service)}. ${service.bookable ? 'You can book online.' : 'Online booking for this service is not configured yet.'}`;
    }
    if (text.includes('price') || text.includes('cost') || text.includes('much') || text.includes('long') || text.includes('duration')) {
        return 'Tell me the hairstyle name and I’ll look up its current price and estimated time.';
    }
    if (text.includes('hour') || text.includes('open')) {
        const hours = (businessConfig.working_hours || []).filter((entry) => entry.is_open)
            .map((entry) => `${entry.name} ${entry.opens_at}–${entry.closes_at}`).join(', ');
        return hours ? `Current opening hours: ${hours} (Africa/Nairobi).` : 'Mercy has not added opening hours yet. Please check with her directly.';
    }
    if (text.includes('where') || text.includes('location') || text.includes('address') || text.includes('direction')) {
        return businessConfig.address ? `Mercy’s salon is at ${businessConfig.address}.` : 'The salon address has not been added yet. Please contact Mercy for directions.';
    }
    if (text.includes('cancel') || text.includes('reschedul')) {
        const cancelNotice = businessConfig.cancellation_notice_hours;
        const rescheduleNotice = businessConfig.reschedule_notice_hours;
        return `Use the “Manage a booking” link with your booking reference and phone number. Cancellation needs ${cancelNotice} hours’ notice and rescheduling needs ${rescheduleNotice} hours’ notice; contact Mercy if your appointment is sooner.`;
    }
    if (text.includes('contact') || text.includes('phone') || text.includes('whatsapp')) {
        const contact = businessConfig.phone || (businessConfig.whatsapp_number ? `WhatsApp ${businessConfig.whatsapp_number}` : '');
        return contact ? `You can reach Mercy at ${contact}.` : 'Mercy has not added a phone or WhatsApp contact yet.';
    }
    if (text.includes('home service') || text.includes('home visit') || text.includes('home')) {
        return 'Mercy has not added home-service information yet. Please ask her directly so I do not give you the wrong details.';
    }
    if (text.includes('before') || text.includes('prepare')) {
        return 'Mercy has not added appointment preparation instructions yet. Please ask her directly about your chosen style.';
    }
    if (text.includes('book') || text.includes('appointment')) {
        return 'Choose a style, a date and one of the live available times on the booking page. Mercy will confirm your request.';
    }
    const faq = (businessConfig.faq || []).find((item) => text.includes(item.question.toLowerCase().replace(/[?]/g, '')));
    if (faq) return faq.answer;
    return 'I’m not sure, and I don’t want to guess. Please reach Mercy by phone or WhatsApp using the contact details on the page.';
}

function addAssistantMessage(text, isCustomer = false) {
    const messages = document.querySelector('#assistantMessages');
    if (!messages) return;
    const bubble = document.createElement('p');
    bubble.className = isCustomer ? 'assistant-bubble assistant-customer' : 'assistant-bubble';
    bubble.textContent = text;
    messages.append(bubble);
    messages.scrollTop = messages.scrollHeight;
}

function renderAssistant() {
    const toggle = document.querySelector('#assistantToggle');
    const panel = document.querySelector('#assistantPanel');
    if (!toggle || !panel) return;
    toggle.addEventListener('click', () => {
        panel.hidden = !panel.hidden;
        toggle.setAttribute('aria-expanded', String(!panel.hidden));
        if (!panel.hidden) document.querySelector('#assistantInput').focus();
    });
    document.querySelectorAll('[data-assistant-question]').forEach((button) => {
        button.addEventListener('click', () => {
            const question = button.dataset.assistantQuestion;
            addAssistantMessage(question, true);
            addAssistantMessage(assistantAnswer(question));
        });
    });
    const form = document.querySelector('#assistantForm');
    form?.addEventListener('submit', (event) => {
        event.preventDefault();
        const input = document.querySelector('#assistantInput');
        const question = input.value.trim();
        if (!question) return;
        addAssistantMessage(question, true);
        addAssistantMessage(assistantAnswer(question));
        input.value = '';
    });
}

setupGallery();
loadBusinessData();
loadReviews().catch((error) => {
    const catalogue = document.querySelector('#reviewCatalogue');
    if (catalogue) {
        const note = document.createElement('p');
        note.className = 'body-copy';
        note.textContent = error.message;
        catalogue.before(note);
    }
});
