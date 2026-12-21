from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.frontend_app, name="home"),
    path("dashboard/", views.DashboardHomeView.as_view(), name="legacy_home"),
]
