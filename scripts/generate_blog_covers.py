import colorsys
import hashlib
import html
import json
import pathlib
import re

ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
BLOG_DIR = ROOT_DIR / "blog"
BLOGS_FILE = ROOT_DIR / "assets" / "data" / "blogs.json"
COVER_DIR = ROOT_DIR / "assets" / "images" / "blog-covers"
BASE_URL = "https://sigdelsushil.com.np"
COVER_ASSET_VERSION = "2"


def _topic_hue(category):
    category = category.lower()
    if "security" in category or "cyber" in category:
        return 350
    if "ai" in category or "machine learning" in category:
        return 270
    if "cloud" in category:
        return 215
    if "web" in category:
        return 185
    if "devops" in category or "sre" in category:
        return 145
    if "distributed" in category:
        return 32
    return 235


def _color(hue, saturation, lightness):
    red, green, blue = colorsys.hls_to_rgb((hue % 360) / 360, lightness, saturation)
    return "#{:02x}{:02x}{:02x}".format(round(red * 255), round(green * 255), round(blue * 255))


def _wrap_title(title, max_chars=24, max_lines=4):
    lines = []
    current = ""
    for word in title.split():
        if current and len(current) + len(word) + 1 > max_chars:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" .,;:") + "..."
    return lines


def _topic_art(topic):
    topic = re.sub(r"[^a-z0-9]+", " ", topic.lower())
    words = set(topic.split())

    if words.intersection({"security", "cybersecurity", "identity", "cryptography"}) or "zero trust" in topic:
        return """
          <path d="M920 240 1060 295v105c0 100-58 165-140 205-82-40-140-105-140-205V295z"
            fill="none" stroke="ACCENT" stroke-width="14" stroke-linejoin="round"/>
          <path d="m850 405 48 48 94-105" fill="none" stroke="ACCENT2" stroke-width="16"
            stroke-linecap="round" stroke-linejoin="round"/>
        """
    if words.intersection({"wasm", "webassembly", "wasi"}):
        return """
          <path d="m810 315 110-65 110 65v130l-110 65-110-65z" fill="none"
            stroke="ACCENT" stroke-width="14" stroke-linejoin="round"/>
          <path d="m865 347 55-32 55 32v66l-55 33-55-33z" fill="none"
            stroke="ACCENT2" stroke-width="12" stroke-linejoin="round"/>
          <path d="M920 250v65m110 0-55 32m55 98-55-32m-110 97v-65m-110-33 55-32m-55-65 55 32"
            fill="none" stroke="ACCENT" stroke-width="8" stroke-linecap="round"/>
        """
    if words.intersection({"ai", "llm", "llms", "slm", "slms", "inference", "model", "models"}):
        return """
          <path d="m830 330 90-70 100 72-20 135-105 50-95-55zM830 330l65 132m25-202-5 197m100-125-105 62m85 73-80-10m-90-127 90 64"
            fill="none" stroke="ACCENT" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
          <g fill="ACCENT2">
            <circle cx="830" cy="330" r="17"/><circle cx="920" cy="260" r="17"/>
            <circle cx="1020" cy="332" r="17"/><circle cx="1000" cy="467" r="17"/>
            <circle cx="895" cy="517" r="17"/><circle cx="800" cy="462" r="17"/>
            <circle cx="895" cy="462" r="21"/>
          </g>
        """
    if "local first" in topic or words.intersection({"offline", "opfs"}):
        return """
          <rect x="775" y="280" width="290" height="205" rx="18" fill="none"
            stroke="ACCENT" stroke-width="14"/>
          <path d="M735 515h370l-38 34H773z" fill="none" stroke="ACCENT2" stroke-width="12"
            stroke-linejoin="round"/>
          <circle cx="825" cy="370" r="18" fill="ACCENT2"/>
          <circle cx="920" cy="370" r="18" fill="ACCENT"/>
          <circle cx="1015" cy="370" r="18" fill="ACCENT2"/>
          <path d="M843 370h59m36 0h59M920 388v55m-95-55v55m190-55v55"
            fill="none" stroke="ACCENT" stroke-width="9" stroke-linecap="round"/>
          <path d="M825 443h190" stroke="ACCENT2" stroke-width="9" stroke-linecap="round"/>
        """
    if words.intersection({"database", "sql", "data", "crdt", "state"}):
        return """
          <ellipse cx="920" cy="315" rx="125" ry="48" fill="none" stroke="ACCENT" stroke-width="14"/>
          <path d="M795 315v190c0 27 56 48 125 48s125-21 125-48V315M795 410c0 27 56 48 125 48s125-21 125-48"
            fill="none" stroke="ACCENT2" stroke-width="12"/>
          <path d="M795 505c0 27 56 48 125 48" fill="none" stroke="ACCENT" stroke-width="8"/>
        """
    if words.intersection({"mobile", "ios", "android", "phone"}):
        return """
          <rect x="835" y="235" width="170" height="330" rx="28" fill="none"
            stroke="ACCENT" stroke-width="14"/>
          <path d="M858 285h124M858 500h124" stroke="ACCENT2" stroke-width="10" stroke-linecap="round"/>
          <circle cx="920" cy="530" r="9" fill="ACCENT"/>
          <path d="m878 370 34 34 69-78" fill="none" stroke="ACCENT2" stroke-width="13"
            stroke-linecap="round" stroke-linejoin="round"/>
        """
    if words.intersection({"web", "frontend", "interface", "component", "ssr", "browser"}):
        return """
          <rect x="760" y="275" width="330" height="250" rx="26" fill="none"
            stroke="ACCENT" stroke-width="14"/>
          <path d="M762 340h326" stroke="ACCENT" stroke-width="12"/>
          <circle cx="805" cy="308" r="9" fill="ACCENT2"/>
          <circle cx="840" cy="308" r="9" fill="ACCENT2" opacity=".7"/>
          <path d="m855 400-45 38 45 38m115-76 45 38-45 38m-38-92-35 108"
            fill="none" stroke="ACCENT2" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>
        """
    if words.intersection({"cloud", "edge", "server", "kubernetes", "infrastructure"}):
        return """
          <path d="M815 465h235a75 75 0 0 0 0-150 112 112 0 0 0-211-20 87 87 0 0 0-24 170z"
            fill="none" stroke="ACCENT" stroke-width="14" stroke-linejoin="round"/>
          <path d="M900 350v130m-52-52 52-52 52 52" fill="none" stroke="ACCENT2"
            stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
        """
    if words.intersection({"distributed", "consensus", "raft", "cluster"}):
        return """
          <path d="M805 320 920 265l115 55v150l-115 70-115-70zM805 320l115 70 115-70m-115 70v150"
            fill="none" stroke="ACCENT" stroke-width="12" stroke-linejoin="round"/>
          <g fill="ACCENT2">
            <circle cx="805" cy="320" r="15"/><circle cx="920" cy="265" r="15"/>
            <circle cx="1035" cy="320" r="15"/><circle cx="805" cy="470" r="15"/>
            <circle cx="920" cy="540" r="15"/><circle cx="1035" cy="470" r="15"/>
            <circle cx="920" cy="390" r="19"/>
          </g>
        """
    if words.intersection({"devops", "sre", "observability", "reliability", "monitoring", "testing"}):
        return """
          <path d="M760 420h75l42-92 65 175 46-105 34 22h90" fill="none"
            stroke="ACCENT" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="922" cy="503" r="12" fill="ACCENT2"/>
        """
    return """
      <path d="m820 330 105-60 105 60v125l-105 65-105-65zM820 330l105 65 105-65m-105 65v125"
        fill="none" stroke="ACCENT" stroke-width="12" stroke-linejoin="round"/>
      <circle cx="820" cy="330" r="15" fill="ACCENT2"/>
      <circle cx="1030" cy="330" r="15" fill="ACCENT2"/>
      <circle cx="925" cy="270" r="15" fill="ACCENT2"/>
      <circle cx="925" cy="520" r="15" fill="ACCENT2"/>
    """


