from django.core.management.base import BaseCommand
from django.utils.text import slugify
from django.contrib.auth.models import User
from store.models import Category, Coupon, Product, Review

CATEGORIES = [
    ("Audio", "Earbuds, headphones and speakers", "#7c3aed", "#db2777"),
    ("Mobile Accessories", "Chargers, covers and power banks", "#2563eb", "#06b6d4"),
    ("Wearables", "Smart watches and fitness bands", "#059669", "#84cc16"),
    ("Gaming", "Controllers, keyboards and headsets", "#dc2626", "#f97316"),
    ("Home & Living", "Smart home and daily essentials", "#d97706", "#eab308"),
]

# name, category, price, old_price, rating, reviews, featured, badge, image file, description
# Product photos are free-to-use Pexels images stored locally - see CREDITS.md.
PRODUCTS = [
    ("Wireless Earbuds with Charging Case - Bluetooth 5.3, Deep Bass & 36-Hour Playtime", "Audio", 4499, 7999, "4.8", 1240, True, "Best Seller", "wireless-earbuds.jpg",
     "True wireless earbuds with Bluetooth 5.3, deep bass sound, clear-call microphones, touch controls and up to 36 hours total playtime with the charging case. IPX5 sweat resistance makes them ideal for music, calls, gaming and daily travel."),
    ("Wireless Over-Ear Headphones with Noise Reduction & 60-Hour Battery", "Audio", 6999, 10999, "4.7", 860, True, "", "over-ear-headphones.jpg",
     "Comfortable over-ear Bluetooth headphones with noise reduction, rich balanced sound, soft cushioned ear cups, built-in microphone and up to 60 hours of battery life on a single charge."),
    ("Portable Bluetooth Speaker Set (2-Pack) with Deep Bass & 18-Hour Battery", "Audio", 5499, None, "4.6", 430, False, "New Arrival", "bluetooth-speaker.jpg",
     "Set of two compact portable Bluetooth speakers with deep bass, clear stereo sound, carry straps and up to 18 hours of playtime. Perfect for home, picnic, travel and small gatherings."),
    ("66W Fast Charger with USB Cable - Quick Charge for Android Phones", "Mobile Accessories", 2499, 3999, "4.9", 2100, True, "Best Seller", "fast-charger.jpg",
     "66W fast-charging adapter with charging cable included. Charges compatible Android phones quickly and safely with over-voltage, over-current and temperature protection."),
    ("20000mAh Power Bank with 22.5W Fast Charging & Dual Output", "Mobile Accessories", 3999, 5999, "4.7", 1750, True, "", "power-bank.jpg",
     "Slim 20000mAh power bank with 22.5W fast charging, dual output for charging two devices at once and a braided charging cable included. Charges most phones four to five times - ideal for travel and load-shedding."),
    ("Printed Shockproof Phone Case - Assorted Designs & Colours", "Mobile Accessories", 999, 1799, "4.5", 640, False, "", "phone-case.jpg",
     "Stylish printed phone case with shock-absorbing edges, raised camera and screen protection and an anti-slip grip. Available in assorted colourful designs - choose your favourite style at checkout notes."),
    ("Braided USB-C Fast-Charging Cable 100W (2 Metre)", "Mobile Accessories", 749, None, "4.6", 980, False, "", "usb-c-cable.jpg",
     "2-metre nylon braided USB-C cable supporting up to 100W fast charging and fast data transfer. Strong, tangle-resistant and tested for everyday bending."),
    ("Bluetooth Smart Watch with AMOLED Display, Calling & Heart-Rate Tracking", "Wearables", 8999, 14999, "4.8", 1320, True, "Best Seller", "smart-watch.jpg",
     "Smart watch with a bright AMOLED display, Bluetooth calling, heart-rate and SpO2 tracking, 120+ sport modes, sleep tracking, IP68 water resistance and up to 10 days of battery life."),
    ("Fitness Tracker Band with Heart-Rate, Sleep & Step Tracking (Yellow)", "Wearables", 3499, 5499, "4.4", 510, False, "", "fitness-tracker.jpg",
     "Lightweight fitness band in bright yellow with step counting, heart-rate and sleep tracking, message notifications and up to 14 days of battery life. Great for daily health and fitness goals."),
    ("Game Controller for PC & Android with Dual Vibration", "Gaming", 5999, 8999, "4.7", 720, True, "", "game-controller.jpg",
     "Comfortable game controller for PC and Android with responsive buttons, dual vibration feedback, precise analogue sticks and plug-and-play setup for racing, sports and action games."),
    ("RGB Gaming Keyboard & Mouse Combo with Mechanical Keys", "Gaming", 8499, 11999, "4.8", 390, False, "New Arrival", "gaming-keyboard-mouse.jpg",
     "Gaming keyboard and mouse combo with mechanical-feel keys, RGB backlighting, anti-ghosting keys and a high-precision gaming mouse for fast, accurate gaming and typing."),
    ("Wired Gaming Headset with Microphone & Surround Sound (White/Orange)", "Gaming", 4999, 7499, "4.6", 560, False, "", "gaming-headset.jpg",
     "Over-ear wired gaming headset in white and orange with surround sound, clear detachable-style microphone, comfortable cushioned ear cups and in-line volume control for PC and console gaming."),
    ("Smart Colour LED Bulb with App Control & 16 Million Colours", "Home & Living", 1999, 3299, "4.5", 300, False, "", "smart-led-bulb.jpg",
     "Wi-Fi smart LED bulb with 16 million colours, app control, timers and schedules. Set the mood for your bedroom or lounge and save energy - no hub required."),
    ("Ultrasonic Aroma Diffuser & Humidifier with LED Night Light", "Home & Living", 3299, 4999, "4.6", 470, True, "", "aroma-diffuser.jpg",
     "Wooden-finish ultrasonic aroma diffuser and humidifier with cool mist, soothing LED night light, auto shut-off and whisper-quiet operation. Add a few drops of essential oil for a relaxing fragrance."),
    ("Mini Rechargeable Desk Fan with 3 Speeds - USB Charging", "Home & Living", 1799, None, "4.4", 260, False, "", "mini-desk-fan.jpg",
     "Compact rechargeable desk fan with 3 speed settings, adjustable tilt and USB charging. Perfect for your study desk, kitchen, office and load-shedding hours."),
    ("Adjustable Aluminium Laptop Stand for Desk & Office", "Home & Living", 2799, 4299, "4.7", 610, False, "", "laptop-stand.jpg",
     "Sturdy aluminium laptop stand that raises your screen to a comfortable viewing height, improves posture and airflow, and keeps your desk neat at home or in the office."),
]

