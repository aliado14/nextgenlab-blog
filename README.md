# NextGen Lab Blog

Free static blog for the NextGen Lab YouTube channel — one article per video,
in English (full-English site since 2026-11-29). Plain HTML/CSS/JS, no build
step needed to view. Built 2026-11-29.

## Files
- `index.html` — home page (article cards + search + about)
- `articles/<slug>.html` — one page per video
- `assets/style.css`, `assets/search.js`, `assets/thumbs/*.jpg`
- `articles.json` — manifest of articles (one of the two files you edit to add one)
- `translations_en.json` — English title/body/chapters per article slug
  (the site is full English; video metadata stays Urdu/Hindi and is only
  used for links/tags/hashtags)
- `generate.py` — rebuilds the whole site from the manifest + metadata + translations

## Preview locally
```bash
cd ~/workspace/nextgenlab-blog
python3 -m http.server 8000
# open http://localhost:8000
```

## Add a new article (after a video is scheduled/published)
1. Make sure the video folder has `title-description-tags.txt`
   (TITLE / DESCRIPTION / Chapters / TAGS sections).
2. Add one entry to `articles.json`:
   ```json
   {
     "slug": "my-video-slug",
     "metadata": "my-video-folder/title-description-tags.txt",
     "video_url": "https://youtu.be/VIDEO_ID",
     "date": "2026-12-10",
     "thumbnail": "your_files/my-video-thumbnail-v4-1280x720.jpg"
   }
   ```
   - `metadata` is relative to `~/workspace/youtube-nextgenlab/`
   - `thumbnail` is relative to `~/workspace/`
   - `video_url`: use `null` before the video has a public link —
     the page then shows "video coming soon" with the date (no fake link).
     Fill in the real URL later and re-run.
3. Add the English text to `translations_en.json`, keyed by the same slug:
   ```json
   "my-video-slug": {
     "title": "English title",
     "body": "English article body (paragraphs separated by blank lines; keep official links and hashtags)",
     "chapters": [["0:00", "Chapter name"], ["0:30", "Next chapter"]]
   }
   ```
   - Write the body in natural English, faithful to the video description.
   - Keep tool names, prices, links and hashtags as they are.
4. Rebuild: `python3 generate.py`
   (use `python3 generate.py --check` to only verify parsing)

## Deploy free (pick one — do this only after Ameer approves)
**GitHub Pages (free):**
1. Create a GitHub repo (e.g. `nextgenlab-blog`), push this folder's contents.
2. Repo → Settings → Pages → Source: `main` branch, `/ (root)` → Save.
3. Site goes live at `https://<username>.github.io/nextgenlab-blog/`.

**Vercel (free):**
1. Import the same repo at vercel.com → framework "Other" → Deploy.
2. Or drag-and-drop this folder in the Vercel dashboard.

After deploying, add the blog link to the YouTube channel About section and
video descriptions. Custom domain can be attached later (paid, optional).

## Notes
- Article text is the English translation of each video's own description
  metadata (`translations_en.json`) — faithful, no invented content.
  Links/tags/hashtags are parsed from the metadata unchanged.
- Every article ends with the channel footer: AI disclosure,
  "Research and Direct by @aliadjaffri", "© All rights reserved by @aliadjaffri".
- No personal email or unconfirmed social links anywhere on the site.
