import argparse
import difflib
import hashlib
import html
import json
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path

if __package__:
    from .blog_content_formats import ARTICLE_FORMATS
    from .blog_html_sanitizer import sanitize_blog_html
else:
    from blog_content_formats import ARTICLE_FORMATS
    from blog_html_sanitizer import sanitize_blog_html


ROOT_DIR = Path(__file__).resolve().parents[1]
BLOG_DIR = ROOT_DIR / "blog"
STATE_ID = hashlib.sha256(str(ROOT_DIR).encode("utf-8")).hexdigest()[:12]
DEFAULT_STATE_FILE = Path.home() / ".cache" / "sigdelsushil-blog-refresh" / f"{STATE_ID}.json"
STATE_VERSION = 1
ARTICLE_BODY_PATTERNS = (
    re.compile(r'(<article class="blog-body">)(.*?)(</article>)', re.DOTALL),
    re.compile(
        r'(<div class="blog-detail-content">)(.*?)(</div>\s*(?=<div class="border-first-button"))',
        re.DOTALL,
    ),
)


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _read_article(path):
    document = path.read_text(encoding="utf-8")
    title_match = re.search(r"<title>(.*?)\s*\|\s*Sushil Sigdel(?:\s+Blog)?</title>", document, re.DOTALL)
    summary_match = re.search(r'<meta name="description" content="(.*?)"', document, re.DOTALL)
    category_match = re.search(
        r'<span class="(?:category-tag|category-badge|category)"[^>]*>(.*?)</span>',
        document,
        re.DOTALL,
    )
    body_match = re.search(r'<article class="blog-body">(.*?)</article>', document, re.DOTALL)
    if not body_match:
        body_match = re.search(
            r'<div class="blog-detail-content">(.*?)(?=</div>\s*<div class="border-first-button")',
            document,
            re.DOTALL,
        )
    if not all((title_match, summary_match, category_match, body_match)):
        raise ValueError(f"Could not read article metadata/body from {path}")

    plain_body = re.sub(r"<(script|style)\b.*?</\1>", " ", body_match.group(1), flags=re.IGNORECASE | re.DOTALL)
    plain_body = html.unescape(re.sub(r"<[^>]+>", " ", plain_body))
    plain_body = re.sub(r"\s+", " ", plain_body).strip()
    return {
        "slug": path.stem,
        "path": path,
        "source_sha256": _sha256(document.encode("utf-8")),
        "title": html.unescape(title_match.group(1)).strip(),
        "summary": html.unescape(summary_match.group(1)).strip(),
        "category": html.unescape(re.sub(r"<[^>]+>", "", category_match.group(1))).strip(),
        "source_text": plain_body[:10000],
    }


def _related_titles(article, articles, limit=5):
    stop_words = {"a", "an", "and", "are", "for", "from", "in", "of", "on", "or", "the", "to", "vs", "why"}
    target_words = set(re.findall(r"[a-z0-9]+", article["title"].lower())) - stop_words
    candidates = []
    for other in articles:
        if other["slug"] == article["slug"]:
            continue
        other_words = set(re.findall(r"[a-z0-9]+", other["title"].lower())) - stop_words
        union = target_words | other_words
        overlap = len(target_words & other_words) / len(union) if union else 0
        sequence = difflib.SequenceMatcher(None, article["title"].lower(), other["title"].lower()).ratio()
        candidates.append((overlap * 0.6 + sequence * 0.4, other["title"]))
    candidates.sort(reverse=True)
    return [title for _, title in candidates[:limit]]


def _article_prompt(article, related_titles, editorial_format):
    format_name, format_guidance = editorial_format
    related = "\n".join(f"- {title}" for title in related_titles)
    return f"""
Rewrite the article below as an original, technically useful piece in the editorial format "{format_name}".
Format guidance: {format_guidance}

Article title: {article['title']}
Category: {article['category']}
Existing description: {article['summary']}

Existing article text (unverified; use only to understand the topic, not as evidence):
{article['source_text']}

Avoid overlapping with these related articles. Choose a distinct question, argument, and examples:
{related}

Requirements:
- Write 800-1200 words with at least three meaningful <h3> sections.
- Vary the opening, section flow, and conclusion to fit the chosen format; do not use a generic tips/future-predictions/CTA template.
- Do not claim personal experience or repeat unverified statistics, benchmarks, citations, quotations, or production stories from the existing text.
- Do not invent facts or sources. Use cautious explanations and clearly labeled hypothetical examples where useful.
- Include code, tables, or checklists only when they add concrete value.
- Return only an HTML fragment for the article body. Do not include an <article> wrapper, Markdown fences, or an H1.
""".strip()


def replace_article_body(document, body_html):
    safe_body = sanitize_blog_html(body_html)
    for pattern in ARTICLE_BODY_PATTERNS:
        updated, count = pattern.subn(
            lambda match: f"{match.group(1)}\n{safe_body}\n{match.group(3)}",
            document,
            count=1,
        )
        if count == 1:
            return updated
    raise ValueError("Expected one supported blog article body element")


