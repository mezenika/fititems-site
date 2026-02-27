import json
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, HttpRequest, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import Product, Cart, CartItem, WishlistItem, Category, Order, OrderItem
from django.db.models import F, Sum
from .forms import CheckoutForm

def _sess_cart(request: HttpRequest) -> dict:
    return request.session.setdefault("cart", {})  # { "12": 2, "99": 1 }

def _sess_wishlist(request: HttpRequest) -> set:
    lst = request.session.setdefault("wishlist", [])  # ["12","99"]
    return set(lst)

def _save_sess_wishlist(request: HttpRequest, wl: set) -> None:
    request.session["wishlist"] = sorted(list(wl), key=lambda x: int(x))
    request.session.modified = True

def _cart_count_session(request: HttpRequest) -> int:
    cart = _sess_cart(request)
    try:
        return sum(int(q) for q in cart.values())
    except Exception:
        return 0

def delivery_returns_view(request: HttpRequest):
    return render(request, "delivery_returns.html")


def contact_view(request: HttpRequest):
    return render(request, "contact.html")

def about_view(request: HttpRequest):
    return render(request, "about.html")

@transaction.atomic
def _place_order_from_cart(user, form_cleaned):
    cart = Cart.objects.select_for_update().filter(user=user).order_by("-created_at").first()
    if not cart:
        raise ValueError("Cart not found")

    cart_items = list(cart.items.select_related("product"))
    if not cart_items:
        raise ValueError("Cart is empty")

    product_ids = [ci.product_id for ci in cart_items]
    products = {p.id: p for p in Product.objects.select_for_update().filter(id__in=product_ids)}

    for ci in cart_items:
        p = products[ci.product_id]
        if ci.quantity > p.stock_quantity:
            raise ValueError(f"Not enough stock for: {p.title} (left {p.stock_quantity})")

    total = sum(products[ci.product_id].final_price * ci.quantity for ci in cart_items)

    order = Order.objects.create(
        user=user,
        full_name=form_cleaned["full_name"],
        phone=form_cleaned["phone"],
        email=form_cleaned["email"],
        city=form_cleaned["city"],
        address_line=form_cleaned["address_line"],
        notes=form_cleaned["notes"],
        payment_method=form_cleaned["payment_method"],
        total_amount=total,
        status="processing" if form_cleaned["payment_method"] == "card" else "pending",
    )

    for ci in cart_items:
        p = products[ci.product_id]
        unit_price = p.final_price
        line_total = unit_price * ci.quantity

        OrderItem.objects.create(
            order=order,
            product=p,
            title=p.title,
            unit_price=unit_price,
            quantity=ci.quantity,
            line_total=line_total,
        )

        updated = Product.objects.filter(
            id=p.id,
            stock_quantity__gte=ci.quantity,
        ).update(stock_quantity=F("stock_quantity") - ci.quantity)

        if updated != 1:
            raise ValueError(f"Stock was not updated for: {p.title}. Try again.")

    cart.items.all().delete()
    return order


def home(request: HttpRequest):
    featured = Product.objects.filter(is_active=True).order_by("-created_at")[:12]
    hot_deals = Product.objects.filter(is_active=True, discount_percent__isnull=False).order_by("-discount_percent")[:4]

    wishlist_ids = set()
    cart_count = 0

    if request.user.is_authenticated:
        wishlist_ids = set(
            WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        )

        cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
        if cart:
            cart_count = sum(cart.items.values_list("quantity", flat=True))

    context = {
        "featured_products": featured,
        "hot_deals": hot_deals,
        "wishlist_ids": wishlist_ids,
        # "cart_count": cart_count,
    }
    return render(request, "home.html", context)


