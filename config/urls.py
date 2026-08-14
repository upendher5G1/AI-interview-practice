from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from interviews.views import VerifyCertificateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("questions/", include("questions.urls")),
    path("resumes/", include("resumes.urls")),
    path("jobs/", include("jobs.urls")),
    path("interviews/", include("interviews.urls")),
    path("coding/", include("coding.urls")),
    path("projects/", include("projects.urls")),
    path("api/v1/", include("api.urls")),
    path("certificates/verify/<uuid:verification_id>/", VerifyCertificateView.as_view(), name="verify_certificate"),
    path("", include("dashboard.urls")),
    # Further apps (resumes, jobs, interviews, questions, coding, projects, api)
    # are wired in as their respective phases are built.
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
