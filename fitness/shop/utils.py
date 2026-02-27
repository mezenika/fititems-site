from shop.models import Cart, CartItem, WishlistItem, Product

def merge_session_into_user(request, user):
    # CART: session -> DB
    sess_cart = request.session.get("cart", {}) or {}
    if sess_cart:
        cart, _ = Cart.objects.get_or_create(user=user)

        product_ids = [int(k) for k in sess_cart.keys() if str(k).isdigit()]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids, is_active=True)}

        for pid_str, qty in sess_cart.items():
            if not str(pid_str).isdigit():
                continue
            pid = int(pid_str)
            p = products.get(pid)
            if not p:
                continue

            qty = int(qty)
            if qty < 1:
                continue

            item, _ = CartItem.objects.get_or_create(cart=cart, product=p, defaults={"quantity": 0})
            merged_qty = item.quantity + qty
            item.quantity = min(merged_qty, p.stock_quantity)
            item.save(update_fields=["quantity"])

        request.session["cart"] = {}
        request.session.modified = True


    sess_wl = set(request.session.get("wishlist", []) or [])
    if sess_wl:
        product_ids = [int(x) for x in sess_wl if str(x).isdigit()]
        products = Product.objects.filter(id__in=product_ids, is_active=True)

        for p in products:
            WishlistItem.objects.get_or_create(user=user, product=p)

        request.session["wishlist"] = []
        request.session.modified = True