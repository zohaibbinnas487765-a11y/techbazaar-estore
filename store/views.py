import calendar
import json
import uuid
from datetime import datetime, timedelta
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, F, Sum
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import (CheckoutForm, ContactForm, CouponForm, NewsletterForm,
                    ReviewForm, SignUpForm, TrackOrderForm)
from .models import (Category, ContactMessage, NewsletterSubscriber, Order,
                     OrderItem, Product, Review, WishlistItem)

MAX_QTY_PER_PRODUCT = 10


def _safe_next(request, default="home"):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if nxt and url_has_allowed_host_and_scheme(
            nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return reverse(default)



def _sale_ends_at(now=None):
    """Rolling sale deadline: end of the current month, never in the past."""
    now = now or timezone.localtime()
    last_day = calendar.monthrange(now.year, now.month)[1]
    end = now.replace(day=last_day, hour=23, minute=59, second=59, microsecond=0)
    if end <= now:  # final second of the month: roll to next month
        nxt = (now.replace(day=1) + timedelta(days=32)).replace(day=1)
        last_day = calendar.monthrange(nxt.year, nxt.month)[1]
        end = nxt.replace(day=last_day, hour=23, minute=59, second=59, microsecond=0)
    return end

def home(request):
    categories = Category.objects.all()
    featured = Product.objects.filter(featured=True).select_related("category")[:8]
    sale_products = Product.objects.filter(old_price__isnull=False, old_price__gt=F("price")).select_related("category")[:8]
    new_products = Product.objects.select_related("category").order_by("-created_at")[:4]
    base = request.build_absolute_uri("/")
    structured_data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "name": "TechBazaar", "url": base,
             "description": "Online tech store in Pakistan with Cash on Delivery."},
            {"@type": "WebSite", "name": "TechBazaar", "url": base,
             "potentialAction": {"@type": "SearchAction",
                                 "target": base + "products/?q={search_term_string}",
                                 "query-input": "required name=search_term_string"}},
        ],
    }
    recent_ids = request.session.get("recently_viewed", [])
    recent = list(Product.objects.filter(id__in=recent_ids).select_related("category"))
    recent.sort(key=lambda p: recent_ids.index(p.id))
    sale_ends = _sale_ends_at()
    remaining = max(1, int((sale_ends - timezone.localtime()).total_seconds()))
    return render(request, "store/home.html", {
        "sale_ends_at": sale_ends.isoformat(),
        "sale_days": remaining // 86400,
        "sale_hours": remaining % 86400 // 3600,
        "sale_minutes": remaining % 3600 // 60,
        "sale_seconds": remaining % 60,
        "categories": categories, "featured": featured, "recently_viewed": recent,
        "sale_products": sale_products, "new_products": new_products,
        "structured_data_json": json.dumps(structured_data),
    })


def product_list(request):
    products = Product.objects.select_related("category").all()
    categories = Category.objects.all()
    category_slug = request.GET.get("category", "")
    query = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "featured")
    sale_only = request.GET.get("sale") == "1"
    active_category = None
    if category_slug:
        active_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=active_category)
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(category__name__icontains=query))
    if sale_only:
        products = products.filter(old_price__isnull=False, old_price__gt=F("price"))
    sort_map = {"price_low": "price", "price_high": "-price", "name": "name",
                "rating": "-rating", "discount": "price"}
    if sort == "discount":
        products = sorted(products, key=lambda p: p.discount_percent, reverse=True)
    elif sort in sort_map:
        products = products.order_by(sort_map[sort])

    if sale_only:
        seo_title = "Sale & Offers — Up to 44% OFF | TechBazaar Pakistan"
        seo_description = ("TechBazaar Mega Sale: earbuds, smart watches, gaming gear and more "
                           "at discounted prices in Pakistan. Cash on Delivery, free delivery over Rs 5,000.")
    elif active_category:
        seo_title = f"Buy {active_category.name} Online in Pakistan | TechBazaar"
        seo_description = (f"Shop {active_category.name.lower()} at TechBazaar Pakistan — "
                           f"{active_category.tagline}. Best prices in PKR, sale offers, "
                           "Cash on Delivery and free delivery over Rs 5,000.")
    elif query:
        seo_title = f'"{query}" — Search Results | TechBazaar'
        seo_description = f'Products matching "{query}" at TechBazaar Pakistan. Cash on Delivery available.'
    else:
        seo_title = "Shop All Products — Tech Store Pakistan | TechBazaar"
        seo_description = ("Shop earbuds, smart watches, chargers, gaming gear and home essentials "
                           "at TechBazaar Pakistan. Honest PKR prices, sale offers, Cash on Delivery.")

    return render(request, "store/product_list.html", {
        "products": products, "categories": categories, "active_category": active_category,
        "query": query, "sort": sort, "sale_only": sale_only,
        "seo_title": seo_title, "seo_description": seo_description,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug)
    related = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
    # Recently viewed (session-based, most recent first, max 8)
    recent_ids = [i for i in request.session.get("recently_viewed", []) if i != product.id]
    recent_products = list(Product.objects.filter(id__in=recent_ids[:4]).select_related("category"))
    recent_products.sort(key=lambda p: recent_ids.index(p.id))
    request.session["recently_viewed"] = [product.id] + recent_ids[:7]
    request.session.modified = True
    reviews = product.reviews.select_related("user").all()
    user_review = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
    structured_data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.name,
        "description": product.description,
        "category": product.category.name,
        "image": request.build_absolute_uri(static(product.image)) if product.image else "",
        "aggregateRating": {"@type": "AggregateRating",
                            "ratingValue": str(product.rating),
                            "reviewCount": product.reviews_count},
        "offers": {
            "@type": "Offer",
            "url": request.build_absolute_uri(product.get_absolute_url()),
            "priceCurrency": "PKR",
            "price": str(product.price),
            "availability": ("https://schema.org/InStock" if product.stock > 0
                             else "https://schema.org/OutOfStock"),
        },
    }
    return render(request, "store/product_detail.html", {
        "product": product, "related": related, "reviews": reviews,
        "review_form": ReviewForm(), "user_review": user_review,
        "recently_viewed": recent_products,
        "structured_data_json": json.dumps(structured_data),
        "max_quantity": min(product.stock, MAX_QTY_PER_PRODUCT),
    })


