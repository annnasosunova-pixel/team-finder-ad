import json

from django.test import TestCase
from django.urls import reverse

from users.models import Skill, User


def make_user(email="a@example.com", name="Анна", **kwargs):
    return User.objects.create_user(
        email=email, password="pass12345", name=name, surname="Тестова", **kwargs
    )


class UserModelTests(TestCase):
    def test_avatar_generated_on_create(self):
        user = make_user()
        self.assertTrue(user.avatar)
        self.assertTrue(user.avatar.name.startswith("avatars/"))

    def test_email_is_lowercased(self):
        self.assertEqual(
            make_user(email="Mixed@Example.COM").email, "mixed@example.com"
        )


class AuthTests(TestCase):
    def test_register_redirects_to_login_and_creates_user(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Иван",
                "surname": "Иванов",
                "email": "ivan@example.com",
                "password": "secret123",
            },
        )
        self.assertRedirects(response, reverse("users:login"))
        user = User.objects.get(email="ivan@example.com")
        self.assertTrue(user.check_password("secret123"))

    def test_register_duplicate_email_shows_error(self):
        make_user(email="dup@example.com")
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "A",
                "surname": "B",
                "email": "DUP@example.com",
                "password": "secret123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_login_ok_and_logout(self):
        make_user(email="u@example.com")
        response = self.client.post(
            reverse("users:login"), {"email": "u@example.com", "password": "pass12345"}
        )
        self.assertRedirects(
            response, reverse("projects:list"), fetch_redirect_response=False
        )
        self.assertIn("_auth_user_id", self.client.session)
        self.client.get(reverse("users:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_wrong_password(self):
        make_user(email="u@example.com")
        response = self.client.post(
            reverse("users:login"), {"email": "u@example.com", "password": "bad"}
        )
        self.assertContains(response, "Неверный имейл или пароль")

    def test_pages_require_login(self):
        for name in ("users:edit_profile", "users:change_password"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/users/login/", response["Location"])

    def test_change_password(self):
        user = make_user()
        self.client.force_login(user)
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "pass12345",
                "new_password1": "newpass98765",
                "new_password2": "newpass98765",
            },
        )
        self.assertRedirects(response, reverse("users:detail", args=[user.pk]))
        user.refresh_from_db()
        self.assertTrue(user.check_password("newpass98765"))

    def test_change_password_wrong_old(self):
        self.client.force_login(make_user())
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "wrong",
                "new_password1": "newpass98765",
                "new_password2": "newpass98765",
            },
        )
        self.assertEqual(response.status_code, 200)


class ProfileTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.client.force_login(self.user)
        self.url = reverse("users:edit_profile")
        self.data = {
            "name": "Анна",
            "surname": "Новая",
            "about": "Привет",
            "phone": "",
            "github_url": "",
        }

    def test_profile_page_visible_to_guest(self):
        self.client.logout()
        self.assertContains(
            self.client.get(reverse("users:detail", args=[self.user.pk])), "Анна"
        )

    def test_edit_ok_and_phone_normalized(self):
        self.data["phone"] = "89991234567"
        self.data["github_url"] = "https://github.com/anna"
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse("users:detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "+79991234567")
        self.assertEqual(self.user.surname, "Новая")

    def test_bad_phone_format(self):
        self.data["phone"] = "12345"
        self.assertEqual(self.client.post(self.url, self.data).status_code, 200)

    def test_phone_unique_across_formats(self):
        make_user(email="o@example.com", phone="+79991234567")
        self.data["phone"] = "89991234567"
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.phone)

    def test_github_must_be_github(self):
        self.data["github_url"] = "https://example.com/anna"
        self.assertEqual(self.client.post(self.url, self.data).status_code, 200)
        self.data["github_url"] = "not a url"
        self.assertEqual(self.client.post(self.url, self.data).status_code, 200)


class UserListTests(TestCase):
    def test_pagination_and_order(self):
        for i in range(13):
            make_user(email=f"u{i}@example.com", name=f"U{i}")
        response = self.client.get(reverse("users:list"))
        self.assertEqual(len(response.context["page_obj"]), 12)
        self.assertEqual(response.context["page_obj"][0].email, "u12@example.com")
        self.assertEqual(
            len(self.client.get(reverse("users:list") + "?page=2").context["page_obj"]),
            1,
        )

    def test_filter_by_skill(self):
        py = Skill.objects.create(name="C++")
        Skill.objects.create(name="Go")
        with_skill = make_user(email="a@example.com")
        with_skill.skills.add(py)
        make_user(email="b@example.com")
        response = self.client.get(reverse("users:list"), {"skill": "C++"})
        self.assertEqual(list(response.context["participants"]), [with_skill])
        self.assertEqual(response.context["active_skill"], "C++")
        self.assertEqual(response.context["all_skills"], ["C++", "Go"])
        self.assertContains(response, "?skill=C%2B%2B")
        self.assertContains(response, "Сбросить")


class SkillApiTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.other = make_user(email="o@example.com")
        self.client.force_login(self.user)

    def post(self, url, payload):
        return self.client.post(
            url, json.dumps(payload), content_type="application/json"
        )

    def add_url(self, user=None):
        return reverse("users:skill_add", args=[(user or self.user).pk])

    def test_autocomplete_limit_order_and_prefix(self):
        for i in range(12):
            Skill.objects.create(name=f"Py{i:02d}")
        Skill.objects.create(name="Other")
        data = self.client.get(reverse("users:skills"), {"q": "py"}).json()
        self.assertEqual(len(data), 10)
        self.assertEqual([s["name"] for s in data], sorted(s["name"] for s in data))
        self.assertEqual(set(data[0]), {"id", "name"})

    def test_add_new_skill(self):
        data = self.post(self.add_url(), {"name": "Rust"}).json()
        self.assertTrue(data["created"])
        self.assertTrue(data["added"])
        self.assertEqual(data["skill_id"], Skill.objects.get(name="Rust").pk)
        self.assertTrue(self.user.skills.filter(name="Rust").exists())

    def test_add_existing_by_id_and_duplicate(self):
        skill = Skill.objects.create(name="Go")
        first = self.post(self.add_url(), {"skill_id": skill.pk}).json()
        self.assertEqual((first["created"], first["added"]), (False, True))
        second = self.post(self.add_url(), {"skill_id": skill.pk}).json()
        self.assertEqual((second["created"], second["added"]), (False, False))

    def test_add_by_name_reuses_existing_case_insensitive(self):
        skill = Skill.objects.create(name="Python")
        data = self.post(self.add_url(), {"name": "python"}).json()
        self.assertEqual(data["skill_id"], skill.pk)
        self.assertFalse(data["created"])
        self.assertEqual(Skill.objects.count(), 1)

    def test_cannot_edit_foreign_profile(self):
        self.assertEqual(
            self.post(self.add_url(self.other), {"name": "X"}).status_code, 403
        )

    def test_anonymous_cannot_add(self):
        self.client.logout()
        self.assertEqual(self.post(self.add_url(), {"name": "X"}).status_code, 401)

    def test_add_requires_param(self):
        self.assertEqual(self.post(self.add_url(), {}).status_code, 400)

    def test_remove(self):
        skill = Skill.objects.create(name="Go")
        self.user.skills.add(skill)
        url = reverse("users:skill_remove", args=[self.user.pk, skill.pk])
        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertFalse(self.user.skills.exists())
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_remove_foreign_forbidden(self):
        skill = Skill.objects.create(name="Go")
        self.other.skills.add(skill)
        url = reverse("users:skill_remove", args=[self.other.pk, skill.pk])
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(self.other.skills.exists())
