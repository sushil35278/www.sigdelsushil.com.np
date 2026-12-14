import os
import json
import datetime
import re
import random
import html
from google import genai
from blog_content_formats import ARTICLE_FORMATS
from blog_html_sanitizer import sanitize_blog_html
from generate_blog_covers import create_blog_cover

# Configuration
API_KEY = os.environ.get("GEMINI_API_KEY")
BLOGS_FILE = "assets/data/blogs.json"
TEMPLATE_FILE = "scripts/blog-template.html"
BLOG_DIR = "blog"

# Dynamic Styling Options
ACCENT_COLORS = ["#fa65b1", "#726ae3", "#00d2ff", "#44D7B6", "#ffc107", "#ff5722"]
TECH_CATEGORIES = ["AI & Machine Learning", "Web Development", "Cloud Architecture", "Cybersecurity", "DevOps & SRE", "Software Engineering", "Distributed Systems"]

BANNED_PHRASES = [
    "synergy",
    "disruptive",
    "game-changer",
    "best-in-class",
    "cutting edge",
    "thought leader",
    "mobilize",
    "monetize",
    "AI-powered",
    "next generation"
]

if not API_KEY:
    print("Error: GEMINI_API_KEY environment variable not set.")
    exit(1)

# Initialize the new GenAI client
client = genai.Client(api_key=API_KEY)

def slugify(text):
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    text = text.strip('-')
    return text

def word_count(text):
    return len(re.findall(r'\w+', text or ""))

def is_quality_blog(blog_data, existing_titles):
    required = ["category", "title", "summary", "content"]
    if not all(blog_data.get(k) and isinstance(blog_data.get(k), str) and blog_data.get(k).strip() for k in required):
        return False

    title_lower = blog_data["title"].lower()
    if title_lower in existing_titles:
        return False

    content_lower = blog_data["content"].lower()
    aggregate_text = f"{title_lower} {blog_data['summary'].lower()} {content_lower}"
    if any(phrase in aggregate_text for phrase in BANNED_PHRASES):
        return False

    if word_count(blog_data["content"]) < 750:
        return False

    if "<h3>" not in content_lower:
        return False

    return True


def get_prioritized_models():
    try:
        raw_models = list(client.models.list())
        available_models = [getattr(m, 'name', str(m)) for m in raw_models if "gemini" in getattr(m, 'name', '').lower()]
        
        priority_list = []
        keywords = ["gemini-2.0-flash", "gemini-1.5-flash", "flash-latest"]
        for kw in keywords:
            for m in available_models:
                if kw in m and m not in priority_list:
                    priority_list.append(m)
        priority_list.extend([m for m in available_models if m not in priority_list])
        return priority_list
    except:
        return ["gemini-2.0-flash", "gemini-1.5-flash"]

def generate_blog_content():
    # Load existing blogs to avoid duplicates
    try:
        with open(BLOGS_FILE, 'r') as f:
            existing_blogs = json.load(f)
        existing_titles = {b['title'].lower() for b in existing_blogs}
        recent_titles = [b.get("title", "") for b in existing_blogs[:20] if b.get("title")]
    except:
        existing_titles = set()
        recent_titles = []
    
    models_to_try = get_prioritized_models()
    target_topic = random.choice(TECH_CATEGORIES)
    article_format, format_guidance = random.choice(ARTICLE_FORMATS)
    titles_to_avoid = "\n".join(f"- {title}" for title in recent_titles)

    prompt = f"""
    Write a technically rigorous, reader-first article about one narrow, useful problem in {target_topic}.
    Use the editorial format "{article_format}": {format_guidance}

    CRITICAL INSTRUCTIONS:
    1. Choose a specific technical question, failure mode, design decision, or implementation problem; do not write a generic trend roundup.
    2. Vary the opening, section sequence, examples, and conclusion to fit the chosen format. Do not reuse a fixed intro/three-sections/tips/predictions/CTA template.
    3. Do not repeat the premise, central argument, examples, or title pattern of recent posts listed below.
    4. Use a professional, evidence-aware tone. Never invent statistics, benchmarks, citations, quotes, production incidents, or personal experience. Clearly label hypothetical examples.
    5. Include code, tables, checklists, or decision criteria only when they materially help. Keep code accurate and explain assumptions.
    6. Cite reliable source URLs only for claims that need support; if you cannot provide a reliable source, omit the unsupported precise claim.
    7. Do not force Nepal/Japan references, "2026", or "future" into the article unless they genuinely fit.
    8. Target 800-1200 words without padding, with at least three useful <h3> sections.
    9. Return ONLY a JSON object with the fields below and no extra commentary.

    Recent titles to avoid repeating:
    {titles_to_avoid}

    Return ONLY a JSON object:
    - category: The category (must be one of: {", ".join(TECH_CATEGORIES)})
    - title: A clear, specific, accurate headline written for readers and search.
    - summary: A factual 2-3 sentence description of what readers will learn.
    - content: The full HTML content.
    """
    
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(model=model_name, contents=prompt)
            text = response.text.strip()
            if not text: continue
            
            # JSON cleaning
            if "```json" in text: text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text: text = text.split("```")[1].split("```")[0].strip()
            text = text[text.find("{"):text.rfind("}")+1]
            
            blog_data = json.loads(text)
            
            if not is_quality_blog(blog_data, existing_titles):
                print(f"Low quality or invalid blog content detected. Regenerating...")
                continue

            blog_data["date"] = datetime.datetime.now().strftime("%d %B %Y")
            blog_data["author"] = "Sushil Sigdel"
            blog_data["accent_color"] = random.choice(ACCENT_COLORS)
            
            blog_data["slug"] = slugify(blog_data["title"])
            blog_data["image"] = create_blog_cover(
                blog_data["slug"],
                blog_data["title"],
                blog_data["category"],
            )
            blog_data["isPopular"] = False
            return blog_data
        except Exception as e:
            print(f"Failed with {model_name}: {e}")
            continue
    return None

