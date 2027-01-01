from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import (Category, ContactMessage, Coupon, NewsletterSubscriber,
                     Order, Product, Review, WishlistItem)


class StoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.audio = Category.objects.create(name="Audio", tagline="Sound")
        cls.gaming = Category.objects.create(name="Gaming", tagline="Play")
        cls.earbuds = Product.objects.create(
            category=cls.audio, name="Wireless Earbuds with Charging Case - Bluetooth 5.3, Deep Bass & 36-Hour Playtime", description="Great earbuds",
            price=4499, old_price=7999, stock=25, featured=True, image="store/img/products/wireless-earbuds.jpg")
        cls.controller = Product.objects.create(
            category=cls.gaming, name="Game Controller for PC & Android with Dual Vibration", description="Controller",
            price=5999, old_price=8999, stock=25, image="store/img/products/game-controller.jpg")
        cls.cable = Product.objects.create(
            category=cls.audio, name="Braided USB-C Fast-Charging Cable 100W (2 Metre)", description="Cable",
            price=749, stock=25, image="store/img/products/usb-c-cable.jpg")
        cls.user = User.objects.create_user(
            username="customer1", email="customer1@example.com", password="StrongPass123!")
        Coupon.objects.create(code="WELCOME10", percent_off=10, active=True)

    def login(self):
        self.client.force_login(self.user)

    def checkout_data(self, **over):
        data = {"full_name": "Zohaib Bin Naseer", "phone": "0300-1234567",
                "email": "zohaib@example.com", "address": "House 1, Street 2, Model Town",
                "city": "Lahore", "payment_method": "Cash on Delivery"}
        data.update(over)
        return data

    def test_home_loads_with_sale_and_categories(self):
        r = self.client.get(reverse("home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "MEGA SALE")
        self.assertContains(r, "Sale & Offers")
        self.assertContains(r, "Audio")
        self.assertContains(r, "44% OFF")
        self.assertContains(r, "store/img/products/wireless-earbuds.jpg")

    def test_category_filter(self):
        r = self.client.get(reverse("product_list") + "?category=gaming")
        self.assertContains(r, "Game Controller for PC")
        self.assertNotContains(r, "Wireless Earbuds with Charging Case")

    def test_search(self):
        r = self.client.get(reverse("product_list") + "?q=earbuds")
        self.assertContains(r, "Wireless Earbuds with Charging Case")
        self.assertNotContains(r, "Game Controller for PC")

    def test_sale_only_and_sorting(self):
        r = self.client.get(reverse("product_list") + "?sale=1&sort=price_low")
        content = r.content.decode()
        self.assertNotIn("Braided USB-C Fast-Charging Cable", content)
        self.assertLess(content.index("Wireless Earbuds"), content.index("Game Controller"))

    def test_product_detail_discount_math(self):
        self.assertEqual(self.earbuds.discount_percent, 44)
        self.assertEqual(self.earbuds.saving, Decimal("3500"))
        r = self.client.get(self.earbuds.get_absolute_url())
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Rs 4499")
        self.assertContains(r, "Rs 7999")
        self.assertContains(r, "wireless-earbuds.jpg")

    def test_cart_add_update_remove_and_totals(self):
        self.client.post(reverse("cart_add", args=[self.earbuds.id]), {"quantity": 1})
        r = self.client.get(reverse("cart_detail"))
        # 4499 subtotal + 250 delivery (below 5000 threshold)
        self.assertContains(r, "Rs 4749")
        self.assertContains(r, "Rs 3500")
        self.client.post(reverse("cart_update", args=[self.earbuds.id]), {"quantity": 2})
        r = self.client.get(reverse("cart_detail"))
        # 8998 subtotal, free delivery
        self.assertContains(r, "Rs 8998")
        self.assertContains(r, "FREE")
        self.client.post(reverse("cart_remove", args=[self.earbuds.id]))
        r = self.client.get(reverse("cart_detail"))
        self.assertContains(r, "Your cart is empty")

    def test_checkout_creates_order_with_correct_total(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.controller.id]), {"quantity": 1})
        r = self.client.post(reverse("checkout"), {
            "full_name": "Zohaib Bin Naseer", "phone": "03001234567",
            "email": "zohaib@example.com", "address": "House 1, Street 2, Model Town",
            "city": "Lahore", "payment_method": "Cash on Delivery"})
        order = Order.objects.get()
        self.assertRedirects(r, reverse("order_confirmation", args=[order.order_number]))
        self.assertEqual(order.subtotal, Decimal("5999"))
        self.assertEqual(order.delivery_fee, Decimal("0"))
        self.assertEqual(order.total, Decimal("5999"))
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.phone, "0300-1234567")
        self.assertEqual(Product.objects.get(id=self.controller.id).stock, 24)
        r = self.client.get(reverse("order_confirmation", args=[order.order_number]))
        self.assertContains(r, order.order_number)

    def test_checkout_validation_rejects_bad_phone(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.cable.id]))
        r = self.client.post(reverse("checkout"), {
            "full_name": "Zohaib", "phone": "12345", "address": "Some address",
            "city": "Lahore", "payment_method": "Cash on Delivery"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "valid Pakistani mobile")
        self.assertEqual(Order.objects.count(), 0)

    def test_delivery_fee_below_threshold(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.cable.id]), {"quantity": 2})
        self.client.post(reverse("checkout"), {
            "full_name": "Ali Raza", "phone": "03219876543",
            "address": "Flat 4, DHA", "city": "Karachi",
            "payment_method": "Cash on Delivery"})
        order = Order.objects.get()
        self.assertEqual(order.subtotal, Decimal("1498"))
        self.assertEqual(order.delivery_fee, Decimal("250"))
        self.assertEqual(order.total, Decimal("1748"))

    def test_signup_login_and_order_history(self):
        r = self.client.post(reverse("signup"), {
            "username": "zohaibtest", "email": "z@example.com",
            "password1": "StrongPass123!", "password2": "StrongPass123!"})
        self.assertRedirects(r, reverse("home"))
        self.assertTrue(User.objects.filter(username="zohaibtest").exists())
        self.client.post(reverse("cart_add", args=[self.earbuds.id]))
        self.client.post(reverse("checkout"), {
            "full_name": "Zohaib Bin Naseer", "phone": "03001234567",
            "address": "House 1, Model Town", "city": "Lahore",
            "payment_method": "Cash on Delivery"})
        r = self.client.get(reverse("my_orders"))
        self.assertContains(r, "Wireless Earbuds with Charging Case")
        self.client.logout()
        r = self.client.post(reverse("login"), {"username": "zohaibtest", "password": "StrongPass123!"})
        self.assertEqual(r.status_code, 302)
        r = self.client.get(reverse("my_orders"))
        self.assertEqual(r.status_code, 200)

    def test_empty_cart_checkout_redirects(self):
        self.login()
        r = self.client.get(reverse("checkout"))
        self.assertRedirects(r, reverse("product_list"))

    # ---- Login lazmi (mandatory) ----
    def test_guest_checkout_redirects_to_login_with_message(self):
        self.client.post(reverse("cart_add", args=[self.earbuds.id]))
        r = self.client.get(reverse("checkout"))
        self.assertRedirects(r, reverse("login") + "?next=/checkout/")
        r = self.client.get(reverse("checkout"), follow=True)
        self.assertContains(r, "Please login or create an account to place your order")

    def test_guest_cannot_place_order_by_post(self):
        self.client.post(reverse("cart_add", args=[self.earbuds.id]))
        r = self.client.post(reverse("checkout"), self.checkout_data())
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r.url)
        self.assertEqual(Order.objects.count(), 0)

    def test_login_returns_to_checkout_via_next(self):
        self.client.post(reverse("cart_add", args=[self.earbuds.id]))
        r = self.client.post(reverse("login") + "?next=/checkout/",
                             {"username": "customer1", "password": "StrongPass123!",
                              "next": "/checkout/"})
        self.assertRedirects(r, "/checkout/")
        r = self.client.get(reverse("checkout"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Place Order")

    def test_signup_returns_to_checkout_via_next(self):
        r = self.client.post(reverse("signup") + "?next=/checkout/", {
            "username": "newbuyer", "email": "new@example.com",
            "password1": "StrongPass123!", "password2": "StrongPass123!",
            "next": "/checkout/"})
        self.assertRedirects(r, "/checkout/", fetch_redirect_response=False)

    # ---- Validation ----
    def test_checkout_validation_address_city_email(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.cable.id]))
        r = self.client.post(reverse("checkout"), self.checkout_data(
            address="Short", city="L1", email="not-an-email", phone="+92 300 1234567"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "complete address")
        self.assertContains(r, "valid city")
        self.assertContains(r, "valid email")
        self.assertContains(r, "Short")  # entered data preserved
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_accepts_plus92_phone(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.cable.id]))
        self.client.post(reverse("checkout"), self.checkout_data(phone="+92 321 9876543"))
        self.assertEqual(Order.objects.get().phone, "0321-9876543")

    def test_signup_validation_duplicate_and_mismatch(self):
        r = self.client.post(reverse("signup"), {
            "username": "customer1", "email": "customer1@example.com",
            "password1": "StrongPass123!", "password2": "Different123!"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "already taken")
        self.assertContains(r, "already exists")
        self.assertEqual(User.objects.filter(username="customer1").count(), 1)

    def test_login_wrong_password_error(self):
        r = self.client.post(reverse("login"),
                             {"username": "customer1", "password": "WrongPass123!"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "incorrect")

    def test_quantity_above_stock_rejected(self):
        self.earbuds.stock = 3
        self.earbuds.save()
        r = self.client.post(reverse("cart_add", args=[self.earbuds.id]),
                             {"quantity": 5}, follow=True)
        self.assertContains(r, "Only 3")
        r = self.client.get(reverse("cart_detail"))
        self.assertContains(r, "Your cart is empty")

    # ---- SEO ----
    def test_robots_and_sitemap(self):
        r = self.client.get("/robots.txt")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Sitemap:")
        self.assertContains(r, "Disallow: /checkout/")
        r = self.client.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, self.earbuds.get_absolute_url())
        self.assertContains(r, "/about/")
        self.assertContains(r, "category=audio")

    def test_seo_meta_og_canonical_and_jsonld(self):
        r = self.client.get(reverse("home"))
        self.assertContains(r, 'rel="canonical"')
        self.assertContains(r, 'property="og:title"')
        self.assertContains(r, "application/ld+json")
        self.assertContains(r, '"@type": "WebSite"')
        r = self.client.get(self.earbuds.get_absolute_url())
        self.assertContains(r, '"@type": "Product"')
        self.assertContains(r, '"priceCurrency": "PKR"')
        self.assertContains(r, "InStock")
        r = self.client.get(reverse("product_list") + "?category=audio")
        self.assertContains(r, "Buy Audio Online in Pakistan")
        r = self.client.get(reverse("product_list") + "?sale=1")
        self.assertContains(r, "Sale &amp; Offers")

    # ---- Wishlist / reviews / coupon ----
    def test_wishlist_add_remove_move_to_cart(self):
        self.login()
        self.client.post(reverse("wishlist_toggle", args=[self.earbuds.id]))
        self.assertEqual(WishlistItem.objects.count(), 1)
        r = self.client.get(reverse("wishlist"))
        self.assertContains(r, "Wireless Earbuds")
        self.client.post(reverse("wishlist_move_to_cart", args=[self.earbuds.id]))
        self.assertEqual(WishlistItem.objects.count(), 0)
        r = self.client.get(reverse("cart_detail"))
        self.assertContains(r, "Wireless Earbuds")

    def test_guest_wishlist_redirects_to_login(self):
        r = self.client.post(reverse("wishlist_toggle", args=[self.earbuds.id]))
        self.assertIn("/accounts/login/", r.url)
        self.assertEqual(WishlistItem.objects.count(), 0)

    def test_review_saved_and_rating_updates(self):
        self.login()
        r = self.client.post(reverse("add_review", args=[self.cable.slug]),
                             {"rating": 5, "title": "Strong cable",
                              "body": "Braided cable feels premium and charges fast."})
        self.assertEqual(Review.objects.count(), 1)
        r = self.client.get(self.cable.get_absolute_url())
        self.assertContains(r, "Strong cable")
        self.assertContains(r, "Customer Reviews")

    def test_review_validation_and_login_required(self):
        r = self.client.post(reverse("add_review", args=[self.cable.slug]),
                             {"rating": 5, "title": "x", "body": "short"})
        self.assertIn("/accounts/login/", r.url)
        self.login()
        self.client.post(reverse("add_review", args=[self.cable.slug]),
                         {"rating": 5, "title": "x", "body": "short"}, follow=True)
        self.assertEqual(Review.objects.count(), 0)

    def test_coupon_applies_and_totals_recalculate(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.controller.id]))  # Rs 5999
        r = self.client.post(reverse("apply_coupon"), {"code": "welcome10", "next": "/cart/"},
                             follow=True)
        self.assertContains(r, "WELCOME10")
        self.assertContains(r, "Rs 600")  # 10% of 5999 = 600 rounded
        self.assertContains(r, "Rs 5399")  # 5999 - 600, free delivery
        self.client.post(reverse("checkout"), self.checkout_data())
        order = Order.objects.get()
        self.assertEqual(order.coupon_code, "WELCOME10")
        self.assertEqual(order.discount_amount, Decimal("600"))
        self.assertEqual(order.total, Decimal("5399"))

    def test_invalid_coupon_rejected(self):
        self.client.post(reverse("cart_add", args=[self.controller.id]))
        r = self.client.post(reverse("apply_coupon"), {"code": "FAKE50", "next": "/cart/"},
                             follow=True)
        self.assertContains(r, "not valid")
        self.assertContains(r, "Rs 5999")

    # ---- Tracking / contact / newsletter / info / 404 ----
    def test_order_tracking_correct_and_wrong(self):
        self.login()
        self.client.post(reverse("cart_add", args=[self.cable.id]))
        self.client.post(reverse("checkout"), self.checkout_data())
        order = Order.objects.get()
        self.client.logout()
        r = self.client.post(reverse("track_order"),
                             {"order_number": order.order_number.lower(),
                              "phone": "+92 300 1234567"})
        self.assertContains(r, "Order Placed")
        self.assertContains(r, order.order_number)
        r = self.client.post(reverse("track_order"),
                             {"order_number": order.order_number, "phone": "0321-0000000"})
        self.assertContains(r, "No order found")

    def test_contact_form_saves_and_validates(self):
        r = self.client.post(reverse("contact"), {
            "name": "Ali Raza", "email": "ali@example.com",
            "subject": "Delivery question", "message": "When will my order arrive?"})
        self.assertRedirects(r, reverse("contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)
        r = self.client.post(reverse("contact"), {
            "name": "Al", "email": "bad", "subject": "x", "message": "short"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_newsletter_signup_duplicate_invalid(self):
        r = self.client.post(reverse("newsletter_signup"),
                             {"email": "Fan@Example.com", "next": "/"}, follow=True)
        self.assertContains(r, "Subscribed")
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)
        r = self.client.post(reverse("newsletter_signup"),
                             {"email": "fan@example.com", "next": "/"}, follow=True)
        self.assertContains(r, "already subscribed")
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)
        r = self.client.post(reverse("newsletter_signup"),
                             {"email": "not-email", "next": "/"}, follow=True)
        self.assertContains(r, "valid email")
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)

    def test_info_pages_and_404(self):
        for name in ["about", "faq", "shipping_returns", "privacy", "terms", "contact"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
        r = self.client.get("/definitely-not-a-page/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "Page Not Found", status_code=404)

    def test_search_no_results_suggestions_and_recently_viewed(self):
        r = self.client.get(reverse("product_list") + "?q=zzzznope")
        self.assertContains(r, "No products found")
        self.assertContains(r, "smart watch")
        self.client.get(self.earbuds.get_absolute_url())
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Recently Viewed")

    def test_stock_status_labels(self):
        self.cable.stock = 3
        self.cable.save()
        r = self.client.get(self.cable.get_absolute_url())
        self.assertContains(r, "Only 3 left")
        self.cable.stock = 0
        self.cable.save()
        r = self.client.get(self.cable.get_absolute_url())
        self.assertContains(r, "Out of Stock")


class OwnerDashboardTests(TestCase):
    """Staff-only database overview: access control + real DB counts."""

    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Audio", tagline="Sound")
        cls.product = Product.objects.create(
            category=cls.cat, name="Wireless Earbuds", description="Great",
            price=4499, old_price=7999, stock=3,
            image="store/img/products/wireless-earbuds.jpg")
        cls.owner = User.objects.create_user(
            username="owner", email="owner@example.com",
            password="owner-pass-123", is_staff=True, is_superuser=True)
        cls.customer = User.objects.create_user(
            username="buyer1", email="buyer1@example.com", password="buyer-pass-123")
        cls.order = Order.objects.create(
            user=cls.customer, order_number="TB-TEST0001",
            full_name="Buyer One", phone="0300-1234567",
            address="House 1, Model Town", city="Lahore",
            subtotal=4499, delivery_fee=250, total=4749, status="pending")
        Order.objects.create(
            user=cls.customer, order_number="TB-TEST0002",
            full_name="Buyer One", phone="0300-1234567",
            address="House 1, Model Town", city="Lahore",
            subtotal=1000, delivery_fee=250, total=1250, status="cancelled")
        WishlistItem.objects.create(user=cls.customer, product=cls.product)
        Review.objects.create(product=cls.product, user=cls.customer,
                              rating=5, title="Great", body="Loved it")
        ContactMessage.objects.create(name="Ali", email="ali@example.com",
                                      subject="Question", message="Delivery time?")
        NewsletterSubscriber.objects.create(email="fan@example.com")

    def test_anonymous_redirected_to_login(self):
        r = self.client.get(reverse("owner_dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r.url)
        self.assertIn("next=/owner-dashboard/", r.url)

    def test_non_staff_customer_blocked(self):
        self.client.force_login(self.customer)
        r = self.client.get(reverse("owner_dashboard"))
        self.assertEqual(r.status_code, 403)
        # Dashboard link must not be shown to customers either.
        r = self.client.get(reverse("home"))
        self.assertNotContains(r, "Owner Dashboard")

    def test_staff_sees_real_database_counts(self):
        self.client.force_login(self.owner)
        r = self.client.get(reverse("owner_dashboard"))
        self.assertEqual(r.status_code, 200)
        # 2 accounts (owner + buyer1), 2 orders, sales excludes cancelled.
        self.assertContains(r, "Registered Accounts")
        self.assertContains(r, "Rs 4,749")
        self.assertNotContains(r, "Rs 5,999")
        # Recent users / orders / low stock come from the DB.
        self.assertContains(r, "buyer1")
        self.assertContains(r, "buyer1@example.com")
        self.assertContains(r, "TB-TEST0001")
        self.assertContains(r, "Wireless Earbuds")
        self.assertContains(r, "Only 3 left")
        # Stat values in context match live queries.
        stats = dict((label, value) for label, value, _ in r.context["stats"])
        self.assertEqual(stats["Registered Accounts"], User.objects.count())
        self.assertEqual(stats["Total Orders"], Order.objects.count())
        self.assertEqual(stats["Products"], Product.objects.count())
        self.assertEqual(stats["Categories"], Category.objects.count())
        self.assertEqual(stats["Reviews"], Review.objects.count())
        self.assertEqual(stats["Wishlist Items"], WishlistItem.objects.count())
        self.assertEqual(stats["Contact Messages"], ContactMessage.objects.count())
        self.assertEqual(stats["Newsletter Subscribers"],
                         NewsletterSubscriber.objects.count())

    def test_staff_sees_dashboard_link_in_header(self):
        self.client.force_login(self.owner)
        r = self.client.get(reverse("home"))
        self.assertContains(r, "Owner Dashboard")
        self.assertContains(r, "/owner-dashboard/")