def _load_state(path):
    if not path.exists():
        return {"version": STATE_VERSION, "articles": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("version") != STATE_VERSION or not isinstance(state.get("articles"), dict):
        raise ValueError(f"Unsupported refresh state file: {path}")
    return state


def _save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        temporary.write(encoded)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def _make_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in your local environment before generating articles.")
    try:
        from google import genai
    except ImportError as error:
        raise RuntimeError("Install google-genai in the local Python environment to generate articles.") from error
    return genai.Client(api_key=api_key)


def _choose_model(client):
    model_names = [
        getattr(model, "name", "")
        for model in client.models.list()
        if "gemini" in getattr(model, "name", "").lower()
    ]
    for preferred in ("gemini-2.0-flash", "gemini-1.5-flash", "flash-latest"):
        for name in model_names:
            if preferred in name.lower():
                return name
    if model_names:
        return model_names[0]
    raise RuntimeError("No Gemini models are available to this API key.")


def _clean_model_response(response):
    text = (response.text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1]).strip()
    return sanitize_blog_html(text)


def _validate_body(body_html, slug):
    plain = html.unescape(re.sub(r"<[^>]+>", " ", body_html))
    word_count = len(re.findall(r"\b[\w'-]+\b", plain))
    if word_count < 750:
        raise ValueError(f"Generated article {slug} is too short ({word_count} words)")
    if len(re.findall(r"<h3(?:\s|>)", body_html, re.IGNORECASE)) < 3:
        raise ValueError(f"Generated article {slug} needs at least three H3 sections")


def _generate(articles, state, state_path, limit):
    client = _make_client()
    model_name = _choose_model(client)
    generated = 0
    for article in articles:
        record = state["articles"].get(article["slug"])
        if record and record.get("written_sha256") == article["source_sha256"]:
            continue
        if record and record.get("source_sha256") != article["source_sha256"]:
            raise ValueError(f"{article['path']} changed since its refresh draft was saved")
        if record and record.get("body_html"):
            continue
        if limit is not None and generated >= limit:
            break

        slug_seed = int(hashlib.sha256(article["slug"].encode("utf-8")).hexdigest()[:8], 16)
        editorial_format = ARTICLE_FORMATS[slug_seed % len(ARTICLE_FORMATS)]
        prompt = _article_prompt(article, _related_titles(article, articles), editorial_format)
        response = client.models.generate_content(model=model_name, contents=prompt)
        body_html = _clean_model_response(response)
        _validate_body(body_html, article["slug"])
        state["articles"][article["slug"]] = {
            "source_sha256": article["source_sha256"],
            "format": editorial_format[0],
            "body_html": body_html,
        }
        _save_state(state_path, state)
        generated += 1
        print(f"Drafted {generated}: {article['title']}")

    print(f"Saved {generated} new drafts; {len(state['articles'])}/{len(articles)} articles have saved drafts.")
    print(f"Checkpoint: {state_path}")


def _atomic_write(path, content):
    original_mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, original_mode)
    os.replace(temporary_path, path)


def _write_articles(articles, state, state_path):
    if len(state["articles"]) < len(articles):
        raise ValueError(
            f"Only {len(state['articles'])}/{len(articles)} drafts are saved; run --generate until complete before --write."
        )

    updates = []
    for article in articles:
        record = state["articles"].get(article["slug"])
        if not record or not record.get("body_html"):
            raise ValueError(f"Missing generated draft for {article['slug']}")
        if record.get("written_sha256") == article["source_sha256"]:
            continue
        if record.get("source_sha256") != article["source_sha256"]:
            raise ValueError(f"{article['path']} changed since its refresh draft was saved")
        current = article["path"].read_text(encoding="utf-8")
        updated = replace_article_body(current, record["body_html"])
        updates.append((article, current, updated, record))

    backup_dir = state_path.parent / f"{state_path.stem}-originals"
    for article, original, updated, record in updates:
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = backup_dir / article["path"].name
        if not backup_path.exists():
            shutil.copy2(article["path"], backup_path)
        record["written_sha256"] = _sha256(updated.encode("utf-8"))
        _save_state(state_path, state)
        _atomic_write(article["path"], updated)
        print(f"Updated {article['path'].relative_to(ROOT_DIR)}")

    print(f"Updated {len(updates)} article pages. Original copies: {backup_dir}")


def main():
    parser = argparse.ArgumentParser(description="Generate resumable, varied content drafts for existing blog articles.")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--generate", action="store_true", help="Generate missing drafts using Gemini and save checkpoints.")
    actions.add_argument("--write", action="store_true", help="Apply all saved drafts after every article has a draft.")
    actions.add_argument("--status", action="store_true", help="Show draft progress without calling an API.")
    parser.add_argument("--limit", type=int, help="Generate at most this many new drafts in one run.")
    parser.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE, help="Checkpoint file path.")
    args = parser.parse_args()
    if args.limit is not None and (not args.generate or args.limit < 1):
        parser.error("--limit requires --generate and must be a positive integer")

    articles = [_read_article(path) for path in sorted(BLOG_DIR.glob("*.html"))]
    state = _load_state(args.state_file)
    if args.write:
        _write_articles(articles, state, args.state_file)
    elif args.generate:
        _generate(articles, state, args.state_file, args.limit)
    else:
        drafted = sum(bool(state["articles"].get(article["slug"], {}).get("body_html")) for article in articles)
        written = sum(bool(state["articles"].get(article["slug"], {}).get("written_sha256")) for article in articles)
        print(f"Existing articles: {len(articles)}; drafts saved: {drafted}; pages written: {written}.")
        print(f"Checkpoint: {args.state_file}")


if __name__ == "__main__":
    main()
