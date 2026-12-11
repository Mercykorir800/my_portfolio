# Glomora

Glomora is a Django marketplace for discovering local beauty, hair, wellness, fashion and lifestyle professionals. It extends Mercy Jelimo's existing website rather than replacing its booking backend: Mercy's approved profile and hair-service catalogue remain available as the first provider on the platform.

The public experience includes service and professional directories, customer and professional accounts, appointments, favorites, product listings, an unpaid order-request checkout, reviews and a data-driven help assistant. New professional profiles require administrator approval before becoming public.

## Stack and routes

- Django 6.1, SQLite for local development and PostgreSQL for production.
- `/` marketplace home; `/services/`, `/professionals/` and `/shop/` directories.
- `/accounts/register/` and `/accounts/login/` for customer and professional accounts.
- `/dashboard/` redirects to the appropriate customer or professional dashboard.
- `/admin/` is the staff-only marketplace dashboard, including provider approvals, appointments, categories, services, products, image gallery, reviews, FAQs and contact inquiries.
- `/book/service/<id>/` requests an appointment for an individual service. `/book/` and `/manage-booking/` retain Mercy's earlier booking experience.
- `/api/` contains booking, availability, catalogue and content endpoints; `/api/assistant/` answers from published platform data.

Appointment dates and times use `Africa/Nairobi`. Booking availability is checked by the backend, and the PostgreSQL implementation serializes slot creation/rescheduling before checking conflicts and saving.

## Local setup (Windows PowerShell)

Use Python 3.15 or another supported Python version compatible with Django 6.1.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Admin is at `http://127.0.0.1:8000/admin/`.

Local SQLite is suitable for development and functional checks, but does not provide PostgreSQL's row-level locking guarantee for simultaneous bookings. Do not rely on SQLite for production booking concurrency.

## First-time configuration

1. Sign in to `/admin/`. Review the seeded Glomora categories and Mercy's existing provider profile.
2. Approve newly registered professional profiles in **Businesses and professionals**. New listings remain private until approved.
3. Configure each service's actual price and estimated duration, then enable the corresponding `is_price_configured` and `is_duration_configured` flags. A service with placeholder values cannot be booked.
4. Configure provider working hours and breaks. Add **Blocked periods** for holidays or unavailable time. Professionals can manage their own weekly hours and time-off blocks from their dashboard.
5. Add real gallery and service photos through Admin. Seeded category cover images are generic category imagery; do not identify them as a provider's work. Gallery sample images are labelled as inspiration unless an administrator confirms they are genuine completed work.
6. Configure a provider's actual phone, WhatsApp number and address on their profile. The public profile displays a map and directions only after a real address is supplied; the platform does not invent locations.
7. Publish reviews only after moderation. Customer reviews submitted through the dashboard are tied to completed appointments and are unpublished until approved.

Professional accounts can manage their profiles, services, product listings, hours and time off; confirm or decline pending appointments. Staff can create appointments manually through Admin. Those appointments are provider-scoped and block the same time slots as online bookings.

Customers can request appointments as guests or while signed in. To view linked appointment/order history and favorites, sign in before booking. A booking can also be found or managed with its reference and matching phone number at `/manage-booking/`.

## Orders and payment status

When `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET` and `MPESA_PASSKEY` are set, checkout sends a Daraja STK push to the customer's Safaricom number. The order stays unpaid until Safaricom reports result code `0`, either through `/payments/mpesa/callback/` or through the status check on the checkout page. Stock is not reduced. Without those variables, checkout still saves an unpaid order request and does not claim that payment succeeded. Use the sandbox base URL, shortcode `174379`, and a sandbox test number such as `254708374149` until the app is approved for live payments. Set `MPESA_CALLBACK_URL` to a public `https` address so Safaricom can reach the callback after deployment.

## Deployment

Glomora needs a running Django app and PostgreSQL. `vercel.json` deploys that app on Vercel, and `render.yaml` deploys it on Render with a Postgres database. Do not publish the repository as a static site: accounts, bookings and orders need the Django server.

