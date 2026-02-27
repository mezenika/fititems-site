from .models import Cart, WishlistItem

def header_counts(request):
    cart_count = 0
    wishlist_count = 0
    wishlist_ids = set()

    if request.user.is_authenticated:
        wishlist_ids = set(
            WishlistItem.objects
            .filter(user=request.user)
            .values_list("product_id", flat=True)
        )
        wishlist_count = len(wishlist_ids)

        cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
        if cart:
            cart_count = sum(cart.items.values_list("quantity", flat=True))
    else:
        cart = request.session.get("cart", {}) or {}
        cart_count = sum(int(v) for v in cart.values()) if cart else 0

        wl = request.session.get("wishlist", []) or []
        wishlist_ids = set(int(x) for x in wl if str(x).isdigit())
        wishlist_count = len(wishlist_ids)

    return {
        "cart_count": cart_count,
        "wishlist_count": wishlist_count,
        "wishlist_ids": wishlist_ids,
    }