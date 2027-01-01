# TechBazaar — E-Store Website

A complete, working e-commerce store built with **Python + Django**, designed for the Pakistani market: prices in PKR, Cash on Delivery, prominent sale/offers, and free delivery over Rs 5,000.

Built by **Zohaib Bin Naseer** (BS Computer Science, Lahore Leads University, Main Campus) as a professional portfolio project.

## Features (all working and tested)

- **Catchy, animated, responsive UI** — animated gradient hero/top bar with Mega Sale banner, colourful category cards with hover shine, product cards with hover lift/shadow and photo zoom, pulsing sale badges, scroll fade-in animations (respecting prefers-reduced-motion), sticky header with search, mobile-friendly layout
- **Sale & Offers everywhere** — sale badges with discount %, old price struck through, "You save Rs X", dedicated Sale section and Sale-only filter, biggest-discount sorting
- **Categories** — Audio, Mobile Accessories, Wearables, Gaming, Home & Living, each with its own shop page
- **Product listing** — search, category filter, sale-only filter, sorting (price low/high, biggest discount, top rated, name)
- **Product detail pages** — rating, reviews count, stock status, quantity selector, Add to Cart and Buy Now, related products, SEO title/meta per product
- **Cart** — add, update quantity, remove; totals always calculated from live database prices; sale savings total; delivery fee logic (Rs 250 flat, FREE at Rs 5,000+ subtotal) with "add Rs X more for free delivery" hint
- **Checkout** — login required; full client + server validation with inline red errors (Pakistani mobile 03xx-xxxxxxx / +92, name/address/city/email), wrong input never places an order and entered data is preserved; Cash on Delivery, order saved with order number (e.g. TB-1A2B3C4D), stock reduced automatically, confirmation page
- **Wishlist** — logged-in users save products with the ♥ heart, wishlist page, move-to-cart
- **Reviews & ratings** — logged-in users write star reviews on product pages; average rating updates; clearly-labelled sample reviews seeded
- **Coupons** — promo codes managed in admin (seeded `WELCOME10` = 10% off), invalid/expired codes show an error and never apply, totals recalculate in cart, checkout and on the saved order
- **Order tracking** — order number + mobile number shows live order status; wrong details show an error
- **Contact page, newsletter signup, About/FAQ/Shipping & Returns/Privacy/Terms pages, styled 404, breadcrumbs, recently-viewed products, stock status (In Stock / Only X left / Out of Stock), trust badges, professional footer, back-to-top, search no-results suggestions** — all working, saved to DB/admin where relevant
- **SEO** — unique title/meta description per page (home/category/sale/product/info), Open Graph + Twitter cards, canonical URLs, semantic HTML with alt text, `robots.txt`, `sitemap.xml` (products/categories/static), JSON-LD Product + Organization/WebSite structured data
- **Professional UI & fonts** — Poppins headings + Inter body (self-hosted woff2 fonts with system fallback), premium hero with floating glass product cards + live sale countdown, gradient cards with hover lift/image zoom/quick-view, sticky header shadow, button ripple, SVG trust icons, premium footer, responsive at mobile (375px, hamburger menu), tablet (768px) and desktop, focus/error states, catchy colours and animations kept
- **Accounts & login-required checkout** — browsing/cart are open, but placing an order requires login; guests are redirected to login with a clear message and returned to checkout after login/signup. Signup/login/logout, My Orders history
- **Admin panel** — manage products, categories, prices, sale offers, stock and orders at `/admin/`; prices/stock/featured editable directly from the product list
- **Owner Dashboard** — staff-only page at `/owner-dashboard/` showing live database counts (registered accounts, total orders, total sales, products, categories, reviews, wishlist items, contact messages, newsletter subscribers), recent 5 accounts, recent 5 orders and low-stock products; link appears in header/footer only for staff users, customers get 403 and guests are sent to login
- **Real product photos & proper product names** — every product has a real photo (free-to-use Pexels images stored locally in `store/static/store/img/products/`, credits in `CREDITS.md`) and a descriptive e-commerce name, e.g. "Bluetooth Smart Watch with AMOLED Display, Calling & Heart-Rate Tracking"; photos show on cards, category/search pages, product detail, cart and checkout
- **Seed data** — 16 realistic products across 5 categories, 13 of them on sale with correct old/new prices

## Tech Stack

- Python 3.12, Django 5.1
- SQLite (default) / PostgreSQL via `DATABASE_URL`
- HTML, CSS, vanilla JavaScript (all shopping logic also works without JS)
- WhiteNoise for static files, Gunicorn for production

## Run Locally

```bash
cd zohaib-estore
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_store      # loads categories + 16 sample products
python manage.py runserver
```

Open http://127.0.0.1:8000/

## Database

The store is fully database-driven through the Django ORM — every account, order, product, price, review and message is a real database row, and every page (home, cart, checkout, dashboard, admin) reads/writes the same database.

- **Default: SQLite** — zero setup. `python manage.py migrate` creates `db.sqlite3` in the project folder; `python manage.py seed_store` loads 5 categories, 16 products, the `WELCOME10` coupon and 3 labelled sample reviews (with their sample reviewer accounts). Re-running the seeder is safe.
- **Production: PostgreSQL** — set the `DATABASE_URL` environment variable and the same code uses Postgres instead (via `dj-database-url` + `psycopg2-binary`, already in `requirements.txt`):

  ```bash
  export DATABASE_URL="postgres://USER:PASSWORD@HOST:5432/DBNAME"
  python manage.py migrate
  python manage.py seed_store
  ```

  No code changes are needed; migrations create identical tables on either database.

### Tables / models

