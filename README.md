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

## Deploy to Vercel

Vercel detects Django from `manage.py`, uses `config/wsgi.py` as the application entry point, and collects files from `STATIC_ROOT` for its CDN. No `api/index.py` shim or custom routing file is needed.

1. Push this repository to GitHub and import it as a project in Vercel.
2. Create a persistent PostgreSQL database with a provider such as Neon or Supabase. SQLite is only for local development; Vercel's function filesystem is temporary and must not store appointment records.
3. In the Vercel project settings, add these environment variables for **Production**, **Preview**, and **Development** as appropriate:
   - `DJANGO_SECRET_KEY` — a private, randomly generated key. Generate one locally with `python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DATABASE_URL` — the PostgreSQL connection URL from your database provider.
   - `DJANGO_ALLOWED_HOSTS` — comma-separated hostnames, without `https://`, such as `your-project.vercel.app,www.example.com`. Vercel deployment hostnames are also added automatically.
   - `DJANGO_CSRF_TRUSTED_ORIGINS` — comma-separated HTTPS origins, such as `https://your-project.vercel.app,https://www.example.com`.
   - `DJANGO_DEBUG` — set to `False` outside local development.
4. Deploy from the Vercel dashboard or install the current Vercel CLI and run `vercel` from the project directory.
5. Apply database migrations after the environment variables are set. With the Vercel CLI installed, run `vercel env pull .env.local`, then `python manage.py migrate`. The settings load `.env.local` for local commands; that file is excluded from Git. Create your admin user with `python manage.py createsuperuser` using the same pulled database environment.
6. Open the deployed site and submit a test appointment request. Check that it appears in `/admin/`.

Vercel builds also need the environment variables above because Django settings are loaded while static files are collected. Never commit database URLs, `.env.local`, or production secret keys.

## Before publishing

- Update the stylist introduction and page titles in `templates/base.html` and `templates/portfolio/home.html` to reflect your brand story.
- Add your real phone number, studio location, and Instagram profile in `templates/portfolio/home.html` and `templates/base.html`. The WhatsApp buttons currently open a pre-filled message without a specific recipient; update their `wa.me` URL with your international phone number.
- Your profile photo is stored in `static/images/mercy-jelimo-profile.jpeg` and displayed in the About section. Replace it with a new image at the same path if you want to update it. Replace the Unsplash hairstyle inspiration photos in `portfolio/views.py` and the hero image in `templates/portfolio/home.html` with photos of your own work.
- Replace the sample review cards in `portfolio/views.py` with genuine client feedback.
- Set your actual contact details, database, and Vercel environment variables before deployment.

The Google Fonts, Bootstrap, and Unsplash images load from external CDNs and need an internet connection.