@require_POST
def api_cart_add(request: HttpRequest):
    data = json.loads(request.body.decode("utf-8"))
    product_id = data.get("product_id")
    qty_to_add = int(data.get("quantity", 1))

    if qty_to_add < 1:
        return JsonResponse({"ok": False, "error": "Invalid quantity"}, status=400)

    product = get_object_or_404(Product, id=product_id, is_active=True)

    if product.stock_quantity <= 0:
        return JsonResponse({"ok": False, "error": "Out of stock"}, status=409)

    
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, _ = CartItem.objects.get_or_create(cart=cart, product=product, defaults={"quantity": 0})

        new_qty = item.quantity + qty_to_add
        if new_qty > product.stock_quantity:
            return JsonResponse({
                "ok": False,
                "error": f"Only {product.stock_quantity} left in stock",
                "stock": product.stock_quantity,
                "in_cart": item.quantity,
            }, status=409)

        item.quantity = new_qty
        item.save(update_fields=["quantity"])
        cart_count = sum(cart.items.values_list("quantity", flat=True))

        return JsonResponse({
            "ok": True,
            "cart_count": cart_count,
            "item_quantity": item.quantity,
            "stock": product.stock_quantity,
        })

    
    cart = _sess_cart(request)
    key = str(product.id)
    current = int(cart.get(key, 0))
    new_qty = current + qty_to_add

    if new_qty > product.stock_quantity:
        return JsonResponse({
            "ok": False,
            "error": f"Only {product.stock_quantity} left in stock",
            "stock": product.stock_quantity,
            "in_cart": current,
        }, status=409)

    cart[key] = new_qty
    request.session["cart"] = cart
    request.session.modified = True

    return JsonResponse({
        "ok": True,
        "cart_count": _cart_count_session(request),
        "item_quantity": new_qty,
        "stock": product.stock_quantity,
    })
    data = json.loads(request.body.decode("utf-8"))
    product_id = data.get("product_id")
    qty_to_add = int(data.get("quantity", 1))

    if qty_to_add < 1:
        return JsonResponse({"ok": False, "error": "Invalid quantity"}, status=400)

    product = get_object_or_404(Product, id=product_id, is_active=True)

    if product.stock_quantity <= 0:
        return JsonResponse({"ok": False, "error": "Out of stock"}, status=409)

    cart, _ = Cart.objects.get_or_create(user=request.user)

    item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={"quantity": 0})

    new_qty = item.quantity + qty_to_add

    if new_qty > product.stock_quantity:
        return JsonResponse({
            "ok": False,
            "error": f"Only {product.stock_quantity} left in stock",
            "stock": product.stock_quantity,
            "in_cart": item.quantity,
        }, status=409)

    item.quantity = new_qty
    item.save(update_fields=["quantity"])

    cart_count = sum(cart.items.values_list("quantity", flat=True))

    return JsonResponse({
        "ok": True,
        "cart_count": cart_count,
        "item_quantity": item.quantity,
        "stock": product.stock_quantity,
    })



@require_POST
def api_wishlist_toggle(request: HttpRequest):
    try:
        payload = json.loads(request.body.decode("utf-8"))
        product_id = int(payload.get("product_id"))
    except Exception:
        return HttpResponseBadRequest("Invalid JSON payload")

    product = Product.objects.filter(id=product_id, is_active=True).first()
    if not product:
        return JsonResponse({"ok": False, "error": "Product not found"}, status=404)

    # AUTH -> DB
    if request.user.is_authenticated:
        obj = WishlistItem.objects.filter(user=request.user, product=product).first()
        if obj:
            obj.delete()
            count = WishlistItem.objects.filter(user=request.user).count()
            return JsonResponse({"ok": True, "in_wishlist": False, "wishlist_count": count})

        WishlistItem.objects.create(user=request.user, product=product)
        count = WishlistItem.objects.filter(user=request.user).count()
        return JsonResponse({"ok": True, "in_wishlist": True, "wishlist_count": count})

    # ANON -> SESSION
    wl = _sess_wishlist(request)
    key = str(product.id)

    if key in wl:
        wl.remove(key)
        _save_sess_wishlist(request, wl)
        return JsonResponse({"ok": True, "in_wishlist": False, "wishlist_count": len(wl)})

    wl.add(key)
    _save_sess_wishlist(request, wl)
    return JsonResponse({"ok": True, "in_wishlist": True, "wishlist_count": len(wl)})
    try:
        payload = json.loads(request.body.decode("utf-8"))
        product_id = int(payload.get("product_id"))
    except Exception:
        return HttpResponseBadRequest("Invalid JSON payload")

    product = Product.objects.filter(id=product_id, is_active=True).first()
    if not product:
        return JsonResponse({"ok": False, "error": "Product not found"}, status=404)

    obj = WishlistItem.objects.filter(user=request.user, product=product).first()
    if obj:
        obj.delete()
        return JsonResponse({"ok": True, "in_wishlist": False})
    WishlistItem.objects.create(user=request.user, product=product)
    return JsonResponse({"ok": True, "in_wishlist": True})


