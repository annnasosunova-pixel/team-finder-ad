from django.test import TestCase
from django.urls import reverse

from projects.models import Project
from users.models import User


def make_user(email):
    return User.objects.create_user(
        email=email, password="pass12345", name="Имя", surname="Фамилия"
    )


class ProjectListTests(TestCase):
    def test_root_redirects_to_list(self):
        self.assertRedirects(
            self.client.get("/"),
            reverse("projects:list"),
            fetch_redirect_response=False,
        )

    def test_pagination_12_newest_first(self):
        owner = make_user("o@example.com")
        for i in range(13):
            Project.objects.create(name=f"P{i}", owner=owner)
        page1 = self.client.get(reverse("projects:list")).context["page_obj"]
        self.assertEqual(len(page1), 12)
        self.assertEqual(page1[0].name, "P12")
        page2 = self.client.get(reverse("projects:list") + "?page=2").context[
            "page_obj"
        ]
        self.assertEqual([p.name for p in page2], ["P0"])

    def test_create_button_only_for_authenticated(self):
        Project.objects.create(name="P", owner=make_user("o@example.com"))
        self.assertNotContains(
            self.client.get(reverse("projects:list")), "Создать проект"
        )
        self.client.force_login(User.objects.get())
        self.assertContains(self.client.get(reverse("projects:list")), "Создать проект")


class ProjectFormsTests(TestCase):
    def setUp(self):
        self.owner = make_user("o@example.com")
        self.client.force_login(self.owner)
        self.data = {
            "name": "Мой проект",
            "description": "Описание",
            "github_url": "https://github.com/me/repo",
            "status": "open",
        }

    def test_create_sets_owner_and_participant(self):
        response = self.client.post(reverse("projects:create"), self.data)
        project = Project.objects.get()
        self.assertRedirects(response, reverse("projects:detail", args=[project.pk]))
        self.assertEqual(project.owner, self.owner)
        self.assertEqual(list(project.participants.all()), [self.owner])

    def test_create_requires_login(self):
        self.client.logout()
        response = self.client.post(reverse("projects:create"), self.data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Project.objects.count(), 0)

    def test_name_required_and_github_validated(self):
        self.data["name"] = ""
        self.assertEqual(
            self.client.post(reverse("projects:create"), self.data).status_code, 200
        )
        self.data.update(name="X", github_url="https://example.com/x")
        self.assertEqual(
            self.client.post(reverse("projects:create"), self.data).status_code, 200
        )
        self.assertEqual(Project.objects.count(), 0)

    def test_edit_prefilled_and_saved(self):
        project = Project.objects.create(name="Old", owner=self.owner)
        url = reverse("projects:edit", args=[project.pk])
        response = self.client.get(url)
        self.assertTrue(response.context["is_edit"])
        self.assertEqual(response.context["form"].initial["name"], "Old")
        self.data["name"] = "New"
        self.assertRedirects(
            self.client.post(url, self.data),
            reverse("projects:detail", args=[project.pk]),
        )
        project.refresh_from_db()
        self.assertEqual(project.name, "New")

    def test_edit_forbidden_for_stranger_allowed_for_admin(self):
        project = Project.objects.create(name="Old", owner=self.owner)
        url = reverse("projects:edit", args=[project.pk])
        self.client.force_login(make_user("s@example.com"))
        self.assertEqual(self.client.get(url).status_code, 403)
        admin = User.objects.create_superuser(
            "admin@example.com", "pass12345", name="A", surname="B"
        )
        self.client.force_login(admin)
        self.assertEqual(self.client.get(url).status_code, 200)


class ProjectActionsTests(TestCase):
    def setUp(self):
        self.owner = make_user("o@example.com")
        self.other = make_user("x@example.com")
        self.project = Project.objects.create(name="P", owner=self.owner)
        self.project.participants.add(self.owner)
        self.complete = reverse("projects:complete", args=[self.project.pk])
        self.toggle = reverse("projects:toggle_participate", args=[self.project.pk])

    def test_detail_open_for_guest(self):
        self.assertContains(
            self.client.get(reverse("projects:detail", args=[self.project.pk])),
            "Участники проекта",
        )

    def test_owner_sees_edit_and_complete_buttons(self):
        self.client.force_login(self.owner)
        html = self.client.get(
            reverse("projects:detail", args=[self.project.pk])
        ).content.decode()
        self.assertIn("complete-project-btn", html)
        self.assertIn(f"/projects/{self.project.pk}/edit", html)

    def test_complete_by_owner(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.complete)
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(self.client.post(self.complete).status_code, 400)

    def test_complete_by_stranger_or_guest(self):
        self.assertEqual(self.client.post(self.complete).status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.complete).status_code, 403)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "open")

    def test_complete_get_not_allowed(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.complete).status_code, 405)

    def test_toggle_participate(self):
        self.client.force_login(self.other)
        self.assertTrue(self.client.post(self.toggle).json()["participant"])
        self.assertTrue(self.project.participants.filter(pk=self.other.pk).exists())
        self.assertFalse(self.client.post(self.toggle).json()["participant"])
        self.assertFalse(self.project.participants.filter(pk=self.other.pk).exists())

    def test_toggle_requires_auth(self):
        self.assertEqual(self.client.post(self.toggle).status_code, 401)

    def test_owner_cannot_leave(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.toggle).status_code, 400)
        self.assertTrue(self.project.participants.filter(pk=self.owner.pk).exists())