# Earlier placeholder catalogue (gradient tiles, no photos) - removed on re-seed.
LEGACY_NAMES = [
    "AirBeat Pro Wireless Earbuds", "SoundMax Over-Ear Headphones",
    "BoomBox Portable Bluetooth Speaker", "TurboCharge 65W Fast Charger",
    "PowerCore 20000mAh Power Bank", "ArmorShield Shockproof Phone Cover",
    "Braided Type-C Cable 2m", "FitWatch Ultra Smart Watch",
    "ActiveBand Fitness Tracker", "ProPlay Wireless Game Controller",
    "MechForce RGB Gaming Keyboard", "StrikeHead Gaming Headset",
    "GlowLamp Smart LED Bulb (Pack of 2)", "AromaMist Ultrasonic Humidifier",
    "Mini USB Rechargeable Fan", "ErgoStand Laptop Stand",
]

COLORS = [("#7c3aed", "#db2777"), ("#2563eb", "#06b6d4"), ("#059669", "#84cc16"),
          ("#dc2626", "#f97316"), ("#d97706", "#eab308"), ("#0891b2", "#22d3ee")]


class Command(BaseCommand):
    help = "Seed TechBazaar with categories and realistic sample products with photos (safe to re-run)."

    def handle(self, *args, **options):
        cats = {}
        for name, tagline, c1, c2 in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                name=name, defaults={"tagline": tagline, "color": c1, "color2": c2})
            cats[name] = cat
        removed, _ = Product.objects.filter(name__in=LEGACY_NAMES).delete()
        for i, (name, cat_name, price, old, rating, reviews, featured, badge, image, desc) in enumerate(PRODUCTS):
            c1, c2 = COLORS[i % len(COLORS)]
            Product.objects.update_or_create(
                image=f"store/img/products/{image}",
                defaults={
                    "name": name, "slug": slugify(name), "category": cats[cat_name],
                    "description": desc, "price": price, "old_price": old,
                    "rating": rating, "reviews_count": reviews, "featured": featured,
                    "badge": badge, "stock": 25, "color": c1, "color2": c2})
        Coupon.objects.update_or_create(
            code="WELCOME10", defaults={"percent_off": 10, "active": True, "min_subtotal": 0})
        # Clearly-labelled sample reviews so the reviews section is not empty.
        sample_reviews = [
            ("sample.ahmed", "wireless-earbuds.jpg", 5, "Sound quality zabardast hai",
             "Sample review: Bass is deep, battery easily lasts my full day, and delivery reached Lahore in two days. Highly recommended."),
            ("sample.fatima", "smart-watch.jpg", 5, "Display bohat bright hai",
             "Sample review: AMOLED display looks premium, Bluetooth calling is clear and the battery goes almost a week."),
            ("sample.ali", "fast-charger.jpg", 4, "Fast charging works",
             "Sample review: Charges my phone much faster than the normal charger. Cable quality also feels strong."),
        ]
        for username, image, rating, title, body in sample_reviews:
            user, _ = User.objects.get_or_create(username=username)
            if user.has_usable_password():
                user.set_unusable_password(); user.save()
            product = Product.objects.filter(image=f"store/img/products/{image}").first()
            if product:
                Review.objects.update_or_create(
                    product=product, user=user,
                    defaults={"rating": rating, "title": title, "body": body, "is_sample": True})
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Category.objects.count()} categories and {Product.objects.count()} products "
            f"(removed {removed} legacy placeholder rows)."))
