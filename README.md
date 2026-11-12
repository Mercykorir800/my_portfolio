# Mercy Jelimo Hair Portfolio

A responsive frontend-only hairdressing portfolio built with HTML, CSS, Bootstrap, and JavaScript. It is a static site: it does not use Django, a database, or a backend service.

## Project structure

- `index.html` — homepage with the portfolio, services, gallery, testimonials, and contact details.
- `book/index.html` — appointment request form.
- `static/css/site.css` — responsive layout and styling.
- `static/js/site.js` — appointment date validation, current year, and WhatsApp booking message.
- `static/images/` — profile and other local images.

## Preview locally

Open the folder with VS Code's Live Server extension, or run a local static server from the project directory:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000/`. The appointment page is at `http://localhost:8000/book/`.

## Deploy to Vercel

1. Push this repository to GitHub and import it into Vercel.
2. The root `vercel.json` selects the **Other** framework preset and disables build/install commands. Keep the Vercel project root set to the repository root.
3. Deploy. Vercel serves `index.html` at `/`, `book/index.html` at `/book/`, and the contents of `static/` as static assets. No environment variables, database, build step, or backend are required.

If the existing Vercel project still reports Django settings or `DATABASE_URL`, it is using old project configuration or an old deployment. Remove the Django build overrides, redeploy from this repository state, and confirm the deployment's root directory points to the repository root.

## Booking behavior

The appointment form validates its required fields in the browser and opens WhatsApp with a pre-filled message. The visitor reviews and sends that message from WhatsApp. The form does **not** save or transmit appointment details on its own. This is intentional for the frontend-only version.

To direct visitors to your WhatsApp directly, update `https://wa.me/?text=...` in `index.html` and the WhatsApp URL in `static/js/site.js` to include your country code and phone number without `+`, spaces, or punctuation, for example `https://wa.me/2547XXXXXXXX?text=...`.

## Before sharing the site

- Replace the hairstyle inspiration images and sample testimonials with your own work and real client feedback.
- Replace the placeholder location, phone number, and Instagram profile in `index.html`.
- Add your WhatsApp number as described above if you want booking messages to open your chat directly.
