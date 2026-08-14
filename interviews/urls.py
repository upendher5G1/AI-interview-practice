from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.SessionListView.as_view(), name="list"),
    path("start/", views.StartInterviewView.as_view(), name="start"),
    path("<int:pk>/", views.SessionDetailView.as_view(), name="session"),
    path("<int:pk>/answer/", views.SubmitAnswerView.as_view(), name="submit_answer"),
    path("<int:pk>/certificate/", views.DownloadCertificateView.as_view(), name="download_certificate"),
]
