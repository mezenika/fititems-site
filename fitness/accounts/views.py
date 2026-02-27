from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import EmailUserCreationForm, EmailAuthenticationForm, ProfileForm
from django.contrib.auth.decorators import login_required
from shop.models import WishlistItem, Order, PromoCode
from shop.utils import merge_session_into_user

class EmailLoginView(LoginView):
    template_name = "auth/login.html"
    authentication_form = EmailAuthenticationForm

    def form_valid(self, form):
        response = super().form_valid(form) 
        merge_session_into_user(self.request, self.request.user)
        return response


class EmailLogoutView(LogoutView):
    pass


@require_http_methods(["GET", "POST"])
def register_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = EmailUserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)

        merge_session_into_user(request, user)  

        messages.success(request, "Account created. You're logged in.")
        return redirect("home")

    return render(request, "auth/register.html", {"form": form})

@login_required
def account_view(request):
    user = request.user

    if request.method == "POST":
        form = ProfileForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("account")
    else:
        form = ProfileForm(instance=user)

    wishlist = WishlistItem.objects.filter(user=user).select_related("product")
    orders = Order.objects.filter(user=user).order_by("-created_at")
    promo_codes = PromoCode.objects.filter(users=user, is_active=True)

    return render(request, "account/account.html", {
        "form": form,
        "wishlist": wishlist,
        "orders": orders,
        "promo_codes": promo_codes,
    })