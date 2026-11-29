#!/usr/bin/env python3
"""
NextGen Lab blog generator.

Reads articles.json (manifest) + each video's title-description-tags.txt
from the NextGen Lab workspace, and builds a plain static site:
  index.html, articles/<slug>.html, assets/thumbs/<slug>.jpg

Usage:
  python3 generate.py            # build the whole site
  python3 generate.py --check    # only parse + report, write nothing

To add an article: add one entry to articles.json (slug, metadata path,
video url or null, date, thumbnail path), add its English text to
translations_en.json (title, body, chapters), and re-run. See README.md.
The site is FULL ENGLISH (Ameer instruction 2026-11-29): title/body/
chapters come from translations_en.json; links/tags/hashtags are still
parsed from the video metadata.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
WORKSPACE = SITE.parent  # ~/workspace
META_ROOT = WORKSPACE / "youtube-nextgenlab"

FOOTER_LINES = [
    "This video contains AI-generated visuals and synthetic voice.",
    "Original content by NextGen Lab — made for education, not copied from any channel.",
    "Research and Direct by @aliadjaffri",
    "© All rights reserved by @aliadjaffri",
]

SECTION_END = re.compile(
    r"^(TAGS|HASHTAGS|PINNED COMMENT|UPLOAD NOTES|UPLOAD CHECKLIST|DESCRIPTION FOOTER|"
    r"THUMBNAIL TEXT|ALTERNATIVE TITLES|NOTES|UPLOAD SETTINGS)\b", re.I)
CHAPTER_RE = re.compile(r"^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$")
URL_RE = re.compile(r"https?://[^\s)\"'<>]+")


def parse_metadata(text: str) -> dict:
    lines = text.splitlines()
    title, desc_lines, tags, hashtags = "", [], [], []
    mode = None
    for raw in lines:
        line = raw.rstrip()
        upper = line.strip().upper()
        if upper.startswith("TITLE"):
            mode = "title"
            continue
        if upper.startswith("DESCRIPTION"):
            mode = "desc"
            continue
        if SECTION_END.match(line.strip()):
            if upper.startswith("TAGS"):
                mode = "tags"
            elif upper.startswith("HASHTAGS"):
                mode = "hashtags"
            else:
                mode = None
            continue
        if mode == "title":
            s = line.strip()
            if s and set(s) - set("=-_ "):
                title = s
                mode = None
        elif mode == "desc":
            desc_lines.append(line)
        elif mode == "tags":
            if line.strip():
                tags.append(line.strip())
        elif mode == "hashtags":
            if line.strip():
                hashtags.append(line.strip())
    desc = "\n".join(desc_lines).strip()
    # chapters + links pulled from the description itself
    chapters, links, body_lines = [], [], []
    in_chapters = False
    for line in desc.splitlines():
        s = line.strip()
        if s.lower().rstrip(":") in ("chapters", "is video mein"):
            in_chapters = True
            continue
        m = CHAPTER_RE.match(s)
        if m:
            chapters.append((m.group(1), m.group(2).strip()))
            continue
        if in_chapters and s == "":
            in_chapters = False
        body_lines.append(line)
        for u in URL_RE.findall(line):
            if u not in links:
                links.append(u)
    body = "\n".join(body_lines).strip()
    # hashtag-only lines inside description
    for line in desc.splitlines():
        s = line.strip()
        if s.startswith("#") and s not in hashtags:
            hashtags.append(s)
    return {
        "title": title,
        "body": body,
        "chapters": chapters,
        "links": links,
        "tags": ", ".join(tags),
        "hashtags": " ".join(hashtags),
    }


def esc(t: str) -> str:
    return html.escape(t, quote=True)


def body_html(body: str) -> str:
    out = []
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para:
            continue
        if para.startswith("#"):
            out.append(f'<p class="hashtags" dir="ltr">{esc(para)}</p>')
            continue
        lines = [esc(l) for l in para.splitlines()]
        joined = "<br>\n".join(lines)
        # linkify bare URLs
        joined = URL_RE.sub(lambda m: f'<a href="{m.group(0)}" target="_blank" rel="noopener">{m.group(0)}</a>', joined)
        out.append(f'<p dir="auto">{joined}</p>')
    return "\n".join(out)


HEADER = """<header class="site-header">
  <a class="brand" href="{root}index.html"><span class="logo">NGL</span>
    <span class="brand-name">NextGen Lab</span></a>
  <nav>
    <a href="{root}index.html">Home</a>
    <a href="{root}index.html#articles">Articles</a>
    <a href="{root}index.html#about">About Us</a>
    <a class="yt-link" href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">YouTube</a>
  </nav>
</header>"""

FOOTER = """<footer class="site-footer">
  <p class="footer-brand">NextGen Lab — <span>Tech Tutorials in English</span></p>
  <p>This blog contains AI-generated visuals and synthetic voice (videos).<br>
  Original content by NextGen Lab — made for education, not copied from any channel.<br>
  Research and Direct by @aliadjaffri<br>
  © All rights reserved by @aliadjaffri</p>
</footer>"""


def page(title: str, content: str, root: str, desc: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — NextGen Lab</title>
<meta name="description" content="{esc(desc[:160])}">
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body>
{HEADER.format(root=root)}
<main>
{content}
</main>
{FOOTER}
<script src="{root}assets/search.js" defer></script>
</body>
</html>
"""