| Model | Table | What it stores |
|---|---|---|
| `User` (Django auth) | `auth_user` | Registered customer + owner accounts (passwords are hashed, never readable) |
| `Category` | `store_category` | Shop categories with colours/taglines |
| `Product` | `store_product` | Products, PKR price/old price, stock, rating, photo path |
| `Order` | `store_order` | Orders: customer, phone, address, subtotal, coupon discount, delivery fee, total, status |
| `OrderItem` | `store_orderitem` | Line items of each order (product name/price snapshot + quantity) |
| `WishlistItem` | `store_wishlistitem` | Products saved by logged-in users |
| `Review` | `store_review` | Star reviews (one per user per product; sample reviews flagged) |
| `Coupon` | `store_coupon` | Promo codes, % off, minimum subtotal, expiry |
| `ContactMessage` | `store_contactmessage` | Contact-form messages |
| `NewsletterSubscriber` | `store_newslettersubscriber` | Sale-alert email signups |

Migrations live in `store/migrations/` (`0001_initial`, `0002_product_image`, `0003_...`) and cover every model — `python manage.py makemigrations --check` reports no missing migrations.

### How the owner sees accounts, orders and sales

1. Create the owner (superuser) account once — see **Admin access** below. This account is staff, which unlocks both views; normal customers never see them.
2. **Owner Dashboard** — log in on the store, then open `/owner-dashboard/` (or use the "Owner Dashboard" link that appears in the header/footer for staff). One page shows: total registered accounts, total orders, total sales amount (sum of order totals, cancelled excluded), products, categories, reviews, wishlist items, contact messages, newsletter subscribers, the 5 newest accounts (username, email, joined date), the 5 latest orders (number, customer, total, status, date) and low-stock products. All numbers are live database queries.
3. **Admin Panel** — `/admin/` for full record-level control: every account (`/admin/auth/user/`), every order with its items, products/prices/stock, coupons, reviews, contact messages and subscribers; edit order status here as orders are confirmed/shipped/delivered.

### Admin access

Create your own admin account (no default password is shipped):

```bash
python manage.py createsuperuser
```

Then log in at http://127.0.0.1:8000/admin/ to manage products, offers and orders.

### Run tests

```bash
python manage.py test store
```

38 automated tests cover home/sale, categories, search, sorting, discount math, cart totals, delivery rules, login-required checkout (guest blocked, next-redirect), validation (phone/address/city/email/signup/login/quantity-vs-stock), SEO endpoints/meta/JSON-LD, wishlist, reviews, coupons, order tracking, contact, newsletter, info pages/404, recently-viewed, stock status and owner-dashboard access control + live DB counts. See `TESTING.md`.

## Project Structure

```
config/            Django project settings and root URLs
store/
  models.py        Category, Product, Order, OrderItem, WishlistItem, Review, Coupon, ContactMessage, NewsletterSubscriber
  views.py         Home, listing, detail, cart, checkout, auth, orders
  cart.py          Session cart with price/delivery logic
  forms.py         Checkout + signup forms with validation
  admin.py         Admin configuration
  tests.py         38 automated tests
  sitemaps.py      SEO sitemap definitions
  demo/            Demo video recorder + responsive screenshots
  management/commands/seed_store.py   Sample data seeder
  templates/       HTML templates
  static/          CSS, JS and product photos (store/img/products/)
requirements.txt
Procfile           For Render/Railway-style deployment
```

## Deployment — Vercel + Neon (permanent free link)

The permanent home for TechBazaar is **Vercel Hobby (free, no card)** for the
app — a permanent `https://<project>.vercel.app` domain — plus **Neon free
PostgreSQL** for the database, so accounts/orders persist (Vercel's
filesystem is ephemeral, so SQLite would reset there). This replaces the
Railway trial deployment, which expires after 30 days / $5 credit.

Already prepared in this repo: `api/index.py` (serverless WSGI entrypoint),
`vercel.json` (all routes rewritten to the Django function, 60s max
duration, templates/static included), `vercel-build.sh` (installs deps,
collects static files, runs migrations + seed against `DATABASE_URL`),
`.vercelignore`, `.python-version` (3.12). Static files are served by
WhiteNoise through the function.

Steps:

1. Create a free Neon project (neon.tech) and copy the **pooled**
   connection string (host contains `-pooler`, ends with
   `?sslmode=require`).
2. Import this GitHub repo into Vercel (Hobby plan, framework preset:
   Other). Root directory = repo root.
3. Set environment variables (Production + Preview):

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | Neon pooled PostgreSQL URL |
   | `SECRET_KEY` | A long random secret (never commit it) |
   | `DEBUG` | `False` |
   | `ALLOWED_HOSTS` | `.vercel.app` (add custom domain later if any) |
   | `SITE_URL` | `https://<project>.vercel.app` (for canonical/SEO links) |

4. Deploy. The build runs migrations and seeds the store on Neon.
5. Create the owner admin account (no shell on Vercel): sign up on the
   live site, then promote that user to staff/superuser in Neon's SQL
   editor: `UPDATE auth_user SET is_staff=true, is_superuser=true WHERE username='<you>';`
   Then `/admin/` and `/owner-dashboard/` open with that login.

### Other hosts (still supported)

- **Railway / Render**: connect the GitHub repo, build command
  `./build.sh`, start command from `Procfile` (`gunicorn config.wsgi`).
  Railway is currently a 30-day/$5 trial; Render free asked for a card.
- **PythonAnywhere**: point the WSGI file at `config.wsgi`, map
  `/static/` to the `staticfiles` folder after `collectstatic`.

## Business Rules

- Delivery fee: **Rs 250** flat; **FREE** when subtotal is Rs 5,000 or more (defined in `config/settings.py`)
- Payment: **Cash on Delivery**
- Discount % and savings are calculated from `old_price` vs `price` in the database — change a price in admin and every page, cart and total updates consistently
