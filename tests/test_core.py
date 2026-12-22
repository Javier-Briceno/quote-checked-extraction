import contextlib
import io
import sys
import unittest
import urllib.error
import urllib.request
from unittest import mock

import pages
import run
from check import quote_status
from merge import merge
from to_text import html_to_text


def field(value, quote):
    return {"value": value, "quote": quote}


class CheckTest(unittest.TestCase):
    def test_invented_quote_is_not_found(self):
        self.assertEqual(quote_status(field("yes", "We collect bikes."), "We repair bikes."), "not found")

    def test_different_whitespace_and_case_still_match(self):
        self.assertEqual(quote_status(field("yes", "motor  repair for\ne-bikes"),
                                      "Motor repair\n for e-bikes"), "ok")

    def test_changed_word_does_not_match(self):
        self.assertEqual(quote_status(field("18:00", "Open until 18:00"), "Open until 17:00"), "not found")

    def test_value_without_quote_is_rejected(self):
        for quote in (None, "", "   "):
            self.assertEqual(quote_status(field("yes", quote), "text"), "not found")

    def test_no_value_is_empty(self):
        self.assertEqual(quote_status(field(None, None), "text"), "empty")


class MergeTest(unittest.TestCase):
    texts = {"home": "Open 9 to 18", "contact": "Open 9 to 18\nOpen 10 to 17"}

    def run_merge(self, home, contact):
        return merge({"home": {"hours": home}, "contact": {"hours": contact}}, self.texts, ("hours",))

    def test_same_value_on_two_pages_keeps_both_sources(self):
        result, rejected = self.run_merge(field("9 to 18", "Open 9 to 18"), field("9  TO 18", "Open 9 to 18"))
        self.assertEqual(result["hours"]["status"], "accepted")
        self.assertEqual([s["page"] for s in result["hours"]["sources"]], ["home", "contact"])
        self.assertEqual(rejected, [])

    def test_contradictory_values_give_no_value(self):
        result, _ = self.run_merge(field("9 to 18", "Open 9 to 18"), field("10 to 17", "Open 10 to 17"))
        self.assertEqual(result["hours"]["status"], "conflict")
        self.assertIsNone(result["hours"]["value"])
        self.assertEqual(len(result["hours"]["candidates"]), 2)

    def test_quote_from_another_page_is_rejected(self):
        result, rejected = self.run_merge(field("10 to 17", "Open 10 to 17"), field(None, None))
        self.assertEqual(result["hours"]["status"], "missing")
        self.assertEqual(rejected[0]["page"], "home")

    def test_empty_page(self):
        result, rejected = merge({"home": {"hours": field("9 to 18", "Open 9 to 18")}},
                                 {"home": html_to_text("")}, ("hours",))
        self.assertEqual(result["hours"]["status"], "missing")
        self.assertEqual(len(rejected), 1)


class TextTest(unittest.TestCase):
    def test_skips_script_style_and_navigation(self):
        page = "<nav>Menu</nav><style>p{}</style><script>var a;</script><p>Caf&eacute;&nbsp; open</p>"
        self.assertEqual(html_to_text(page), "Café open")

    def test_blocks_become_lines_and_inline_tags_do_not(self):
        self.assertEqual(html_to_text("<p>Open <b>daily</b></p><p>Closed</p>"), "Open daily\nClosed")

    def test_empty_page(self):
        self.assertEqual(html_to_text("<html><body>  </body></html>"), "")


class BlankValueTest(unittest.TestCase):
    def test_value_of_spaces_counts_as_empty(self):
        self.assertEqual(quote_status(field("  ", "We repair bikes."), "We repair bikes."), "empty")


class RedirectTest(unittest.TestCase):
    def redirect(self, target):
        request = urllib.request.Request("https://example.com/")
        return pages.SameSiteRedirects().redirect_request(request, None, 302, "Found", {}, target)

    def test_other_site_is_refused(self):
        with self.assertRaises(urllib.error.URLError):
            self.redirect("https://example.org/")

    def test_same_site_with_www_is_followed(self):
        self.assertEqual(self.redirect("https://www.example.com/home").full_url, "https://www.example.com/home")


class ExampleTest(unittest.TestCase):
    def test_recorded_example_rejects_the_invented_quote(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["run.py"]), contextlib.redirect_stdout(out):
            run.main()
        self.assertIn("rejected: pickup_service on about", out.getvalue())
        self.assertIn("pickup_service: missing", out.getvalue())
        self.assertIn("opening_hours: conflict", out.getvalue())


if __name__ == "__main__":
    unittest.main()
