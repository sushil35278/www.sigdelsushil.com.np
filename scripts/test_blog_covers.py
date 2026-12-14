import unittest

from scripts.generate_blog_covers import _topic_art


class BlogCoverTests(unittest.TestCase):
    def test_artwork_varies_with_article_topic(self):
        topics = [
            "AI inference model routing",
            "frontend component state management",
            "WASM component runtime",
            "local-first data architecture",
        ]

        artwork = [_topic_art(topic) for topic in topics]

        self.assertEqual(len(set(artwork)), len(topics))


if __name__ == "__main__":
    unittest.main()
