"""Opt-in real Chromium tests; the dedicated CI browser job requires this suite."""
import os
from unittest import skipUnless
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse


@skipUnless(os.environ.get("KS_TEST_BROWSER") == "1", "run in the dedicated Chromium job")
class NoteBrowserTests(StaticLiveServerTestCase):
    def setUp(self):
        super().setUp()
        # Seed synchronously before Playwright starts its browser event loop.
        get_user_model().objects.create_user("test-owner", password="browser-fixture")
        from notes.services import create_note
        if self._testMethodName == "test_validation_draft_repair_search_and_pagination":
            for i in range(25):
                create_note(title=f"Project sample {i}", content="")
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        self.addCleanup(self.browser.close)

    def visit_as_owner(self, js=True):
        context = self.browser.new_context(java_script_enabled=js)
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(self.live_server_url + reverse("accounts:login"))
        page.get_by_label("Username").fill("test-owner")
        page.get_by_label("Password").fill("browser-fixture")
        page.get_by_role("button", name="Login").click()
        page.wait_for_url("**" + reverse("accounts:profile"))
        return page

    def test_validation_draft_repair_search_and_pagination(self):
        from playwright.sync_api import expect
        page = self.visit_as_owner()
        page.goto(self.live_server_url + reverse("notes:create"))
        self.assertTrue(page.evaluate("Boolean(window.htmx)"))
        page.get_by_label("Title", exact=True).fill("   ")
        page.get_by_label("Content").fill("My unsaved draft")
        page.get_by_role("button", name="Create note").click()
        expect(page.locator("#note-form-card .field-error")).to_be_visible()
        expect(page.get_by_label("Content")).to_have_value("My unsaved draft")
        page.get_by_label("Title", exact=True).fill("Demo")
        page.get_by_role("button", name="Create note").click()
        page.wait_for_url("**" + reverse("notes:detail", args=["demo"]))
        page.get_by_role("link", name="Edit note").click()
        page.get_by_label("Title", exact=True).fill("   ")
        page.get_by_label("Content").fill("Revised draft")
        page.get_by_role("button", name="Save note").click()
        expect(page.locator("#note-form-card .field-error")).to_be_visible()
        expect(page.get_by_label("Content")).to_have_value("Revised draft")
        page.get_by_label("Title", exact=True).fill("Project note")
        page.get_by_role("button", name="Save note").click()
        page.wait_for_url("**" + reverse("notes:detail", args=["demo"]))
        url = reverse("search:results")
        page.goto(self.live_server_url + url)
        requests = []
        page.on("request", lambda r: requests.append(r.url) if urlparse(r.url).path == url else None)
        page.get_by_label("Search", exact=True).fill("Project")
        expect(page.get_by_text("Page 1 of 2")).to_be_visible()
        page.get_by_role("link", name="Next").click()
        expect(page.get_by_text("Page 2 of 2")).to_be_visible()
        self.assertIn("query=Project", page.url)
        requests.clear()
        # Submitting during the debounce window must not issue a second GET.
        page.get_by_label("Search", exact=True).fill("Project note")
        page.get_by_role("button", name="Search").click()
        expect(page.locator("#search-results h2 a")).to_have_text("Project note")
        page.wait_for_timeout(500)
        self.assertEqual(len(requests), 1, requests)
        page.goto(self.live_server_url + url + "?query=" + "a" * 201)
        expect(page.get_by_role("alert")).to_contain_text("200")

    def test_plain_form_submit_and_invalid_bookmark(self):
        from playwright.sync_api import expect

        page = self.visit_as_owner(js=False)
        page.goto(self.live_server_url + reverse("notes:create"))
        page.get_by_label("Title", exact=True).fill("   ")
        page.get_by_role("button", name="Create note").click()
        expect(page.locator(".field-error")).to_be_visible()
        page.goto(self.live_server_url + reverse("search:results") + "?query=" + "a" * 201)
        expect(page.get_by_role("alert")).to_contain_text("200")
