// Set the earliest selectable date to today; Django validates it again on submit.
const appointmentDate = document.querySelector('input[name="appointment_date"]');
if (appointmentDate) {
    const today = new Date();
    const localDate = new Date(today.getTime() - today.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 10);
    appointmentDate.min = localDate;
}
