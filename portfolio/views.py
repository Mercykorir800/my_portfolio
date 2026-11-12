from django.shortcuts import render
from django.contrib import messages
from django.shortcuts import redirect

from .forms import AppointmentForm


def home(request):
    """Render the portfolio landing page and its sample portfolio content."""
    services = [
        {
            'name': 'Knotless Braids',
            'description': 'Lightweight, seamless braids designed to protect your natural hair.',
            'image': 'photo-1595476108010-b4d1f102b1b1',
            'position': 'center',
        },
        {
            'name': 'Miracle Knots',
            'description': 'A neat, versatile style with a beautiful finish and lasting hold.',
            'image': 'photo-1524504388940-b1c1722653e1',
            'position': 'center',
        },
        {
            'name': 'Goddess Braids',
            'description': 'Soft, flowing details bring a little extra magic to every braid.',
            'image': 'photo-1534528741775-53994a69daeb',
            'position': 'center',
        },
        {
            'name': 'Coco Twists',
            'description': 'Defined, protective twists with an effortlessly polished look.',
            'image': 'photo-1529139574466-a303027c1d8b',
            'position': 'center',
        },
        {
            'name': 'Cute Curls',
            'description': 'Bouncy, joyful curls shaped to suit your own unique style.',
            'image': 'photo-1508214751196-bcfd4ca60f91',
            'position': 'center',
        },
        {
            'name': 'Locs & Retouch',
            'description': 'Thoughtful loc care, dreadlock retouch, and twist refreshes.',
            'image': 'photo-1517841905240-472988babdf9',
            'position': 'center',
        },
    ]
    gallery = [
        {'image': 'photo-1595476108010-b4d1f102b1b1', 'alt': 'Protective hairstyle inspiration'},
        {'image': 'photo-1524504388940-b1c1722653e1', 'alt': 'Braided hairstyle inspiration'},
        {'image': 'photo-1534528741775-53994a69daeb', 'alt': 'Elegant hairstyle inspiration'},
        {'image': 'photo-1529139574466-a303027c1d8b', 'alt': 'A confident beauty look'},
        {'image': 'photo-1508214751196-bcfd4ca60f91', 'alt': 'Natural curls inspiration'},
        {'image': 'photo-1517841905240-472988babdf9', 'alt': 'A beautiful natural hair look'},
    ]
    testimonials = [
        {
            'quote': 'I felt so comfortable throughout my appointment, and my braids came out even more beautiful than I imagined.',
            'name': 'A happy client',
            'style': 'Knotless Braids',
        },
        {
            'quote': 'Such a lovely experience from start to finish. My style still looks amazing weeks later!',
            'name': 'A happy client',
            'style': 'Coco Twists',
        },
        {
            'quote': 'You can tell how much care goes into every detail. I left feeling confident and beautiful.',
            'name': 'A happy client',
            'style': 'Goddess Braids',
        },
    ]
    return render(request, 'portfolio/home.html', {
        'services': services,
        'gallery': gallery,
        'testimonials': testimonials,
    })


def book_appointment(request):
    """Save a valid booking request and show clear feedback to the client."""
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your appointment request is in! I will be in touch to confirm.')
            return redirect('portfolio:book')
    else:
        form = AppointmentForm()

    return render(request, 'portfolio/booking.html', {'form': form})