def _quantity_error(request, product, quantity):
    limit = min(product.stock, MAX_QTY_PER_PRODUCT)
    if quantity < 1:
        return "Quantity must be at least 1."
    if quantity > limit:
        return (f"Only {limit} x {product.name} can be ordered "
                f"({product.stock} in stock, max {MAX_QTY_PER_PRODUCT} per order).")
    return None


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product.stock < 1:
        messages.error(request, f"{product.name} is out of stock.")
        return redirect(product.get_absolute_url())
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        messages.error(request, "Please enter a valid quantity (a whole number).")
        return redirect(product.get_absolute_url())
    current = Cart(request).cart.get(str(product.id), 0)
    error = _quantity_error(request, product, current + quantity)
    if error:
        messages.error(request, error)
        return redirect(product.get_absolute_url())
    Cart(request).add(product, quantity)
    messages.success(request, f"{product.name} added to cart.")
    if request.POST.get("buy_now"):
        return redirect("checkout")
    return redirect("cart_detail")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html", {"cart": cart, "items": cart.items()})


@require_POST
def cart_update(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        messages.error(request, "Please enter a valid quantity (a whole number).")
        return redirect("cart_detail")
    if quantity < 0:
        messages.error(request, "Quantity cannot be negative.")
        return redirect("cart_detail")
    if quantity > 0:
        error = _quantity_error(request, product, quantity)
        if error:
            messages.error(request, error)
            return redirect("cart_detail")
    Cart(request).set_quantity(product, quantity)
    messages.success(request, "Cart updated.")
    return redirect("cart_detail")


@require_POST
def cart_remove(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    Cart(request).remove(product)
    messages.success(request, f"{product.name} removed from cart.")
    return redirect("cart_detail")


def checkout(request):
    # Login is mandatory to place an order (no guest checkout).
    if not request.user.is_authenticated:
        messages.info(request, "Please login or create an account to place your order.")
        return redirect(f"{reverse('login')}?next={quote(reverse('checkout'))}")
    cart = Cart(request)
    items = cart.items()
    if not items:
        messages.info(request, "Your cart is empty. Add some products first.")
        return redirect("product_list")
    initial = {"full_name": request.user.get_full_name() or "",
               "email": request.user.email}
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST":
        # Re-check stock before accepting the order.
        for item in items:
            fresh = Product.objects.get(id=item["product"].id)
            if item["quantity"] > fresh.stock:
                messages.error(
                    request,
                    f"Sorry, only {fresh.stock} x {fresh.name} left in stock. "
                    "Please update your cart quantity.")
                return redirect("cart_detail")
        if form.is_valid():
            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    order_number="TB-" + uuid.uuid4().hex[:8].upper(),
                    full_name=form.cleaned_data["full_name"], phone=form.cleaned_data["phone"],
                    email=form.cleaned_data["email"], address=form.cleaned_data["address"],
                    city=form.cleaned_data["city"], payment_method=form.cleaned_data["payment_method"],
                    subtotal=cart.subtotal(), delivery_fee=cart.delivery_fee(), total=cart.grand_total(),
                    coupon_code=cart.coupon.code if cart.coupon else "",
                    discount_amount=cart.discount_amount(),
                )
                for item in items:
                    OrderItem.objects.create(order=order, product=item["product"],
                                             product_name=item["product"].name,
                                             unit_price=item["product"].price, quantity=item["quantity"])
                    Product.objects.filter(id=item["product"].id).update(
                        stock=F("stock") - item["quantity"])
            cart.clear()
            messages.success(request, "Order placed successfully. Shukriya!")
            return redirect("order_confirmation", order_number=order.order_number)
        messages.error(request, "Please fix the errors below — your order was not placed.")
    return render(request, "store/checkout.html", {"form": form, "cart": cart, "items": items})


@login_required
def order_confirmation(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"), order_number=order_number, user=request.user)
    return render(request, "store/order_confirmation.html", {"order": order})


def signup(request):
    if request.user.is_authenticated:
        return redirect(_safe_next(request))
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Account created. Welcome to TechBazaar!")
        return redirect(_safe_next(request))
    if request.method == "POST":
        messages.error(request, "Please fix the errors below — your account was not created.")
    return render(request, "registration/signup.html",
                  {"form": form, "next": request.POST.get("next") or request.GET.get("next", "")})


@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "store/my_orders.html", {"orders": orders})


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Disallow: /cart/",
        "Disallow: /checkout/",
        "Disallow: /my-orders/",
        "Disallow: /order/",
        "",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


# ---------------- Wishlist ----------------

@login_required
def wishlist(request):
    items = (WishlistItem.objects.filter(user=request.user)
             .select_related("product", "product__category"))
    return render(request, "store/wishlist.html", {"items": items})


@require_POST
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if not request.user.is_authenticated:
        messages.info(request, "Please login or create an account to use your wishlist.")
        return redirect(f"{reverse('login')}?next={quote(product.get_absolute_url())}")
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, f"{product.name} added to your wishlist.")
    else:
        item.delete()
        messages.success(request, f"{product.name} removed from your wishlist.")
    return redirect(request.POST.get("next") or product.get_absolute_url())


