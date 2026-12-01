#!/usr/bin/env python3
"""
NextGen Lab blog generator.

Reads articles.json (manifest) + each video's title-description-tags.txt
from the NextGen Lab workspace, and builds a plain static site:
  index.html, articles/<slug>.html, assets/thumbs/<slug>.jpg,
  privacy.html, about.html, contact.html, ads.txt (AdSense placeholder)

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

# Google Analytics 4 (property "NextGen Lab Blog")
GA_MEASUREMENT_ID = "G-Z05J0QFKMC"
GA_SNIPPET = f"""<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_MEASUREMENT_ID}');
</script>"""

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
    <a href="{root}about.html">About</a>
    <a href="{root}contact.html">Contact</a>
    <a href="{root}privacy.html">Privacy Policy</a>
    <a class="yt-link" href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">YouTube</a>
  </nav>
</header>"""

FOOTER = """<footer class="site-footer">
  <p class="footer-brand">NextGen Lab — <span>Tech Tutorials in English</span></p>
  <nav class="footer-nav">
    <a href="{root}about.html">About</a> ·
    <a href="{root}contact.html">Contact</a> ·
    <a href="{root}privacy.html">Privacy Policy</a> ·
    <a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">YouTube Channel</a>
  </nav>
  <p>This blog contains AI-generated visuals and synthetic voice (videos).<br>
  Original content by NextGen Lab — made for education, not copied from any channel.<br>
  Research and Direct by @aliadjaffri<br>
  © All rights reserved by @aliadjaffri</p>
</footer>"""