def create_static_page(blog_data):
    try:
        with open(TEMPLATE_FILE, 'r', encoding='utf-8') as f:
            template = f.read()
        
        html_content = template
        for key in ["title", "summary", "category", "author", "date", "image", "content", "accent_color", "slug"]:
            value = str(blog_data.get(key, ""))
            if key == "content":
                value = sanitize_blog_html(value)
            elif key not in {"accent_color", "image"}:
                value = html.escape(value, quote=True)
            html_content = html_content.replace(f"{{{{{key}}}}}", value)

        published_date = datetime.datetime.strptime(blog_data["date"], "%d %B %Y").date().isoformat()
        article_url = f"https://sigdelsushil.com.np/blog/{blog_data['slug']}.html"
        image_url = f"https://sigdelsushil.com.np{blog_data['image']}"
        structured_data = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": blog_data["title"],
            "description": blog_data["summary"],
            "image": image_url,
            "datePublished": published_date,
            "author": {
                "@type": "Person",
                "name": blog_data["author"],
            },
            "mainEntityOfPage": article_url,
            "articleSection": blog_data["category"],
        }
        structured_data_json = json.dumps(structured_data, ensure_ascii=False).replace("<", "\\u003c")
        html_content = html_content.replace("{{date_iso}}", published_date)
        html_content = html_content.replace("{{image_public_url}}", image_url)
        html_content = html_content.replace("{{blog_post_json_ld}}", structured_data_json)
        
        if not os.path.exists(BLOG_DIR): os.makedirs(BLOG_DIR)
        file_path = os.path.join(BLOG_DIR, f"{blog_data['slug']}.html")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        blog_data["link"] = f"blog/{blog_data['slug']}.html"
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def update_blogs_json(new_blog):
    json_entry = new_blog.copy()
    for key in ["content", "image_keyword", "accent_color"]:
        if key in json_entry: del json_entry[key]
        
    if not os.path.exists(BLOGS_FILE): blogs = []
    else:
        try:
            with open(BLOGS_FILE, 'r', encoding='utf-8') as f: blogs = json.load(f)
        except: blogs = []
    
    if any(b.get("slug") == json_entry["slug"] for b in blogs): return

    json_entry["id"] = len(blogs) + 1
    blogs.insert(0, json_entry)
    blogs = blogs[:100] # Increased limit to show more blogs
    with open(BLOGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(blogs, f, indent=2, ensure_ascii=False)

def update_sitemap(blog_data):
    try:
        import subprocess
        # Use the absolute path to the sync_sitemap.py script
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync_sitemap.py")
        subprocess.run(["python3", script_path], check=True)
        print(f"Sitemap synchronized successfully.")
    except Exception as e:
        print(f"Error updating sitemap: {e}")

def update_blog_index():
    try:
        index_files = ["index.html", "index-ja.html"]
        with open(BLOGS_FILE, 'r', encoding='utf-8') as f:
            blogs = json.load(f)
        recent_blogs = sorted(
            blogs,
            key=lambda blog: datetime.datetime.strptime(blog["date"], "%d %B %Y"),
            reverse=True,
        )[:4]
        recent_links = "\n".join(
            f'                <li><a href="{html.escape(blog["link"], quote=True)}">{html.escape(blog["title"])}</a></li>'
            for blog in recent_blogs
        )
        
        for index_file in index_files:
            if not os.path.exists(index_file): continue
            with open(index_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            pattern = r'(<ul id="blog-static-fallback">).*?(</ul>)'
            content, replacements = re.subn(
                pattern,
                lambda match: f'{match.group(1)}\n{recent_links}\n              {match.group(2)}',
                content,
                count=1,
                flags=re.DOTALL,
            )
            if replacements != 1:
                raise ValueError(f"Could not find static blog fallback in {index_file}")
            with open(index_file, 'w', encoding='utf-8') as f:
                f.write(content)
        print("Static blog links updated.")
    except Exception as e:
        print(f"Error updating static blog links: {e}")

if __name__ == "__main__":
    new_post = generate_blog_content()
    if new_post:
        if create_static_page(new_post):
            update_blogs_json(new_post)
            update_sitemap(new_post)
            update_blog_index()
            print("--- SUCCESS ---")
