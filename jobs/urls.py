from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.JobMatchListView.as_view(), name="list"),
    path("analyze/", views.JobMatchCreateView.as_view(), name="analyze"),
    path("<int:pk>/", views.JobMatchDetailView.as_view(), name="detail"),
]
