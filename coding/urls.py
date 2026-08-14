from django.urls import path

from . import views

app_name = "coding"

urlpatterns = [
    path("", views.CodingProblemListView.as_view(), name="list"),
    path("submissions/", views.MySubmissionsView.as_view(), name="submissions"),
    path("<slug:slug>/", views.CodingProblemDetailView.as_view(), name="detail"),
]
