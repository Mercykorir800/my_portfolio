// Prevent selecting a past appointment date in the browser.
const appointmentDate = document.querySelector('input[name="appointmentDate"]');
if (appointmentDate) {
    const today = new Date();
    const localDate = new Date(today.getTime() - today.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 10);
    appointmentDate.min = localDate;
}

document.querySelectorAll('[data-current-year]').forEach((element) => {
    element.textContent = new Date().getFullYear();
});

const appointmentForm = document.querySelector('#appointmentForm');
if (appointmentForm) {
    appointmentForm.addEventListener('submit', (event) => {
        event.preventDefault();

        if (!appointmentForm.reportValidity()) {
            return;
        }

        const formData = new FormData(appointmentForm);
        const message = [
            'Hi Mercy, I would like to request a hair appointment.',
            '',
            `Name: ${formData.get('fullName')}`,
            `Phone: ${formData.get('phoneNumber')}`,
            `Hairstyle: ${formData.get('hairstyle')}`,
            `Preferred date: ${formData.get('appointmentDate')}`,
            `Preferred time: ${formData.get('appointmentTime')}`,
            `Additional message: ${formData.get('message') || 'None'}`,
        ].join('\n');

        window.location.href = `https://wa.me/?text=${encodeURIComponent(message)}`;
    });
}
