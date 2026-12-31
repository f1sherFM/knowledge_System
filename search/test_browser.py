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
        if self._testMethodName == "test_workbench_responsive_navigation_and_capture":
            from notes.models import Note
            self.ux_long = create_note(title="X" * 255, content="Y" * 500, tags_input="knowledge")
            self.ux_target = create_note(title="Durable links", content="Keep knowledge connected.", tags_input="architecture")
            self.ux_hub = create_note(
                title="Architecture workbench", note_type=Note.NoteType.HUB,
                content="A starting point for the system.\n\nRead [[Durable links]] before changing contracts.",
                is_pinned=True, tags_input="architecture, backend",
            )
            create_note(title="Design constraints", content="Keep interactions native; enhance progressively with HTMX.", tags_input="architecture, ux")
            create_note(title="Reading notes: quiet interfaces", content="Use typography and useful content rather than decorative chrome.", tags_input="design")
            create_note(title="Building reliable search", content="Keep retrieval bounded, predictable, and accessible.", tags_input="backend, django")
            create_note(title="Testing integration boundaries", content="Verify configured URLs, owner permissions and no leaked payloads.", tags_input="backend, security")
            create_note(title="Notes on product decisions", content="Capture a thought while it is fresh; connect it later.", is_pinned=True)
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
        # Dispatch input and submit in the same browser turn so a slow CI
        # worker cannot let the 300 ms debounce expire before the click.
        # Submitting *within* that window must still issue exactly one GET.
        page.locator("form[role=search]").evaluate("""form => {
            const input = form.querySelector('#id_query');
            input.value = 'Project note';
            input.dispatchEvent(new Event('input', {bubbles: true}));
            form.querySelector('button[type=submit]').click();
        }""")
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
        page.get_by_label("Title", exact=True).fill("Plain capture")
        page.get_by_label("Content").fill("Native form works without JavaScript.")
        page.get_by_role("button", name="Create note").click()
        page.wait_for_url("**" + reverse("notes:detail", args=["plain-capture"]))
        expect(page.get_by_role("heading", name="Plain capture")).to_be_visible()
        page.goto(self.live_server_url + reverse("search:results") + "?query=" + "a" * 201)
        expect(page.get_by_role("alert")).to_contain_text("200")

    def test_workbench_responsive_navigation_and_capture(self):
        import os
        from pathlib import Path
        from playwright.sync_api import expect
        target, hub = self.ux_target, self.ux_hub
        page = self.visit_as_owner()
        screenshot_dir = os.environ.get("KS_UX_SCREENSHOTS")
        if screenshot_dir:
            Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        cases = [("home", reverse("dashboard:home")), ("library", reverse("notes:list")),
                 ("reading", reverse("notes:detail", args=[hub.slug])), ("editor", reverse("notes:edit", args=[hub.slug])),
                 ("search", reverse("search:results") + "?query=architecture"), ("long-reading", reverse("notes:detail", args=[self.ux_long.slug]))]
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for label, path in cases:
                with self.subTest(width=width, page=label):
                    page.goto(self.live_server_url + path)
                    expect(page.locator(".ecosystem-switcher a[aria-current=page]")).to_have_count(1)
                    expect(page.get_by_role("main")).to_be_visible()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"overflow: {width} {label}")
                    if screenshot_dir and width in (390, 1440) and label in ("home", "reading", "editor"):
                        page.screenshot(path=str(Path(screenshot_dir) / f"ks-{label}-{width}.png"), full_page=True)
        page.goto(self.live_server_url + reverse("dashboard:home"))
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.get_by_role("main")).to_be_focused()
        page.get_by_label("Find anything in your notebook").fill("Durable links")
        page.get_by_role("button", name="Search", exact=True).click()
        expect(page.locator("#search-results h2 a").first).to_be_visible()
        page.goto(self.live_server_url + reverse("notes:detail", args=[hub.slug]))
        page.locator(".wiki-link").click()
        page.wait_for_url("**" + reverse("notes:detail", args=[target.slug]))
        page.goto(self.live_server_url + reverse("notes:create"))
        page.get_by_label("Title", exact=True).fill("Quick thought")
        page.get_by_label("Content").fill("capture connect revisit")
        expect(page.locator("[data-content-count]")).to_have_text("3 words")
        page.get_by_label("Pin to working set").check()
        page.get_by_role("button", name="Create note").click()
        page.wait_for_url("**" + reverse("notes:detail", args=["quick-thought"]))
        expect(page.get_by_role("heading", name="Quick thought")).to_be_visible()
