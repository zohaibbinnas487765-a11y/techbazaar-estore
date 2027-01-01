from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "TechBazaar Admin"
admin.site.site_title = "TechBazaar"
admin.site.index_title = "Manage products, offers and orders"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("store.urls")),
]

handler404 = "store.views.handler404"
