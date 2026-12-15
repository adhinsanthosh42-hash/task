from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Task

User = get_user_model()
PASSWORD = "S3cure-pass-987"


def task_payload(**overrides):
    data = {
        "title": "Write report",
        "description": "Quarterly report",
        "due_date": "2026-12-31",
        "status": "pending",
    }
    data.update(overrides)
    return data


class AuthTests(APITestCase):
    def test_register_and_login(self):
        res = self.client.post(
            reverse("register"), {"username": "alice", "password": PASSWORD}
        )
        self.assertEqual(res.status_code, 201)
        self.assertNotIn("password", res.data)
        self.assertTrue(User.objects.get(username="alice").check_password(PASSWORD))

        res = self.client.post(
            reverse("api-login"), {"username": "alice", "password": PASSWORD}
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)

    def test_register_rejects_weak_password(self):
        res = self.client.post(
            reverse("register"), {"username": "bob", "password": "123"}
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.data)

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user("alice", password=PASSWORD)
        res = self.client.post(
            reverse("register"), {"username": "alice", "password": PASSWORD}
        )
        self.assertEqual(res.status_code, 400)

    def test_login_wrong_password(self):
        User.objects.create_user("alice", password=PASSWORD)
        res = self.client.post(
            reverse("api-login"), {"username": "alice", "password": "nope"}
        )
        self.assertEqual(res.status_code, 400)

    def test_tasks_require_authentication(self):
        self.assertEqual(self.client.get(reverse("task-list-create")).status_code, 401)
        self.assertEqual(
            self.client.post(reverse("task-list-create"), task_payload()).status_code,
            401,
        )


class TaskTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password=PASSWORD)
        self.other = User.objects.create_user("mallory", password=PASSWORD)
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def detail(self, task):
        return reverse("task-detail", args=[task.id])

    def make(self, user=None, **kw):
        return Task.objects.create(user=user or self.user, **task_payload(**kw))

    def test_create_assigns_current_user(self):
        res = self.client.post(
            reverse("task-list-create"), task_payload(user=self.other.id), format="json"
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Task.objects.get(id=res.data["id"]).user, self.user)

    def test_create_validation(self):
        url = reverse("task-list-create")
        self.assertEqual(self.client.post(url, {}, format="json").status_code, 400)
        res = self.client.post(url, task_payload(status="bogus"), format="json")
        self.assertEqual(res.status_code, 400)
        res = self.client.post(url, task_payload(due_date="not-a-date"), format="json")
        self.assertEqual(res.status_code, 400)

    def test_status_defaults_to_pending(self):
        data = task_payload()
        del data["status"]
        res = self.client.post(reverse("task-list-create"), data, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["status"], "pending")

    def test_list_only_own_tasks_ordered_by_due_date(self):
        late = self.make(title="late", due_date="2027-01-01")
        early = self.make(title="early", due_date="2026-01-01")
        self.make(user=self.other, title="secret")
        res = self.client.get(reverse("task-list-create"))
        self.assertEqual([t["id"] for t in res.data], [early.id, late.id])

    def test_list_filter_by_status(self):
        self.make(title="a", status="pending")
        done = self.make(title="b", status="completed")
        url = reverse("task-list-create")
        res = self.client.get(url, {"status": "completed"})
        self.assertEqual([t["id"] for t in res.data], [done.id])
        self.assertEqual(self.client.get(url, {"status": "zzz"}).status_code, 400)

    def test_retrieve_update_delete_own_task(self):
        task = self.make()
        self.assertEqual(self.client.get(self.detail(task)).status_code, 200)

        res = self.client.patch(self.detail(task), {"status": "in_progress"}, format="json")
        self.assertEqual(res.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.status, "in_progress")

        res = self.client.put(
            self.detail(task), task_payload(title="New", status="completed"), format="json"
        )
        self.assertEqual(res.status_code, 200)
        task.refresh_from_db()
        self.assertEqual((task.title, task.status), ("New", "completed"))

        self.assertEqual(self.client.put(self.detail(task), {}, format="json").status_code, 400)

        self.assertEqual(self.client.delete(self.detail(task)).status_code, 204)
        self.assertFalse(Task.objects.filter(id=task.id).exists())

    def test_cannot_touch_other_users_tasks(self):
        task = self.make(user=self.other)
        url = self.detail(task)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"title": "x"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(Task.objects.filter(id=task.id).exists())

    def test_cannot_reassign_task_owner(self):
        task = self.make()
        self.client.patch(self.detail(task), {"user": self.other.id}, format="json")
        task.refresh_from_db()
        self.assertEqual(task.user, self.user)
