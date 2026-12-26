# Muskan Boutique — Full-Stack Website

A deployable Flask website for Muskan Boutique with a responsive luxury storefront, customer order/enquiry forms, contact messages, persistent SQL database support, and a password-protected admin dashboard.

## Included features

- Premium burgundy / champagne visual identity using the supplied boutique images.
- Responsive collection, custom-stitching, jewellery, about and contact sections.
- Customer custom-order form (name, phone, city, category and requirements).
- Contact form.
- Orders and messages saved to a database.
- Admin login at `/admin/login`.
- Admin dashboard to review enquiries and update order statuses.
- Health endpoint at `/health`.
- PostgreSQL support for production and SQLite for local testing.
- Render deployment blueprint.

## Important: deployment settings

The site is fully implemented, but a live deployment requires your own hosting/database account and private credentials. Do not publish without setting these environment variables:

- `SECRET_KEY`: long random secret.
- `DATABASE_URL`: PostgreSQL connection string (recommended for production).
- `ADMIN_USERNAME`: admin login username.
- `ADMIN_PASSWORD_HASH`: secure Werkzeug password hash, not a plain-text password.
- `WHATSAPP_NUMBER`: international format digits only, e.g. 923001234567 (replace with the real business number).

Optional:
- `INSTAGRAM_URL`
- `FACEBOOK_URL`
- `COOKIE_SECURE` (set `true` on HTTPS hosting).

## Deploy to Render

1. Extract this ZIP and push the `Muskan_Boutique_FullStack` folder to a private/public GitHub repository.
2. Create a PostgreSQL database in Render (or use another managed PostgreSQL provider such as Neon). Copy its **internal** connection string if the web service is also on Render.
3. In Render, choose **New → Blueprint**, connect the repository and select `render.yaml`.
4. Add the missing environment values when prompted:
   - `DATABASE_URL` = PostgreSQL connection string.
   - `ADMIN_PASSWORD_HASH` = generated hash (instructions below).
   - `WHATSAPP_NUMBER` = actual business WhatsApp number.
5. Deploy. Render installs dependencies and runs Gunicorn. Check `/health`.
6. Visit `/admin/login` and sign in using the username and the original password used to create the hash.

### Generate the admin password hash

Run locally in a terminal after installing requirements:

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR-STRONG-UNIQUE-PASSWORD'))"
```

Paste the printed hash into Render as `ADMIN_PASSWORD_HASH`. Do not use the example password above literally. Keep the password and database URL private.

## Run locally on Windows PowerShell

```powershell
cd Muskan_Boutique_FullStack
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`, and `WHATSAPP_NUMBER`. Then:

```powershell
$env:FLASK_APP="app.py"
flask run
```

Open `http://127.0.0.1:5000`. Admin: `http://127.0.0.1:5000/admin/login`.

## Database notes

SQLite is used for local testing. For production use PostgreSQL. On free hosting, local SQLite files may be erased when an instance restarts or redeploys; use managed PostgreSQL for durable customer records. The database tables are created automatically at application startup.

## What this version does not claim

- No payment gateway is connected.
- No automatic courier booking or tracking is connected.
- No email/SMS notifications are sent.
- No inventory or product catalogue management screen is included; customers submit custom enquiries and the boutique confirms details directly.

These can be added later if the business needs them. The website does not invent prices, stock availability, delivery timelines or customer reviews.
