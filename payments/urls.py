from django.urls import path
from . import views

urlpatterns = [
    path("stk/initiate/", views.initiate_stk_push, name="initiate_stk_push"),
    path("stk/callback/", views.stk_callback, name="stk_callback"),

    path("c2b/register/", views.register_c2b_urls, name="register_c2b_urls"),
    path("c2b/validate/", views.c2b_validate, name="c2b_validate"),
    path("c2b/confirm/", views.c2b_confirm, name="c2b_confirm"),
]
