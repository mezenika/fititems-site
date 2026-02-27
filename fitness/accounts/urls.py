from django.urls import path
from .views import EmailLoginView, EmailLogoutView, register_view, account_view

urlpatterns = [
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", EmailLogoutView.as_view(), name="logout"),
    path("register/", register_view, name="register"),
    path("account/", account_view, name="account"),

]