@require_GET
def api_search(request: HttpRequest):
    q = (request.GET.get("q") or "").strip()
    if not q:
        return JsonResponse({"ok": True, "results": []})

    qs = (
        Product.objects.filter(is_active=True, title__icontains=q)
        .order_by("-created_at")
        .values("id", "title")
    )[:10]

    return JsonResponse({"ok": True, "results": list(qs)})

@require_http_methods(["GET"])
def cart_view(request: HttpRequest):
    items = []
    total = Decimal("0.00")

    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
        if cart:
            for item in cart.items.select_related("product"):
                p = item.product
                line_total = p.final_price * item.quantity
                total += line_total
                items.append({
                    "id": item.id,
                    "product_id": p.id,
                    "title": p.title,
                    "price": p.final_price,
                    "quantity": item.quantity,
                    "line_total": line_total,
                    "stock": p.stock_quantity,
                })
    else:
        sess = _sess_cart(request)  # {"12":2}
        product_ids = [int(k) for k in sess.keys()]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids, is_active=True)}
        for pid_str, qty in sess.items():
            pid = int(pid_str)
            p = products.get(pid)
            if not p:
                continue
            qty = int(qty)
            line_total = p.final_price * qty
            total += line_total
            items.append({
                "id": f"sess-{p.id}",
                "product_id": p.id,
                "title": p.title,
                "price": p.final_price,
                "quantity": qty,
                "line_total": line_total,
                "stock": p.stock_quantity,
            })

    return render(request, "cart.html", {"items": items, "total": total})


@require_POST
def api_cart_update(request):
    data = json.loads(request.body.decode("utf-8"))
    item_id = data.get("item_id")
    product_id = int(data.get("product_id") or 0)
    quantity = int(data.get("quantity", 1))

    if quantity < 1:
        return JsonResponse({"ok": False, "error": "Invalid quantity"}, status=400)

    # AUTH -> DB
    if request.user.is_authenticated:
        item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        product = item.product

        if quantity > product.stock_quantity:
            return JsonResponse({
                "ok": False,
                "error": f"Only {product.stock_quantity} left in stock",
                "stock": product.stock_quantity,
            }, status=409)

        item.quantity = quantity
        item.save(update_fields=["quantity"])

        line_total = product.final_price * quantity
        cart = item.cart
        total = sum(i.product.final_price * i.quantity for i in cart.items.select_related("product"))
        cart_count = sum(cart.items.values_list("quantity", flat=True))

        return JsonResponse({
            "ok": True,
            "line_total": float(line_total),
            "total": float(total),
            "stock": product.stock_quantity,
            "cart_count": cart_count,
        })

    if not product_id:
        if isinstance(item_id, str) and item_id.startswith("sess-"):
            product_id = int(item_id.replace("sess-", ""))
        else:
            return JsonResponse({"ok": False, "error": "Missing product_id"}, status=400)

    product = get_object_or_404(Product, id=product_id, is_active=True)
    if quantity > product.stock_quantity:
        return JsonResponse({
            "ok": False,
            "error": f"Only {product.stock_quantity} left in stock",
            "stock": product.stock_quantity,
        }, status=409)

    cart = request.session.get("cart", {}) or {}
    cart[str(product_id)] = quantity
    request.session["cart"] = cart
    request.session.modified = True

    line_total = product.final_price * quantity
    total = 0.0
    for pid_str, qty in cart.items():
        try:
            pid = int(pid_str)
            qty = int(qty)
        except Exception:
            continue
        p = Product.objects.filter(id=pid, is_active=True).first()
        if not p:
            continue
        total += float(p.final_price) * qty

    cart_count = sum(int(v) for v in cart.values()) if cart else 0

    return JsonResponse({
        "ok": True,
        "line_total": float(line_total),
        "total": float(total),
        "stock": product.stock_quantity,
        "cart_count": cart_count,
    })



