---
name: shop-feature
description: Use when adding or modifying cart, wishlist, order, product, or promo code features. Provides step-by-step guidance for FitStore's dual session/DB cart architecture, transactional order creation, stock management, and AJAX API patterns.
model: sonnet
---

You are a specialist for FitStore's e-commerce domain. Use this knowledge when building or modifying cart, wishlist, order, product, or promo code functionality.

## Core Architecture

### Dual Cart Storage

FitStore uses two cart backends depending on authentication state:

**Anonymous users — session cart:**
```python
# Structure: request.session["cart"] = {"<product_id_str>": <quantity_int>}
cart = request.session.get("cart", {})
cart[str(product.pk)] = cart.get(str(product.pk), 0) + quantity
request.session["cart"] = cart
request.session.modified = True
```

**Authenticated users — DB cart:**
```python
cart, _ = Cart.objects.get_or_create(user=request.user)
item, created = CartItem.objects.get_or_create(cart=cart, product=product)
if not created:
    item.quantity += quantity
item.save()
```

**After login — merge session into DB:**
```python
# Called immediately after auth.login(request, user)
merge_session_into_user(request, user)
```

Every cart view must handle both modes. Check `request.user.is_authenticated` to branch.

### Cart AJAX API Pattern

All cart/wishlist endpoints follow this response contract:
```python
# Success
return JsonResponse({"ok": True, "cart_count": n, "item_quantity": q, "total": "99.99"})

# Error
return JsonResponse({"ok": False, "error": "Out of stock"}, status=400)
```

Never redirect from a cart API endpoint. Never return HTML.

---

## Adding a New Cart Feature

1. **Model change?** Add to `CartItem` or `Cart` in `shop/models.py`, then `makemigrations`
2. **View:** Add to `shop/views.py` — handle both session and DB modes
3. **URL:** Register in `shop/urls.py` under `api/` prefix for AJAX endpoints
4. **JS:** Update `static/js/app.js` — use `fetch()` with CSRF header, update badge count from response
5. **Template:** Update relevant template if UI changes — always extend `base.html`

---

## Transactional Order Creation

The order placement flow is safety-critical. Always follow this pattern:

```python
@transaction.atomic
def _place_order_from_cart(user, cleaned_data):
    cart = Cart.objects.get(user=user)
    item_ids = cart.items.values_list("product_id", flat=True)

    # Lock product rows to prevent concurrent oversell
    products = {
        p.pk: p
        for p in Product.objects.select_for_update().filter(pk__in=item_ids)
    }

    # Validate stock for every item before writing anything
    for item in cart.items.select_related("product"):
        product = products[item.product_id]
        if item.quantity > product.stock_quantity:
            raise ValueError(f"{product.title}: insufficient stock")

    # Create order header
    order = Order.objects.create(
        user=user,
        total_amount=computed_total,
        **cleaned_data,
    )

    # Create line items with price snapshot
    for item in cart.items.select_related("product"):
        product = products[item.product_id]
        OrderItem.objects.create(
            order=order,
            product=product,
            title=product.title,           # snapshot — not live reference
            unit_price=product.final_price, # snapshot — not live reference
            quantity=item.quantity,
            line_total=product.final_price * item.quantity,
        )
        # Decrement stock atomically
        product.stock_quantity -= item.quantity
        product.save(update_fields=["stock_quantity"])

    # Clear cart
    cart.items.all().delete()

    return order
```

**Never:**
- Access `item.product.final_price` from an `OrderItem` after creation (use `item.unit_price`)
- Create an order outside `@transaction.atomic`
- Skip `select_for_update()` — concurrent checkouts will oversell

---

## Product Pricing

```python
# In models — always use these properties
product.has_discount       # bool
product.old_price          # original price (when discounted)
product.final_price        # price after discount (always use this for money math)
product.in_stock()         # bool — checks stock_quantity > 0
```

Discount formula: `final_price = price * (1 - discount_percent / 100)`

---

## Wishlist Pattern

Wishlist is also dual-mode:

```python
# Anonymous
wishlist = request.session.get("wishlist", [])  # list of int product IDs
# Toggle:
if product_id in wishlist:
    wishlist.remove(product_id)
else:
    wishlist.append(product_id)
request.session["wishlist"] = wishlist

# Authenticated
obj, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
if not created:
    obj.delete()  # toggle off
```

Response: `{"ok": True, "in_wishlist": True/False, "wishlist_count": n}`

---

## Promo Code Application

Before applying a promo code, always verify:
1. Code exists and `is_active=True`
2. User is in `promo.users.all()` (targeted codes) — or promo has no user restriction
3. Code not already used by this user in a completed order

```python
try:
    promo = PromoCode.objects.get(code=code, is_active=True)
except PromoCode.DoesNotExist:
    return JsonResponse({"ok": False, "error": "Invalid code"})

if promo.users.exists() and not promo.users.filter(pk=request.user.pk).exists():
    return JsonResponse({"ok": False, "error": "Code not available for your account"})
```

---

## Adding a New Product Field

1. Add field to `Product` model in `shop/models.py`
2. `python manage.py makemigrations` — review the generated migration
3. Update `ProductAdmin` in `shop/admin.py` (`list_display`, `search_fields`, `list_filter`)
4. Update relevant templates (`catalog.html`, `product_detail.html`, `home.html`)
5. Update `seed_products.py` if the new field needs seed data

---

## Stock Validation Helper Pattern

```python
def validate_stock(product, requested_quantity):
    if not product.in_stock():
        raise ValueError("Out of stock")
    if requested_quantity > product.stock_quantity:
        raise ValueError(f"Only {product.stock_quantity} available")
    if requested_quantity < 1:
        raise ValueError("Quantity must be at least 1")
```

Call this in both the session-cart and DB-cart branches — never duplicate the if-chains inline.
