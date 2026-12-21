from rest_framework.routers import DefaultRouter

from django.urls import path

from . import views
from .views_programs import InterviewProgramViewSet

router = DefaultRouter()
router.register("questions", views.QuestionViewSet, basename="api-questions")
router.register("resumes", views.ResumeViewSet, basename="api-resumes")
router.register("jobs/matches", views.JobMatchViewSet, basename="api-job-matches")
router.register("interviews/programs", InterviewProgramViewSet, basename="api-interview-programs")
router.register("interviews/sessions", views.InterviewSessionViewSet, basename="api-interview-sessions")
router.register("coding/problems", views.CodingProblemViewSet, basename="api-coding-problems")
router.register("coding/submissions", views.CodingSubmissionViewSet, basename="api-coding-submissions")
router.register("projects", views.ProjectViewSet, basename="api-projects")

app_name = "api"

urlpatterns = [
    path("auth/logout/", views.SessionLogoutAPIView.as_view(), name="api-session-logout"),
] + router.urls + [
    path("dashboard/summary/", views.DashboardSummaryView.as_view(), name="dashboard-summary"),
]