@require_POST
def api_cart_remove(request):
    data = json.loads(request.body.decode("utf-8"))
    item_id = data.get("item_id")
    product_id = int(data.get("product_id") or 0)

    # AUTH -> DB
    if request.user.is_authenticated:
        item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        cart = item.cart
        item.delete()

        total = sum(i.product.final_price * i.quantity for i in cart.items.select_related("product"))
        cart_count = sum(cart.items.values_list("quantity", flat=True))

        return JsonResponse({
            "ok": True,
            "total": float(total),
            "cart_count": cart_count,
        })

    # ANON -> SESSION
    if not product_id:
        if isinstance(item_id, str) and item_id.startswith("sess-"):
            product_id = int(item_id.replace("sess-", ""))
        else:
            return JsonResponse({"ok": False, "error": "Missing product_id"}, status=400)

    cart = request.session.get("cart", {}) or {}
    cart.pop(str(product_id), None)
    request.session["cart"] = cart
    request.session.modified = True

    total = 0.0
    for pid_str, qty in cart.items():
        try:
            pid = int(pid_str)
            qty = int(qty)
        except Exception:
            continue
        p = Product.objects.filter(id=pid, is_active=True).first()
        if not p:
            continue
        total += float(p.final_price) * qty

    cart_count = sum(int(v) for v in cart.values()) if cart else 0

    return JsonResponse({
        "ok": True,
        "total": float(total),
        "cart_count": cart_count,
    })

def wishlist_view(request: HttpRequest):
    if request.user.is_authenticated:
        items = (
            WishlistItem.objects
            .filter(user=request.user)
            .select_related("product")
            .order_by("-created_at")
        )
        return render(request, "wishlist.html", {"items": items})

    wl = _sess_wishlist(request)  # {"12","99"}
    product_ids = [int(x) for x in wl]
    products = Product.objects.filter(id__in=product_ids, is_active=True)

    class _Item:
        def __init__(self, product):
            self.product = product
            self.id = product.id

    items = [_Item(p) for p in products]
    return render(request, "wishlist.html", {"items": items})
def catalog_view(request):
    q = (request.GET.get("q") or "").strip()
    category_slug = (request.GET.get("category") or "").strip()

    products = Product.objects.filter(is_active=True).select_related("category").order_by("-created_at")

    if q:
        products = products.filter(title__icontains=q)

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            products = products.filter(category=active_category)
        else:
            products = products.none()

    categories = Category.objects.order_by("name")

    wishlist_ids = set()
    cart_count = 0
    if request.user.is_authenticated:
        from .models import WishlistItem, Cart
        wishlist_ids = set(WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True))
        cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
        if cart:
            cart_count = sum(cart.items.values_list("quantity", flat=True))

    return render(request, "catalog.html", {
        "products": products[:60],  
        "categories": categories,
        "active_category": active_category,
        "q": q,
        "wishlist_ids": wishlist_ids,
        # "cart_count": cart_count,
    })

@login_required
@require_http_methods(["GET", "POST"])
def checkout_view(request):
    cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
    if not cart or not cart.items.exists():
        return redirect("cart")

    cart_items = list(cart.items.select_related("product"))
    total = Decimal("0.00")
    for item in cart_items:
        total += item.product.final_price * item.quantity

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = _place_order_from_cart(request.user, form.cleaned_data)
                return redirect("checkout_success", order_id=order.id)
            except ValueError as e:
                form.add_error(None, str(e))
    else:
        form = CheckoutForm(initial={
            "email": request.user.email,
            "payment_method": "cod",
        })

    return render(request, "checkout.html", {
        "form": form,
        "cart_items": cart_items,
        "total": total,
    })


@login_required
def checkout_success_view(request, order_id: int):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "checkout_success.html", {"order": order})

def product_detail_view(request, product_id: int):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    in_wishlist = False
    cart_count = 0

    if request.user.is_authenticated:
        in_wishlist = WishlistItem.objects.filter(user=request.user, product=product).exists()
        cart = Cart.objects.filter(user=request.user).order_by("-created_at").first()
        if cart:
            cart_count = sum(cart.items.values_list("quantity", flat=True))

    return render(request, "product_detail.html", {
        "product": product,
        "in_wishlist": in_wishlist,
        "cart_count": cart_count,
    })


@login_required
def order_detail_view(request, order_id: int):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product"),
        id=order_id,
        user=request.user
    )
    return render(request, "account/order_detail.html", {"order": order})