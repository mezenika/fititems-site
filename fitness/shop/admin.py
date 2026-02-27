from django.contrib import admin
from .models import Product, WishlistItem, Cart, CartItem, Category, Order, OrderItem
from django.utils.html import format_html
from datetime import timedelta
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.template.response import TemplateResponse
from django.utils import timezone
from django.urls import path

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "image_preview", "title", "category", "price", "discount_percent", "rating", "is_active", "created_at")
    list_filter = ("is_active", "category")
    search_fields = ("title", "description")
    ordering = ("-created_at",)
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:50px;border-radius:8px;" />', obj.image.url)
        return "—"
    image_preview.short_description = "Image"


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "created_at")
    search_fields = ("user__email", "product__title")
    ordering = ("-created_at",)


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "created_at", "updated_at")
    inlines = [CartItemInline]
    search_fields = ("user__email",)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "title", "unit_price", "quantity", "line_total", "created_at")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "payment_method", "total_amount", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("id", "user__email", "email", "full_name", "phone")
    ordering = ("-created_at",)
    inlines = [OrderItemInline]
    readonly_fields = ("created_at", "updated_at")

    change_list_template = "admin/shop/order/change_list.html"  

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "stats/",
                self.admin_site.admin_view(self.stats_view),
                name="shop_order_stats",
            )
        ]
        return custom + urls

    def stats_view(self, request):
        now = timezone.now()
        since_30 = now - timedelta(days=30)
        since_14 = now - timedelta(days=14)

        qs = Order.objects.all()
        qs_30 = qs.filter(created_at__gte=since_30)

        total_orders = qs.count()
        total_revenue = qs.aggregate(x=Sum("total_amount"))["x"] or 0
        orders_30 = qs_30.count()
        revenue_30 = qs_30.aggregate(x=Sum("total_amount"))["x"] or 0
        avg_check = (total_revenue / total_orders) if total_orders else 0

        by_status = list(
            qs.values("status").annotate(count=Count("id")).order_by("-count")
        )

        by_payment = list(
            qs.values("payment_method").annotate(count=Count("id")).order_by("-count")
        )

        
        daily = list(
            qs.filter(created_at__gte=since_14)
              .annotate(day=TruncDate("created_at"))
              .values("day")
              .annotate(
                  orders=Count("id"),
                  revenue=Sum("total_amount"),
              )
              .order_by("day")
        )
        for d in daily:
            d["revenue"] = d["revenue"] or 0

        
        top_products = list(
            OrderItem.objects
                .values("title")
                .annotate(qty=Sum("quantity"), revenue=Sum("line_total"))
                .order_by("-qty")[:10]
        )
        for p in top_products:
            p["revenue"] = p["revenue"] or 0

        context = dict(
            self.admin_site.each_context(request),
            title="Order Statistics",
            total_orders=total_orders,
            total_revenue=total_revenue,
            orders_30=orders_30,
            revenue_30=revenue_30,
            avg_check=avg_check,
            by_status=by_status,
            by_payment=by_payment,
            daily=daily,
            top_products=top_products,
        )
        return TemplateResponse(request, "admin/shop/order/stats.html", context)
