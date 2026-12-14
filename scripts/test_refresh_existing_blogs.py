import unittest

from scripts.refresh_existing_blogs import replace_article_body


class ExistingBlogRefreshTests(unittest.TestCase):
    def test_replaces_only_article_content_and_sanitizes_generated_html(self):
        document = (
            '<title>Example | Sushil Sigdel</title>'
            '<article class="blog-body"><p>Old copy</p></article>'
            '<footer>Keep this footer</footer>'
        )

        result = replace_article_body(
            document,
            '<h3>New section</h3><script>alert(1)</script><p onclick="alert(2)">Safe body</p>',
        )

        self.assertIn("<title>Example | Sushil Sigdel</title>", result)
        self.assertIn("<h3>New section</h3>", result)
        self.assertIn("<p>Safe body</p>", result)
        self.assertIn("<footer>Keep this footer</footer>", result)
        self.assertNotIn("<script", result.lower())
        self.assertNotIn("onclick", result.lower())
        self.assertNotIn("alert(", result.lower())

    def test_replaces_legacy_blog_detail_body(self):
        document = (
            '<div class="blog-detail-content"><p>Old copy</p></div>'
            '<div class="border-first-button">Back to blogs</div>'
        )

        result = replace_article_body(document, "<h3>New section</h3><p>New copy</p>")

        self.assertIn('<div class="blog-detail-content">\n<h3>New section</h3><p>New copy</p>\n</div>', result)
        self.assertIn('<div class="border-first-button">Back to blogs</div>', result)


if __name__ == "__main__":
    unittest.main()