@login_required
@require_POST
def wishlist_move_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product.stock < 1:
        messages.error(request, f"{product.name} is out of stock.")
        return redirect("wishlist")
    Cart(request).add(product, 1)
    WishlistItem.objects.filter(user=request.user, product=product).delete()
    messages.success(request, f"{product.name} moved to your cart.")
    return redirect("cart_detail")


# ---------------- Reviews ----------------

@login_required
@require_POST
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug)
    form = ReviewForm(request.POST)
    if not form.is_valid():
        for errors in form.errors.values():
            for e in errors:
                messages.error(request, e)
        return redirect(product.get_absolute_url() + "#reviews")
    Review.objects.update_or_create(
        product=product, user=request.user,
        defaults={"rating": form.cleaned_data["rating"],
                  "title": form.cleaned_data["title"],
                  "body": form.cleaned_data["body"], "is_sample": False})
    _refresh_product_rating(product)
    messages.success(request, "Shukriya! Your review has been saved.")
    return redirect(product.get_absolute_url() + "#reviews")


def _refresh_product_rating(product):
    """Average rating = seeded base rating blended with real written reviews."""
    from decimal import Decimal
    reviews = list(product.reviews.all())
    if not reviews:
        return
    base_count = max(product.reviews_count - len([r for r in reviews if not r.is_sample]), 0)
    total = Decimal(product.rating) * base_count + sum(r.rating for r in reviews)
    count = base_count + len(reviews)
    if count:
        product.rating = (total / count).quantize(Decimal("0.1"))
        product.reviews_count = count
        product.save(update_fields=["rating", "reviews_count"])


# ---------------- Coupon ----------------

@require_POST
def apply_coupon(request):
    cart = Cart(request)
    form = CouponForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please enter a coupon code.")
    else:
        ok, msg = cart.apply_coupon(form.cleaned_data["code"])
        (messages.success if ok else messages.error)(request, msg)
    nxt = request.POST.get("next")
    return redirect(nxt if nxt in ("/cart/", "/checkout/") else "cart_detail")


@require_POST
def remove_coupon(request):
    Cart(request).remove_coupon()
    messages.success(request, "Coupon removed.")
    nxt = request.POST.get("next")
    return redirect(nxt if nxt in ("/cart/", "/checkout/") else "cart_detail")


# ---------------- Order tracking ----------------

