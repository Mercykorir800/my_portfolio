# My Hairdressing Portfolio

A responsive hairdressing portfolio and appointment-request site built with Django, Bootstrap, HTML, CSS, and JavaScript.

## Project structure

- `config/` — Django project settings and the main URL router.
- `portfolio/` — reusable portfolio app, appointment model, form, views, and admin setup.
- `templates/` — shared page layout and the home and booking pages.
- `static/` — custom responsive styles and small browser-side enhancements.

## Run locally

1. Create and activate a virtual environment.
2. Install the project dependency: `python -m pip install -r requirements.txt`
3. Create the database tables: `python manage.py migrate`
4. Start the development server: `python manage.py runserver`
5. Open `http://127.0.0.1:8000/` in your browser.

To review appointment requests in Django admin, create an admin login with `python manage.py createsuperuser`, then visit `http://127.0.0.1:8000/admin/`.

## Before publishing

- Update the stylist introduction and page titles in `templates/base.html` and `templates/portfolio/home.html` to reflect your brand story.
- Add your real phone number, studio location, and Instagram profile in `templates/portfolio/home.html` and `templates/base.html`. The WhatsApp buttons currently open a pre-filled message without a specific recipient; update their `wa.me` URL with your international phone number.
- Your profile photo is stored in `static/images/mercy-jelimo-profile.jpeg` and displayed in the About section. Replace it with a new image at the same path if you want to update it. Replace the Unsplash hairstyle inspiration photos in `portfolio/views.py` and the hero image in `templates/portfolio/home.html` with photos of your own work.
- Replace the sample review cards in `portfolio/views.py` with genuine client feedback.
- Set a private `DJANGO_SECRET_KEY`, configure `DJANGO_ALLOWED_HOSTS`, and use production settings before deploying. Do not use the development server for production.

The Google Fonts, Bootstrap, and Unsplash images load from external CDNs and need an internet connection.