def article_page(a: dict, m: dict) -> str:
    root = "../"
    if a.get("video_url"):
        video_block = f"""<a class="video-card" href="{a['video_url']}" target="_blank" rel="noopener">
  <img src="{root}assets/thumbs/{a['slug']}.jpg" alt="{esc(m['title'])}">
  <span class="play-btn">▶ <span>Watch Video</span></span>
</a>"""
    else:
        video_block = f"""<div class="video-card soon">
  <img src="{root}assets/thumbs/{a['slug']}.jpg" alt="{esc(m['title'])}">
  <span class="soon-badge"><span>Video Coming Soon</span> — {a['date']}</span>
</div>"""
    chapters_html = ""
    if m["chapters"]:
        items = "\n".join(
            f'<li><span class="ts">{esc(t)}</span> <span dir="auto">{esc(name)}</span></li>'
            for t, name in m["chapters"])
        chapters_html = f"""<section class="chapters">
<h2>Chapters</h2>
<ol>{items}</ol>
</section>"""
    links_html = ""
    if m["links"]:
        items = "\n".join(
            f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></li>'
            for u in m["links"])
        links_html = f"""<section class="official-links">
<h2>Official Links</h2>
<ul>{items}</ul>
</section>"""
    tags_html = f'<p class="tags" dir="ltr">{esc(m["tags"])}</p>' if m["tags"] else ""
    footer_lines = "<br>\n".join(esc(x) for x in FOOTER_LINES)
    content = f"""<article class="article">
  <p class="back"><a href="{root}index.html">← <span>All Articles</span></a></p>
  <h1 dir="auto">{esc(m['title'])}</h1>
  <p class="meta"><time datetime="{a['date']}">{a['date']}</time> · NextGen Lab</p>
  {video_block}
  <div class="article-body">
{body_html(m['body'])}
  </div>
  {chapters_html}
  {links_html}
  {tags_html}
  <hr>
  <p class="article-footer">{footer_lines}</p>
</article>"""
    return page(m["title"], content, root, m["body"])


def index_page(articles: list) -> str:
    cards = []
    for a, m in articles:
        badge = "" if a.get("video_url") else f'<span class="soon-badge"><span>Coming Soon</span> · {a["date"]}</span>'
        search_text = esc((m["title"] + " " + m["tags"]).lower())
        cards.append(f"""<article class="card" data-search="{search_text}">
  <a href="articles/{a['slug']}.html">
    <img src="assets/thumbs/{a['slug']}.jpg" alt="{esc(m['title'])}" loading="lazy">
    {badge}
    <h3 dir="auto">{esc(m['title'])}</h3>
    <p class="meta"><time datetime="{a['date']}">{a['date']}</time></p>
  </a>
</article>""")
    content = f"""<section class="hero">
  <h1>NextGen Lab Blog</h1>
  <p dir="auto">A complete article for every video — tech tutorials, AI tools, automation and honest guides. Watch the video, read the article, follow the steps.</p>
  <p><a class="yt-btn" href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">▶ YouTube Channel — NextGen Lab</a></p>
</section>
<section id="articles">
  <h2>Latest Articles</h2>
  <div class="search-box">
    <input id="search" type="search" placeholder="Search… (n8n, Claude, AI)" aria-label="Search articles">
  </div>
  <div class="grid">
{chr(10).join(cards)}
  </div>
  <p id="no-results" hidden>No article found.</p>
</section>
<section id="about" class="about">
  <h2>About Us</h2>
  <p dir="auto">NextGen Lab is a tech channel with step-by-step guides on AI tools, automation (n8n, AI agents) and useful websites — honest, with no false claims. Every video also gets an article here so you can follow the steps easily.</p>
  <p>Videos: <a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">youtube.com/@nextgenlab-k8i</a></p>
</section>"""
    return page("NextGen Lab Blog", content, "", "NextGen Lab — tech tutorials, AI tools and automation guides.")


def main():
    check_only = "--check" in sys.argv
    manifest = json.loads((SITE / "articles.json").read_text(encoding="utf-8"))
    translations = {}
    tr_path = SITE / "translations_en.json"
    if tr_path.exists():
        translations = json.loads(tr_path.read_text(encoding="utf-8"))
    built = []
    for a in manifest:
        meta_path = META_ROOT / a["metadata"]
        text = meta_path.read_text(encoding="utf-8")
        m = parse_metadata(text)
        tr = translations.get(a["slug"])
        if tr:
            if tr.get("title"):
                m["title"] = tr["title"]
            if tr.get("body"):
                m["body"] = tr["body"]
            if tr.get("chapters") is not None:
                m["chapters"] = [tuple(c) for c in tr["chapters"]]
        else:
            print(f"WARN {a['slug']}: no English translation in translations_en.json")
        if not m["title"]:
            print(f"WARN {a['slug']}: no title parsed from {a['metadata']}")
        built.append((a, m))
        print(f"{a['slug']}: title={m['title'][:60]!r} chapters={len(m['chapters'])} links={len(m['links'])}")
    if check_only:
        return
    for a, m in built:
        thumb_src = WORKSPACE / a["thumbnail"]
        shutil.copyfile(thumb_src, SITE / "assets" / "thumbs" / f"{a['slug']}.jpg")
        (SITE / "articles" / f"{a['slug']}.html").write_text(article_page(a, m), encoding="utf-8")
    (SITE / "index.html").write_text(index_page(built), encoding="utf-8")
    print(f"Built {len(built)} articles + index.html")


if __name__ == "__main__":
    main()
