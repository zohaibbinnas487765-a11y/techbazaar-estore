from .cart import Cart
from .models import Category, WishlistItem


def cart_count(request):
    try:
        count = len(Cart(request))
    except Exception:
        count = 0
    wishlist_ids = set()
    if getattr(request, "user", None) is not None and request.user.is_authenticated:
        wishlist_ids = set(
            WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True))
    return {"cart_count": count, "categories": Category.objects.all(),
            "wishlist_ids": wishlist_ids, "wishlist_count": len(wishlist_ids)}