`build.sh` installs dependencies, collects static files, and runs migrations when `DATABASE_URL` is set. Uploaded admin images are stored on the server disk. Vercel’s filesystem is temporary, so portfolio photos shipped in `static/images/` will load, but new admin uploads will not persist there. On Render, attach a persistent disk and set `MEDIA_ROOT` before relying on admin uploads.

### Vercel

Without Postgres, Vercel keeps the catalogue in a temporary database on `/tmp`. That lets the site open, and the database is rebuilt on a cold start. Orders, accounts, and M-Pesa results disappear when that instance goes away. Add Postgres before taking real payments.

1. Redeploy from `main`. The previous production deployment is still the one that tries to open `/var/task/db.sqlite3`.
2. In the Vercel project, add Postgres (Neon or Vercel Postgres) or paste the external Render `DATABASE_URL`.
3. Set `DJANGO_SECRET_KEY` to a long random value and `DJANGO_DEBUG` to `false`. Enable them for Production and for the build.
4. Redeploy again. Migrations run in the build when `DATABASE_URL`, `POSTGRES_URL`, or `POSTGRES_URL_NON_POOLING` is present.
5. `.vercel.app` hosts are allowed. For a custom domain, add it to `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` (include `https://`).

### Render

1. In the Render dashboard, create a new Blueprint and select this repository. `render.yaml` creates the web service and Postgres database in Frankfurt.
2. Apply the blueprint. Render creates Postgres, generates `DJANGO_SECRET_KEY`, and sets `DATABASE_URL`.
3. When prompted, enter the Daraja sandbox key, secret, and passkey. Set `MPESA_CALLBACK_URL` to `https://<your-service>.onrender.com/payments/mpesa/callback/`.
4. After the first successful deploy, open the Shell and run `python manage.py createsuperuser`.
5. The free web service sleeps when idle. A paid plan can mount a disk at `/var/data` for admin uploads.

Configure these environment variables with the hosting provider:

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Private random production secret; never commit it. |
| `DJANGO_DEBUG` | Set to `false` in production. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated production hostnames. `.vercel.app` and `.onrender.com` are added automatically when debug is off. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins, including `https://`, for custom domains. |
| `DATABASE_URL` | PostgreSQL connection URL. Required outside debug mode. |
| `DB_SSLMODE` | Defaults to `require` in production. |
| `MEDIA_ROOT` | Persistent upload path, such as `/var/data/media`; attach durable storage. |
| `BUSINESS_PHONE` | Mercy's legacy booking-page contact number, if configured. |
| `BUSINESS_WHATSAPP_NUMBER` | Mercy's legacy booking-page WhatsApp number, country code and digits. |
| `BUSINESS_ADDRESS` | Mercy's verified address for the legacy booking experience. Do not set until confirmed. |
| `BUSINESS_MAPS_URL` | Mercy's verified Google Maps URL. |
| `BUSINESS_INSTAGRAM_URL` | Mercy's actual profile URL. |
| `CANCELLATION_NOTICE_HOURS` | Cancellation cutoff for the legacy Mercy booking flow; defaults to `24`. |
| `RESCHEDULE_NOTICE_HOURS` | Rescheduling cutoff for the legacy Mercy booking flow; defaults to `24`. |

After deployment, create the first staff account using `python manage.py createsuperuser`. Enforce HTTPS, keep staff credentials private, back up PostgreSQL and use durable media storage for uploads. Django serves uploaded media only in debug mode; configure the host, reverse proxy or object storage to serve `MEDIA_URL` in production.

## Checks and tests

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test portfolio.tests
node --check static/js/site.js
node --check static/js/glomora-booking.js
node --check static/js/glomora-assistant.js
```

Tests cover provider-scoped bookings, double-booking rejection, idempotent retries, cancellation/rescheduling, blocked dates, role registration and ownership, catalogue rendering and order requests remaining unpaid. The simultaneous-booking row-lock test is skipped on SQLite and should be run against PostgreSQL before launch.