def create_blog_cover(slug, title, category):
    digest = hashlib.sha256(slug.encode("utf-8")).digest()
    hue = _topic_hue(category) + digest[0] % 100 - 50
    accent = _color(hue, 0.78, 0.62)
    accent2 = _color(hue + 48, 0.82, 0.68)
    background_palettes = [
        ("#0b1020", "#18243b", "#f8fafc", "#cbd5e1"),
        ("#110f24", "#282043", "#fffaff", "#e7ddff"),
        ("#0a1b1d", "#173b3e", "#f0ffff", "#c8e4e6"),
        ("#21150f", "#3a271b", "#fff9f0", "#f0dcc7"),
    ]
    background_start, background_end, title_color, category_color = background_palettes[digest[1] % len(background_palettes)]
    scene_variants = [
        '<circle cx="920" cy="400" r="225" fill="#101a2d" stroke="ACCENT" stroke-opacity=".35" stroke-width="2"/><circle cx="920" cy="400" r="190" fill="none" stroke="ACCENT2" stroke-opacity=".22" stroke-width="2"/>',
        '<path d="m920 180 250 145v190L920 660 670 515V325z" fill="#101a2d" stroke="ACCENT" stroke-opacity=".4" stroke-width="3"/><path d="m920 220 205 120v150L920 610 715 490V340z" fill="none" stroke="ACCENT2" stroke-opacity=".24" stroke-width="2"/>',
        '<rect x="690" y="190" width="460" height="420" rx="54" fill="#101a2d" stroke="ACCENT" stroke-opacity=".4" stroke-width="3"/><path d="M720 250h400M720 550h400" stroke="ACCENT2" stroke-opacity=".2" stroke-width="2"/>',
        '<circle cx="920" cy="400" r="235" fill="none" stroke="ACCENT" stroke-opacity=".34" stroke-width="3" stroke-dasharray="14 12"/><circle cx="920" cy="400" r="175" fill="#101a2d" stroke="ACCENT2" stroke-opacity=".3" stroke-width="3"/>',
    ]
    scene = scene_variants[digest[2] % len(scene_variants)].replace("ACCENT2", accent2).replace("ACCENT", accent)
    texture_patterns = [
        '<path d="M48 0H0V48" fill="none" stroke="#fff" stroke-opacity=".055"/>',
        '<circle cx="3" cy="3" r="2" fill="#fff" fill-opacity=".09"/>',
        '<path d="M0 48 48 0M-12 12 12-12M36 60 60 36" fill="none" stroke="#fff" stroke-opacity=".055"/>',
        '<path d="M24 0v48M0 24h48" fill="none" stroke="#fff" stroke-opacity=".045"/>',
    ]
    texture = texture_patterns[digest[3] % len(texture_patterns)]
    title_lines = _wrap_title(title)
    title_markup = "\n".join(
        f'<text x="76" y="{330 + index * 64}" fill="{title_color}" font-size="48" '
        f'font-family="Arial, Helvetica, sans-serif" font-weight="700">{html.escape(line)}</text>'
        for index, line in enumerate(title_lines)
    )
    art = _topic_art(f"{category} {title}").replace("ACCENT2", accent2).replace("ACCENT", accent)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800" role="img" aria-labelledby="cover-title">
  <title id="cover-title">{html.escape(title)}</title>
  <defs>
    <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{background_start}"/>
      <stop offset="1" stop-color="{background_end}"/>
    </linearGradient>
    <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
      {texture}
    </pattern>
    <radialGradient id="glow">
      <stop offset="0" stop-color="{accent}" stop-opacity=".42"/>
      <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1200" height="800" fill="url(#background)"/>
  <rect width="1200" height="800" fill="url(#grid)"/>
  <circle cx="920" cy="400" r="390" fill="url(#glow)"/>
  <path d="M0 690 1200 520v280H0z" fill="#050914" opacity=".42"/>
  {scene}
  <g opacity=".95">{art}</g>
  <text x="76" y="112" fill="{accent2}" font-size="22" letter-spacing="5"
    font-family="Arial, Helvetica, sans-serif" font-weight="700">TECHNO TRENDS</text>
  <text x="76" y="205" fill="{category_color}" font-size="22" letter-spacing="1.5"
    font-family="Arial, Helvetica, sans-serif">{html.escape(category.upper())}</text>
  <rect x="76" y="230" width="84" height="5" rx="2.5" fill="{accent}"/>
  {title_markup}
  <text x="76" y="720" fill="#94a3b8" font-size="18" letter-spacing="3"
    font-family="Arial, Helvetica, sans-serif">SUSHIL SIGDEL  /  ENGINEERING &amp; TECHNOLOGY</text>
</svg>
"""
    COVER_DIR.mkdir(parents=True, exist_ok=True)
    (COVER_DIR / f"{slug}.svg").write_text(svg, encoding="utf-8")
    return f"/assets/images/blog-covers/{slug}.svg?v={COVER_ASSET_VERSION}"


def _replace_schema_image(content, image_url):
    pattern = r'(<script type="application/ld\+json">)(.*?)(</script>)'

    def replace(match):
        try:
            schema = json.loads(match.group(2))
        except json.JSONDecodeError:
            return match.group(0)
        if not isinstance(schema, dict) or schema.get("@type") != "BlogPosting":
            return match.group(0)
        schema["image"] = image_url
        return f'{match.group(1)}\n{json.dumps(schema, ensure_ascii=False, indent=2)}\n    {match.group(3)}'

    return re.sub(pattern, replace, content, flags=re.DOTALL)


def update_existing_blog_covers():
    updated_pages = 0
    for page in BLOG_DIR.glob("*.html"):
        content = page.read_text(encoding="utf-8")
        title_match = re.search(r"<title>(.*?)</title>", content, re.DOTALL)
        category_match = re.search(
            r'<span class="(?:category-tag|category-badge|category)"[^>]*>(.*?)</span>',
            content,
            re.DOTALL,
        )
        if not title_match or not category_match:
            raise ValueError(f"Could not read the title/category for {page.name}")

        title = html.unescape(re.sub(r"\s*\|\s*Sushil Sigdel(?: Blog)?$", "", title_match.group(1)).strip())
        category = html.unescape(category_match.group(1).strip())
        image_path = create_blog_cover(page.stem, title, category)
        image_url = f"{BASE_URL}{image_path}"

        content, _ = re.subn(
            r"(url\(['\"]?)(?:\.\./)?https?://(?:source\.unsplash\.com|images\.unsplash\.com|loremflickr\.com)/[^'\"\s)]+(['\"]?\))",
            lambda match: f"{match.group(1)}{image_path}{match.group(2)}",
            content,
        )
        content, featured_count = re.subn(
            r'(<div class="featured-img-wrap">\s*<img\b[^>]*?\bsrc=")[^"]+(")',
            lambda match: f"{match.group(1)}{image_path}{match.group(2)}",
            content,
            count=1,
            flags=re.DOTALL,
        )
        if not featured_count:
            content, featured_count = re.subn(
                r'(<img\b(?=[^>]*\bclass="[^"]*\bblog-featured-image\b[^"]*")[^>]*?\bsrc=")[^"]+(")',
                lambda match: f"{match.group(1)}{image_path}{match.group(2)}",
                content,
                count=1,
                flags=re.DOTALL,
            )
        if not featured_count:
            raise ValueError(f"Could not update the featured image for {page.name}")

        content = re.sub(
            r'(<meta property="og:image" content=")[^"]+(")',
            lambda match: f"{match.group(1)}{image_url}{match.group(2)}",
            content,
        )
        content = re.sub(
            r'(<meta name="twitter:image" content=")[^"]+(")',
            lambda match: f"{match.group(1)}{image_url}{match.group(2)}",
            content,
        )
        content = _replace_schema_image(content, image_url)
        if content != page.read_text(encoding="utf-8"):
            page.write_text(content, encoding="utf-8")
            updated_pages += 1

    blogs = json.loads(BLOGS_FILE.read_text(encoding="utf-8"))
    for blog in blogs:
        blog["image"] = f"/assets/images/blog-covers/{blog['slug']}.svg?v={COVER_ASSET_VERSION}"
    BLOGS_FILE.write_text(json.dumps(blogs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated covers for {len(list(BLOG_DIR.glob('*.html')))} posts; updated {updated_pages} article pages.")


if __name__ == "__main__":
    update_existing_blog_covers()
