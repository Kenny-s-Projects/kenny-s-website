"""Make the starting articles for a fresh Netlify project from the static copy in `site/`.

Writes `source/netlify-site/netlify/functions/_lib/seed-articles.json` and copies the article
photos into `source/netlify-site/public/media/`. On its first request, a fresh project loads
these articles into Netlify Blobs (see `_lib/articles.mjs`); the photos are served as static files.

    python3 -I source/builder/make_seed.py <repo root>
"""
import json, os, re, shutil, sys, uuid

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
SITE = os.path.join(ROOT, "site")
NETLIFY = os.path.join(ROOT, "source", "netlify-site")
OWNER = ("refdigital@kennysinternational.com", "Ref Digital")
NS = uuid.UUID("5b2c7f0e-3f8e-4c47-9d1a-6b0e7a1c2d3e")

items = json.load(open(os.path.join(SITE, "api", "articles.json"), encoding="utf-8"))["items"]
seed, media = [], set()
for a in items:
    page = open(os.path.join(SITE, "press", a["slug"], "index.html"), encoding="utf-8").read()
    m = re.search(r'<div class="abody-text" data-noi18n>(.*?)</div>', page, re.S)
    if not m:
        raise SystemExit(f"no article text found for {a['slug']}")
    body = m.group(1).strip()
    media.add(a["cover"]["url"])
    media.update(re.findall(r"/media/[A-Za-z0-9/_.-]+", body))
    stamp = a["date"] + "T09:00:00.000Z"
    seed.append({
        "id": str(uuid.uuid5(NS, a["slug"])), "slug": a["slug"], "title": a["title"], "status": "published",
        "date": a["date"], "category": a["category"], "excerpt": a["excerpt"], "body": body, "cover": a["cover"],
        "author": OWNER[0], "authorName": OWNER[1], "createdAt": stamp, "updatedAt": stamp,
        "updatedBy": OWNER[0], "publishedAt": stamp,
    })

# Articles published after the static copy was made: builder/new_articles/<slug>.json, photos in new_articles/media/
NEW = os.path.join(ROOT, "source", "builder", "new_articles")
for name in sorted(os.listdir(NEW)) if os.path.isdir(NEW) else []:
    if not name.endswith(".json"):
        continue
    a = json.load(open(os.path.join(NEW, name), encoding="utf-8"))
    stamp = a["date"] + "T09:00:00.000Z"
    seed.append({
        "id": str(uuid.uuid5(NS, a["slug"])), "slug": a["slug"], "title": a["title"], "status": "published",
        "date": a["date"], "category": a["category"], "excerpt": a["excerpt"], "body": a["body"], "cover": a["cover"],
        "author": OWNER[0], "authorName": OWNER[1], "createdAt": stamp, "updatedAt": stamp,
        "updatedBy": OWNER[0], "publishedAt": stamp,
    })
    for url in [a["cover"]["url"], *re.findall(r"/media/[A-Za-z0-9/_.-]+", a["body"])]:
        src = os.path.join(NEW, url.lstrip("/"))
        dst = os.path.join(NETLIFY, "public", url.lstrip("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)

out = os.path.join(NETLIFY, "netlify", "functions", "_lib", "seed-articles.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(seed, f, ensure_ascii=False, indent=1)

for url in sorted(media):
    src = os.path.join(SITE, url.lstrip("/"))
    dst = os.path.join(NETLIFY, "public", url.lstrip("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
print(f"{len(seed)} articles, {len(media)} photos")
