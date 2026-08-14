from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Profile

User = get_user_model()


class RegistrationTests(TestCase):
    def test_register_creates_user_and_profile(self):
        url = reverse("accounts:register")
        response = self.client.post(url, {
            "username": "newuser",
            "email": "newuser@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="newuser").exists())
        user = User.objects.get(username="newuser")
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(username="existing", email="dup@example.com", password="pass12345")
        url = reverse("accounts:register")
        response = self.client.post(url, {
            "username": "another",
            "email": "dup@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 200)  # form re-rendered with errors
        self.assertFalse(User.objects.filter(username="another").exists())

    def test_register_logs_user_in(self):
        url = reverse("accounts:register")
        self.client.post(url, {
            "username": "autologin",
            "email": "autologin@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        })
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="loginuser", email="login@example.com", password="StrongPass123!"
        )

    def test_login_success(self):
        response = self.client.post(reverse("accounts:login"), {
            "username": "loginuser",
            "password": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 302)

    def test_login_wrong_password(self):
        response = self.client.post(reverse("accounts:login"), {
            "username": "loginuser",
            "password": "wrongpass",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "correct")

    def test_logout(self):
        self.client.login(username="loginuser", password="StrongPass123!")
        response = self.client.post(reverse("accounts:logout"))
        self.assertIn(response.status_code, (200, 302))


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="profileuser", email="profile@example.com", password="StrongPass123!"
        )
        self.client.login(username="profileuser", password="StrongPass123!")

    def test_profile_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)

    def test_profile_update(self):
        url = reverse("accounts:profile")
        response = self.client.post(url, {
            "full_name": "Test User",
            "phone": "9999999999",
            "location": "Hyderabad",
            "education": "B.Tech",
            "degree": "Computer Science",
            "college": "Test College",
            "graduation_year": 2025,
            "experience_level": "fresher",
            "target_job_role": "Python Developer",
            "skills": "Python, Django, SQL",
            "github_url": "https://github.com/testuser",
            "linkedin_url": "",
            "portfolio_url": "",
        })
        self.assertEqual(response.status_code, 302)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.full_name, "Test User")
        self.assertEqual(profile.skills_list, ["Python", "Django", "SQL"])


class ChangePasswordTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="pwuser", email="pw@example.com", password="OldPass123!"
        )
        self.client.login(username="pwuser", password="OldPass123!")

    def test_change_password(self):
        url = reverse("accounts:password_change")
        response = self.client.post(url, {
            "old_password": "OldPass123!",
            "new_password1": "NewPass456!",
            "new_password2": "NewPass456!",
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass456!"))
