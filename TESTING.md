# TechBazaar — Testing Report

Tested on 2027-01-01 with Django's test client (automated) plus a live local server checked with curl.

## Automated tests — 38/38 passed

Run with: `python manage.py test store`

| # | Test | What it verifies | Result |
|---|---|---|---|
| 1 | Home loads with sale & categories | Home returns 200, Mega Sale banner, Sale & Offers section, category names, 44% OFF badge | Pass |
| 2 | Category filter | `?category=gaming` shows only Gaming products | Pass |
| 3 | Search | `?q=earbuds` finds earbuds, excludes unrelated products | Pass |
| 4 | Sale-only + sorting | Sale filter hides non-sale products; price low-to-high order correct | Pass |
| 5 | Product detail + discount math | Rs 4,499 vs old Rs 7,999 = 44% OFF, saving Rs 3,500; both prices shown | Pass |
| 6 | Cart add/update/remove + totals | 1 x Rs 4,499 = Rs 4,749 with Rs 250 delivery; quantity 2 = Rs 8,998 with FREE delivery; remove empties cart | Pass |
| 7 | Checkout creates order | Order saved in DB with correct subtotal/delivery/total, order items created, stock reduced 25 → 24, confirmation page shows order number | Pass |
| 8 | Checkout validation | Invalid phone number rejected with clear error, no order created | Pass |
| 9 | Delivery fee below threshold | Subtotal Rs 1,498 + Rs 250 delivery = Rs 1,748 total | Pass |
| 10 | Signup, login, order history | Account created, order placed while logged in appears in My Orders, logout/login works | Pass |
| 11 | Empty-cart checkout | Logged-in user with empty cart redirects to product listing | Pass |
| 12 | Guest checkout blocked | Guest clicking checkout → login with "Please login or create an account to place your order" + `next=/checkout/`; guest POST creates no order | Pass |
| 13 | Login/signup return to checkout | `next` parameter honoured after login and after signup | Pass |
| 14 | Checkout validation | Bad phone/address/city/email rejected with inline errors, data preserved, no order; +92 phone accepted and normalised to 03xx-xxxxxxx | Pass |
| 15 | Signup/login validation | Duplicate username/email and password mismatch rejected; wrong password shows clear error | Pass |
| 16 | Quantity vs stock | Ordering more than stock rejected with message, cart unchanged | Pass |
| 17 | SEO | robots.txt + sitemap.xml 200 with product/category/info URLs; canonical, Open Graph, JSON-LD Product/WebSite present; unique category/sale titles | Pass |
| 18 | Wishlist | Add/remove, wishlist page, move-to-cart; guests redirected to login | Pass |
| 19 | Reviews | Logged-in review saved and shown, rating updates; invalid/guest reviews rejected | Pass |
| 20 | Coupons | WELCOME10 = 10% off recalculates cart + saved order totals; invalid code rejected, totals unchanged | Pass |
| 21 | Order tracking | Correct order number + phone shows status; wrong phone shows error | Pass |
| 22 | Contact + newsletter | Messages/subscribers saved to DB; invalid and duplicate handling verified | Pass |
| 23 | Info pages, 404, search suggestions, recently viewed, stock status | All info pages 200, styled 404, no-results suggestions, recently-viewed on home, Only X left / Out of Stock labels | Pass |

| 24 | Owner dashboard access control | Anonymous → login redirect with `next=/owner-dashboard/`; logged-in non-staff customer → 403 and no dashboard link in header; staff sees the link | Pass |
| 25 | Owner dashboard live DB counts | Staff dashboard numbers match live queries (accounts, orders, products, categories, reviews, wishlist, contact, newsletter); total sales = sum of order totals excluding cancelled; recent users/orders and low-stock product shown from DB | Pass |

(Tests 12–25 above group several automated test methods each; total suite = 38 tests.)

## Live server check (curl, all HTTP 200)

- `/` home, `/products/`, `/products/?sale=1`, `/products/?category=wearables`, `/products/?q=earbuds`, `/track-order/`, `/contact/`, `/about/`, `/faq/`, `/shipping-returns/`, `/privacy-policy/`, `/terms/`, `/robots.txt`, `/sitemap.xml` (guest `/checkout/` and `/wishlist/` correctly redirect to login)
- `/product/bluetooth-smart-watch-with-amoled-display-calling-heart-rate-tracking/`, `/cart/`, `/accounts/login/`, `/accounts/signup/`, `/admin/login/`
- Product photos served from `/static/store/img/products/` (verified HTTP 200, e.g. smart-watch.jpg, wireless-earbuds.jpg); home/detail/search/category/cart pages visually checked with real photos

## Database integration verified end-to-end (real DB, 2027-01-01)

- Real flows against the actual `db.sqlite3`: signup created a user row → add-to-cart → checkout created an order row (`TB-4317BCE6`, Rs 4,749, 1 item) and reduced product stock 25 → 24.
- The new account and order appeared immediately on `/owner-dashboard/` (accounts card, recent accounts, recent orders, total sales) and in Django admin (`/admin/auth/user/`, `/admin/store/order/`, both HTTP 200 with the records listed).
- Test user/order/owner were deleted afterwards and stock restored to 25; final DB is the clean seeded state (3 sample reviewer accounts, 16 products, 5 categories, 0 orders).
- `makemigrations --check` → no missing migrations. Fresh setup on an empty database (migrate + `seed_store`) reproduced 16 products, 5 categories, 3 sample reviews, `WELCOME10` coupon.
- Owner dashboard screenshot (sample data in a throwaway copy, real DB untouched): `demo/screenshot-owner-dashboard.png`.

## Seed data verified

`python manage.py seed_store` loads 5 categories and 16 products with real photos and descriptive names (13 on sale). Re-running it is safe (update-or-create by photo path, no duplicates; legacy placeholder products are removed). A fresh copy (migrate + seed_store on an empty database) was verified to reproduce all 16 products with images present.

## Known limitations (honest list)

- Product photos are free-to-use Pexels images (see `CREDITS.md`); they are illustrative, so a brand mark visible in a photo does not mean that brand is sold.
- Payment is Cash on Delivery only; no online card payment gateway (needs a merchant account).
- No email/SMS order notifications yet.
- Not yet deployed live — needs Zohaib's hosting account (see README deployment notes).

## Responsive screenshots (demo/ folder, visually checked)

- `screenshot-mobile-home.png` (375px) — hamburger menu, search, category pills, hero
- `screenshot-mobile-product.png` (375px) — breadcrumbs, product photo, sale badge
- `screenshot-tablet-category.png` (768px) — category grid, wishlist hearts, stock status
- `screenshot-desktop-home.png` (1920px) — full nav, trust badges, offers, categories
- `screenshot-owner-dashboard.png` (1600px) — staff-only database overview: stat cards, recent accounts/orders, low stock

## Demo video

`demo/techbazaar-estore-demo.mp4` — muted 89.9s 1080p (1920x1080, 30fps, H.264, no audio stream) real-browser recording: categories → Wearables → smart watch + reviews → cart + WELCOME10 coupon → guest checkout blocked → signup → checkout → wrong-phone error → fix → order confirmed. Normal-size cursor, natural typing, no audio track.
