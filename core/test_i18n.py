"""Language preference, catalog, owner privacy and complete note workflow."""

from gettext import GNUTranslations
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from notes.models import Note
from notes.services import create_note


@override_settings(NANDE_OWNER_USERNAME="owner")
class LocalizationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user("owner", password="fixture")
        cls.target = create_note(title="User Content", content="Original words.")
        cls.hub = create_note(
            title="Русская заметка", content="[[User Content]]", note_type=Note.NoteType.HUB,
            tags_input="architecture", is_pinned=True,
        )

    def test_guest_login_and_switch_from_query_preserves_next(self):
        login = reverse("accounts:login")
        client = Client(enforce_csrf_checks=True)
        page = client.get(login + "?lang=ru&next=%2Fnotes%2F")
        self.assertContains(page, 'lang="ru"')
        self.assertContains(page, "Войдите в личное пространство знаний.")
        self.assertContains(page, "Имя пользователя")
        self.assertIn("Cookie", page.headers["Vary"])
        self.assertEqual(client.cookies[settings.LANGUAGE_COOKIE_NAME].value, "ru")
        self.assertContains(page, 'value="/accounts/login/?next=%2Fnotes%2F"')
        switch = reverse("nande-set-language")
        self.assertEqual(client.post(switch, {"language": "en"}).status_code, 403)
        self.assertEqual(client.get(switch).status_code, 405)
        data = {"language": "en", "next": login + "?lang=ru&next=%2Fnotes%2F", "csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        response = client.post(switch, data)
        self.assertRedirects(response, login + "?next=%2Fnotes%2F")
        self.assertContains(client.get(login), "Sign in to your private knowledge workspace.")
        data.update(language="fr")
        self.assertEqual(client.post(switch, data).status_code, 400)
        self.assertEqual(client.cookies[settings.LANGUAGE_COOKIE_NAME].value, "en")
        data.update(language="ru", next="https://elsewhere.invalid/notes/")
        self.assertEqual(client.post(switch, data).headers["Location"], "/")
        self.assertContains(client.get(login), "Войдите в личное пространство знаний.")
        # Language selection never bypasses owner access.
        self.assertEqual(client.get(reverse("notes:list")).status_code, 302)

    def test_owner_routes_plural_filters_and_machine_api(self):
        self.client.force_login(self.owner)
        self.client.get(reverse("dashboard:home") + "?lang=ru")
        tests = [
            ("dashboard:home", [], "Ваше пространство знаний"),
            ("notes:list", [], "2 заметки · Сначала новые"),
            ("notes:hub_list", [], "1 тематический узел"),
            ("notes:detail", [self.hub.slug], "Обратные ссылки"),
            ("notes:edit", [self.hub.slug], "Сохранить заметку"),
            ("notes:create", [], "Закрепить в рабочей подборке"),
            ("tags:detail", ["architecture"], "1 заметка · Недавно обновлённые"),
            ("accounts:profile", [], "Информация о себе пока не добавлена."),
        ]
        for route, args, expected in tests:
            with self.subTest(route=route):
                response = self.client.get(reverse(route, args=args))
                self.assertContains(response, expected)
                self.assertContains(response, 'lang="ru"')
        detail = self.client.get(reverse("notes:detail", args=[self.hub.slug]))
        self.assertContains(detail, "[[User Content]]")
        search = self.client.get(reverse("search:results"), {"query": "User Content"}, headers={"HX-Request": "true"})
        self.assertContains(search, "2 результата по запросу «User Content»")
        self.assertNotContains(search, "<html")
        # Language links retain configured destinations, not note/search/user data.
        apps = detail.context["ecosystem_localized_apps"]
        for app in apps:
            with self.subTest(app=app["id"]):
                self.assertEqual(parse_qs(urlsplit(app["url"]).query)["lang"], ["ru"])
                self.assertNotIn("User Content", app["url"])
        with self.settings(NANDE_SUMMARY_TOKEN="fixture-token"):
            response = self.client.get(reverse("ecosystem-summary") + "?lang=ru", headers={"Authorization": "Bearer fixture-token"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["metrics"][0]["label"], "Notes")
            self.assertEqual(response.json()["recent_items"][0]["detail"], "Hub")
            self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)
        self.assertContains(self.client.get(reverse("notes:list") + "?lang=en"), "2 notes · Newest first")

    def test_localized_validation_messages_and_stale_edit_keep_draft(self):
        self.client.force_login(self.owner)
        self.client.get(reverse("notes:create") + "?lang=ru")
        bad = self.client.post(reverse("notes:create"), {
            "title": "", "content": "Черновик", "note_type": "standard", "tags_input": "x" * 81,
        }, headers={"HX-Request": "true"})
        self.assertContains(bad, "Длина каждого тега не должна превышать 80 символов.")
        self.assertContains(bad, "Черновик")
        self.assertNotContains(bad, "<html")
        edit = reverse("notes:edit", args=[self.target.slug])
        token = self.client.get(edit).context["form"]["edit_token"].value()
        payload = {"title": self.target.title, "content": "New version", "note_type": "standard", "tags_input": "", "edit_token": token}
        success = self.client.post(edit, payload, headers={"HX-Request": "true"})
        self.assertEqual(success.status_code, 204)
        self.assertContains(self.client.get(reverse("notes:detail", args=[self.target.slug])), "Заметка обновлена.")
        payload["content"] = "Outdated draft"
        conflict = self.client.post(edit, payload)
        self.assertContains(conflict, "Ваш черновик ниже, он не сохранён.", status_code=409)
        self.assertContains(conflict, "Outdated draft", status_code=409)
        self.target.refresh_from_db()
        self.assertEqual(self.target.content, "New version")

    def test_catalog_plurals_and_english_fallback(self):
        catalog_path = Path(settings.BASE_DIR) / "locale" / "ru" / "LC_MESSAGES" / "django.mo"
        with catalog_path.open("rb") as stream:
            catalog = GNUTranslations(stream)
        for count, expected in ((1, "заметка"), (2, "заметки"), (5, "заметок"), (21, "заметка"), (22, "заметки"), (11, "заметок")):
            msg = catalog.ngettext("%(count)s note · Newest first", "%(count)s notes · Newest first", count)
            self.assertIn(expected, msg)
        with translation.override("en"):
            self.assertEqual(translation.gettext("Save note"), "Save note")
        with translation.override("ru"):
            self.assertEqual(translation.gettext("Save note"), "Сохранить заметку")