def track_order(request):
    form = TrackOrderForm(request.POST or None)
    order = None
    if request.method == "POST":
        if form.is_valid():
            order = (Order.objects.filter(
                order_number=form.cleaned_data["order_number"],
                phone=form.cleaned_data["phone"]).prefetch_related("items").first())
            if order is None:
                messages.error(
                    request,
                    "No order found with that order number and mobile number. "
                    "Please check both and try again.")
        else:
            messages.error(request, "Please fix the errors below.")
    return render(request, "store/track_order.html", {"form": form, "order": order})


# ---------------- Contact & newsletter ----------------

def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            ContactMessage.objects.create(**form.cleaned_data)
            messages.success(request, "Shukriya! Your message has been sent. "
                                      "We usually reply within 1 working day.")
            return redirect("contact")
        messages.error(request, "Please fix the errors below — your message was not sent.")
    return render(request, "store/contact.html", {"form": form})


@require_POST
def newsletter_signup(request):
    form = NewsletterForm(request.POST)
    nxt = request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        nxt = "/"
    if not form.is_valid():
        messages.error(request, "Please enter a valid email address for sale alerts.")
        return redirect(nxt)
    _, created = NewsletterSubscriber.objects.get_or_create(email=form.cleaned_data["email"])
    if created:
        messages.success(request, "Subscribed! Sale alerts will be sent to your email.")
    else:
        messages.info(request, "You are already subscribed for sale alerts.")
    return redirect(nxt)


# ---------------- Info pages ----------------

def _info_page(request, slug):
    pages = {
        "about": ("About Us", "store/info_about.html",
                  "About TechBazaar — a Pakistani online tech store with honest prices, "
                  "Cash on Delivery and free delivery over Rs 5,000."),
        "faq": ("Frequently Asked Questions", "store/info_faq.html",
                "TechBazaar FAQs: ordering, login, Cash on Delivery, delivery charges, "
                "returns and order tracking."),
        "shipping-returns": ("Shipping & Returns", "store/info_shipping.html",
                             "TechBazaar shipping and returns policy: delivery charges, "
                             "timelines, easy returns and refunds in Pakistan."),
        "privacy": ("Privacy Policy", "store/info_privacy.html",
                    "TechBazaar privacy policy: what information we collect, why, and your rights."),
        "terms": ("Terms & Conditions", "store/info_terms.html",
                  "TechBazaar terms and conditions for ordering, payment, delivery and returns."),
    }
    title, template, description = pages[slug]
    return render(request, template, {"page_title": title, "seo_description": description})


def about(request):
    return _info_page(request, "about")


def faq(request):
    return _info_page(request, "faq")


def shipping_returns(request):
    return _info_page(request, "shipping-returns")


def privacy(request):
    return _info_page(request, "privacy")


def terms(request):
    return _info_page(request, "terms")


# ---------------- Owner dashboard (database overview, staff only) ----------------

def owner_dashboard(request):
    """Live database overview for the store owner: accounts, orders, sales.

    Staff-only: anonymous visitors are sent to login, logged-in non-staff
    customers get 403. Every number below is a real database query.
    """
    if not request.user.is_authenticated:
        return redirect(f"{reverse('login')}?next={reverse('owner_dashboard')}")
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "This page is for the store owner only. "
            "Please log in with the owner (staff) account.")
    User = get_user_model()
    total_sales = (Order.objects.exclude(status="cancelled")
                   .aggregate(total=Sum("total"))["total"] or 0)
    stats = [
        ("Registered Accounts", User.objects.count(), "accounts"),
        ("Total Orders", Order.objects.count(), "orders"),
        ("Total Sales", f"Rs {total_sales:,}", "sales"),
        ("Products", Product.objects.count(), "products"),
        ("Categories", Category.objects.count(), "categories"),
        ("Reviews", Review.objects.count(), "reviews"),
        ("Wishlist Items", WishlistItem.objects.count(), "wishlist"),
        ("Contact Messages", ContactMessage.objects.count(), "contact"),
        ("Newsletter Subscribers", NewsletterSubscriber.objects.count(), "newsletter"),
    ]
    return render(request, "store/owner_dashboard.html", {
        "stats": stats,
        "total_sales": total_sales,
        "recent_users": User.objects.order_by("-date_joined")[:5],
        "recent_orders": Order.objects.select_related("user")[:5],
        "low_stock": Product.objects.filter(stock__lte=5).order_by("stock", "name")[:10],
        "seo_title": "Owner Dashboard — TechBazaar",
        "seo_description": "TechBazaar owner dashboard: live database counts for accounts, orders and sales.",
    })


def handler404(request, exception=None):
    return render(request, "404.html", status=404)
