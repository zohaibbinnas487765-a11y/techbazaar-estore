from decimal import Decimal
from django.conf import settings
from .models import Coupon, Product


class Cart:
    """Session-based cart. Prices always read fresh from DB so totals are correct."""
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get("cart")
        if cart is None:
            cart = self.session["cart"] = {}
        self.cart = cart

    def save(self):
        self.session["cart"] = self.cart
        self.session.modified = True

    def add(self, product, quantity=1):
        pid = str(product.id)
        qty = self.cart.get(pid, 0) + quantity
        self.cart[pid] = max(1, min(qty, product.stock or 1, 10))
        self.save()

    def set_quantity(self, product, quantity):
        pid = str(product.id)
        if quantity <= 0:
            self.remove(product)
        else:
            self.cart[pid] = min(quantity, product.stock or 1, 10)
            self.save()

    def remove(self, product):
        self.cart.pop(str(product.id), None)
        self.save()

    def clear(self):
        self.session["cart"] = {}
        self.cart = {}
        self.session.pop("coupon_code", None)
        self.session.modified = True

    # --- Coupon / promo code ---
    def apply_coupon(self, code):
        code = (code or "").strip().upper()
        if not code:
            return False, "Please enter a coupon code."
        coupon = Coupon.objects.filter(code=code).first()
        if coupon is None:
            return False, "This coupon code is not valid."
        ok, error = coupon.is_valid_for(self.subtotal())
        if not ok:
            return False, error
        self.session["coupon_code"] = coupon.code
        self.session.modified = True
        return True, f"Coupon {coupon.code} applied — {coupon.percent_off}% off!"

    def remove_coupon(self):
        self.session.pop("coupon_code", None)
        self.session.modified = True

    @property
    def coupon(self):
        code = self.session.get("coupon_code")
        if not code:
            return None
        coupon = Coupon.objects.filter(code=code).first()
        if coupon is None:
            return None
        ok, _ = coupon.is_valid_for(self.subtotal())
        return coupon if ok else None

    def discount_amount(self):
        coupon = self.coupon
        if not coupon:
            return Decimal("0")
        return (self.subtotal() * Decimal(coupon.percent_off) / Decimal(100)).quantize(Decimal("1"))

    def __len__(self):
        return sum(self.cart.values())

    def items(self):
        products = Product.objects.filter(id__in=[int(i) for i in self.cart.keys()])
        result = []
        for product in products:
            qty = self.cart[str(product.id)]
            result.append({
                "product": product, "quantity": qty,
                "line_total": product.price * qty,
                "line_saving": product.saving * qty,
            })
        return result

    def subtotal(self):
        return sum((i["line_total"] for i in self.items()), Decimal("0"))

    def total_saving(self):
        return sum((i["line_saving"] for i in self.items()), Decimal("0"))

    def delivery_fee(self):
        subtotal = self.subtotal()
        if subtotal == 0 or subtotal >= settings.FREE_DELIVERY_THRESHOLD:
            return Decimal("0")
        return Decimal(settings.DELIVERY_FEE)

    def grand_total(self):
        return self.subtotal() - self.discount_amount() + self.delivery_fee()

    def amount_for_free_delivery(self):
        remaining = Decimal(settings.FREE_DELIVERY_THRESHOLD) - self.subtotal()
        return remaining if remaining > 0 else Decimal("0")
