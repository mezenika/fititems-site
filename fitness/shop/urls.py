from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/cart/add/", views.api_cart_add, name="api_cart_add"),
    path("api/wishlist/toggle/", views.api_wishlist_toggle, name="api_wishlist_toggle"),
    path("api/search/", views.api_search, name="api_search"),
    path("cart/", views.cart_view, name="cart"),
    path("api/cart/update/", views.api_cart_update, name="api_cart_update"),
    path("api/cart/remove/", views.api_cart_remove, name="api_cart_remove"),
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("catalog/", views.catalog_view, name="catalog"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("checkout/success/<int:order_id>/", views.checkout_success_view, name="checkout_success"),
    path("product/<int:product_id>/", views.product_detail_view, name="product_detail"),
    path("about/", views.about_view, name="about"),
    path("delivery-returns/", views.delivery_returns_view, name="delivery_returns"),
    path("contact/", views.contact_view, name="contact"),
    path("account/orders/<int:order_id>/", views.order_detail_view, name="order_detail")


]
