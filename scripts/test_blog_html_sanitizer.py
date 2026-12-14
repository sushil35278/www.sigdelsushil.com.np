import unittest

from scripts.blog_html_sanitizer import sanitize_blog_html


class BlogHTMLSanitizerTests(unittest.TestCase):
    def test_removes_active_content_and_keeps_safe_formatting(self):
        source = (
            '<p>Safe <strong>text</strong></p>'
            '<script>alert(1)</script>'
            '<img src="x" onerror="alert(2)">'
            '<a href="javascript:alert(3)" onclick="alert(4)">unsafe</a>'
            '<a href="https://example.com">source</a>'
        )

        result = sanitize_blog_html(source)

        self.assertIn("<p>Safe <strong>text</strong></p>", result)
        self.assertIn('<a href="https://example.com">source</a>', result)
        self.assertNotIn("<script", result.lower())
        self.assertNotIn("<img", result.lower())
        self.assertNotIn("alert(", result.lower())
        self.assertNotIn("onclick", result.lower())
        self.assertNotIn("onerror", result.lower())

    def test_escapes_text_and_rejects_protocol_relative_links(self):
        result = sanitize_blog_html('<p>&lt;hello&gt; &amp; text</p><a href="//example.com">link</a>')

        self.assertIn("&lt;hello&gt; &amp; text", result)
        self.assertNotIn('href="//example.com"', result)


if __name__ == "__main__":
    unittest.main()