def page(title: str, content: str, root: str, desc: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{GA_SNIPPET}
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
{FOOTER.format(root=root)}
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
<section id="latest-videos">
  <h2>Latest Videos</h2>
  <ul class="video-list">
    <li><a href="https://youtu.be/BHdue-IC9ks" target="_blank" rel="noopener">n8n FREE AI Agent — Nod Personal Agent (Urdu Tutorial)</a></li>
    <li><a href="https://youtu.be/8cKYKOcd0F8" target="_blank" rel="noopener">n8n Kya Hai? 5 Minute Mein Complete Automation</a></li>
    <li><a href="https://youtu.be/ZyijXMLSMlY" target="_blank" rel="noopener">NextGen Lab — Channel Promo 2026</a></li>
    <li><a href="https://youtu.be/Aq91x5JGzpM" target="_blank" rel="noopener">ChatGPT Plus FREE? Academic Researchers Program — The Truth</a></li>
    <li><a href="https://youtube.com/shorts/lDy1oM-XrZw" target="_blank" rel="noopener">n8n vs Zapier — Which One Is FREE?</a></li>
  </ul>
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
  <p><a href="about.html">More about NextGen Lab →</a></p>
</section>"""
    return page("NextGen Lab Blog", content, "", "NextGen Lab — tech tutorials, AI tools and automation guides.")


YT_URL = "https://www.youtube.com/@nextgenlab-k8i"


def static_page(title: str, body_html_content: str, desc: str) -> str:
    content = f"""<article class="article">
  <h1>{esc(title)}</h1>
  <div class="article-body">
{body_html_content}
  </div>
</article>"""
    return page(title, content, "", desc)


def privacy_page() -> str:
    body = """<p><em>Last updated: November 29, 2026</em></p>
<p>This Privacy Policy explains what information is collected when you visit the
NextGen Lab blog (this website), how it is used, and the choices you have.
This is a small educational blog linked to the
<a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">NextGen Lab YouTube channel</a>.</p>

<h2>Information we collect</h2>
<p>This website is a static blog. We do not run user accounts, comment forms,
or sign-up forms, and we do not ask you for personal information such as your
name, email address, or phone number.</p>
<p>Like most websites, the hosting provider may automatically record standard
technical information in server logs — for example your IP address, browser
type, the pages you visit, and the time of your visit. This is used only for
security and basic statistics.</p>

<h2>Cookies</h2>
<p>This site uses cookies. Cookies are small text files stored on your device
by your browser. We use cookies to understand how visitors use the site
(analytics) and to serve advertising (see the next section). You can disable
cookies at any time in your browser settings; the articles will still work.</p>

<h2>Google AdSense and advertising cookies</h2>
<p>This site uses Google AdSense to show advertisements. Third-party vendors,
including Google, use cookies to serve ads based on a user's prior visits to
this website or other websites.</p>
<p>Google's use of advertising cookies enables it and its partners to serve
ads to visitors based on their visit to this site and/or other sites on the
Internet. You may opt out of personalized advertising by visiting
<a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.
You can also opt out of some third-party vendors' use of cookies for
personalized advertising at
<a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">www.aboutads.info/choices</a>.</p>
<p>We do not sell your personal data to anyone.</p>

<h2>External links</h2>
<p>Our articles link to YouTube videos and to the official websites of the
tools discussed in those videos. We are not responsible for the privacy
practices of those external websites. Please read their own privacy policies.</p>

<h2>Children's privacy</h2>
<p>This website is not directed at children under 13, and we do not knowingly
collect personal information from children.</p>

<h2>Changes to this policy</h2>
<p>We may update this Privacy Policy from time to time. Any changes will be
posted on this page with a new "last updated" date.</p>

<h2>Contact</h2>
<p>If you have a question about this Privacy Policy, please contact us through
our <a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">YouTube channel</a>
by leaving a comment on any video. See also our <a href="contact.html">Contact page</a>.</p>"""
    return static_page(
        "Privacy Policy", body,
        "NextGen Lab blog privacy policy — cookies, Google AdSense advertising, and your choices.")


def about_page() -> str:
    body = """<p><strong>NextGen Lab</strong> is a tech channel that publishes step-by-step
guides on AI tools, automation (such as n8n and AI agents), and useful
websites. Our videos are made for beginners: clear steps, honest limits, and
no false claims — if something is not really free, or only works in some
countries, we say so in the video.</p>

<h2>What you will find here</h2>
<p>This website is the companion blog of the
<a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">NextGen Lab YouTube channel</a>.
Every video gets an article here with the full written steps, the video
chapters, and the official links to the tools mentioned in the video — so you
can watch the video, then follow the steps at your own pace and find every
tool link in one place.</p>

<h2>Our approach</h2>
<p>All content is original and made for education. We only show legitimate,
official methods — no bypasses, no fake "free" tricks, and no earnings
guarantees. Videos use AI-generated visuals and synthetic voice, and this is
disclosed on every video and article.</p>

<h2>Watch and follow</h2>
<p>New tutorials are published on YouTube:
<a href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">youtube.com/@nextgenlab-k8i</a>.
Subscribe there to get every new video, and check back here for the matching
article with all the links.</p>

<p>Research and Direct by @aliadjaffri<br>
© All rights reserved by @aliadjaffri</p>"""
    return static_page(
        "About NextGen Lab", body,
        "About NextGen Lab — honest AI tools and automation tutorials, with an article and official links for every video.")


def contact_page() -> str:
    body = """<p>The best way to contact NextGen Lab is through our YouTube channel.
Leave a comment on any video and we read and reply to comments there.</p>

<p><a class="yt-btn" href="https://www.youtube.com/@nextgenlab-k8i" target="_blank" rel="noopener">▶ NextGen Lab on YouTube</a></p>

<p>Questions about a specific tutorial? Comment on that video — it helps other
viewers with the same question too. For topics you would like us to cover in a
future video, comment on the latest video and tell us what you want to learn.</p>"""
    return static_page(
        "Contact", body,
        "Contact NextGen Lab through the YouTube channel — comment on any video.")


ADS_TXT = """# ads.txt for the NextGen Lab blog
# After Google AdSense approval, replace these comment lines with the real
# publisher line from your own AdSense account (AdSense > Sites > ads.txt).
# Never use anyone else's publisher ID.
"""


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
    (SITE / "privacy.html").write_text(privacy_page(), encoding="utf-8")
    (SITE / "about.html").write_text(about_page(), encoding="utf-8")
    (SITE / "contact.html").write_text(contact_page(), encoding="utf-8")
    (SITE / "ads.txt").write_text(ADS_TXT, encoding="utf-8")
    print(f"Built {len(built)} articles + index.html + privacy/about/contact + ads.txt")


if __name__ == "__main__":
    main()
