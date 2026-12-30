"""Build a static Pages artifact from a reviewed snapshot or the Notion API."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, Request
import uuid

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site"
OUT = ROOT / "dist"
VERSION = "2025-09-03"
TABS = {"News": "news", "Album": "album", "Join Us": "join"}
MAX_IMAGE = 16 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def get_bytes(url, headers, payload=None, limit=MAX_IMAGE):
    # A failed sync must never expose a signed download URL or the Notion token.
    client = build_opener(NoRedirect)
    for attempt in range(4):
        try:
            req = Request(url, headers=headers, data=payload)
            with client.open(req, timeout=35) as response:
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("Response exceeds the configured size limit")
                return data
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(f"Remote service returned HTTP {error.code}") from None
            time.sleep(min(20, int(error.headers.get("Retry-After", 2 ** attempt))))
        except (URLError, TimeoutError, OSError):
            if attempt == 3:
                raise RuntimeError("Connection to the remote service failed") from None
            time.sleep(2 ** attempt)


def query(source_id, token, filters=None):
    endpoint = "https://api.notion.com/v1/data_sources/" + str(uuid.UUID(source_id)) + "/query"
    headers = {"Authorization": "Bearer " + token, "Notion-Version": VERSION,
               "Content-Type": "application/json"}
    params = {"page_size": 100, "sorts": [{"property": "Date", "direction": "descending"}]}
    if filters:
        params["filter"] = filters
    cursors = set()
    while True:
        data = json.loads(get_bytes(endpoint, headers, json.dumps(params).encode()))
        for page in data["results"]:
            if page["object"] == "page" and not page.get("archived") and not page.get("in_trash"):
                yield page["properties"]
        if not data["has_more"]:
            return
        cursor = data.get("next_cursor")
        if not cursor or cursor in cursors:
            raise RuntimeError("Invalid pagination response")
        cursors.add(cursor)
        params["start_cursor"] = cursor
        time.sleep(0.4)


def text(field):
    kind = field["type"]
    if kind in ("title", "rich_text"):
        return "".join(t.get("plain_text", "") for t in field[kind]).strip()
    if kind == "select":
        return (field.get(kind) or {}).get("name", "")
    if kind == "url":
        return field.get(kind) or ""
    raise ValueError("Unexpected Notion text property")


def day(properties):
    stamp = (properties["Date"]["date"] or {}).get("start", "")[:10]
    return datetime.date.fromisoformat(stamp).isoformat() if stamp else ""


def public_link(url):
    if not url:
        return ""
    link = urlsplit(url)
    host = link.hostname or ""
    if (link.scheme != "https" or not host or link.username or link.password or
            re.search(r"[\s\\]", url) or host in {"notion.so","notion.com","localhost"} or
            host.endswith((".notion.so",".notion.com",".amazonaws.com")) or
            re.search(r"(?i)(?:token|signature|credential|access_key)=", link.query)):
        raise ValueError("Remove private, signed or non-HTTPS URLs from published fields")
    return url


def album_image(file, folder, name):
    if file["type"] != "file":
        raise ValueError("Upload images directly to the Notion Photos field")
    target = file["file"]["url"]
    parts = urlsplit(target)
    host = parts.hostname or ""
    if not (parts.scheme == "https" and not parts.username and not parts.password
            and parts.port in (None, 443) and
            (host.endswith((".notion.so",".notion.com")) or
             re.fullmatch(r"(?:prod-files-secure|s3[.-][a-z0-9-]+|secure\.notion-static\.com|notion-emojis|[a-z0-9.-]+\.s3(?:[.-][a-z0-9-]+)?)\.amazonaws\.com", host))):
        raise ValueError("Unexpected Notion image host")
    # Never forward the integration's credentials to attachment hosts.
    raw = get_bytes(target, {})
    from io import BytesIO
    from PIL import Image, ImageOps
    with Image.open(BytesIO(raw), formats=("JPEG","PNG","WEBP")) as image:
        if image.width * image.height > 40000000:
            raise ValueError("Album image too large")
        frame = ImageOps.exif_transpose(image)
        frame.thumbnail((2400, 2400))
        clean = frame.convert("RGBA" if "A" in frame.getbands() else "RGB")
        clean.info.clear()
        dest = folder / "album" / (name + ".webp")
        dest.parent.mkdir(exist_ok=True)
        clean.save(dest, format="WEBP", quality=91, method=4)
    return dest.relative_to(folder).as_posix()


def norm(value):
    return re.sub(r"[\W_]+", "", value.casefold())


def papers(rows, catalog):
    by_name = {norm(p["title"]): p for p in catalog}
    result = []
    for props in rows:
        if "Publish" in props and props["Publish"].get("checkbox") is not True:
            continue
        date = day(props)
        venue, title = text(props["Publication"]), text(props["Name"])
        authors = [v["name"] for v in props["Authors"]["multi_select"]]
        if not (date and venue and authors):
            continue
        # A legacy title is a self-mention rather than a plain text span.
        if date == "2017-02-03" and venue == "Sensors" and (not title or
                title in ("Untitled","Untitled page") or all(
                    obj.get("type") == "mention" for obj in props["Name"]["title"])):
            title = "Structure-from-motion in 3D space using 2D lidars"
        if not title:
            continue
        item = by_name.get(norm(title), {}).copy()
        item.update(title=title, authors=authors, venue=venue, year=date[:4])
        item.setdefault("type", "Conference" if re.search(
            r"conference|symposium|workshop|\b(CVPR|ICCV|ECCV|AAAI|IROS|ICRA|NeurIPS|ICML)\b",
            venue, re.I) else "Journal")
        links = dict(item.get("links", {}))
        for key in ("Paper","Code","Video","Project"):
            if key in props:
                url = public_link(text(props[key]))
                if url:
                    links[key] = url
                else:
                    links.pop(key, None)
        item["links"] = links
        result.append((date, item))
    if not result:
        raise ValueError("No complete publication records. Check database access and schema.")
    return [p for _,p in sorted(result, key=lambda pair: pair[0], reverse=True)]


def editorial(rows, links, folder, download=album_image):
    sections = {"news": [], "album": [], "join": [], "links": links}
    for row in rows:
        if row["Publish"].get("checkbox") is not True:
            continue
        group = TABS.get(text(row["Section"]))
        title = text(row["Title"])
        if not group or not title:
            continue
        entry = {"title": title, "summary": text(row["Summary"]),
                 "date": day(row), "url": public_link(text(row["Link"]))}
        if group == "album":
            images = []
            for file in row["Photos"]["files"]:
                src = download(file, folder, f"photo-{len(sections[group])+1}-{len(images)+1}")
                images.append({"src": src, "alt": entry["summary"] or title})
            if not images:
                continue
            entry["images"] = images
        sections[group].append(entry)
    sections["join"].sort(key=lambda v: v["title"])
    return sections


def read_snapshot():
    body = (SOURCE / "data.js").read_text(encoding="utf-8")
    catalog, sections = body.strip().split(";\nconst siteContent = ", 1)
    return json.loads(catalog.split(" = ",1)[1]), json.loads(sections.rstrip(";"))


def serialize(catalog, content):
    def encode(items):
        return json.dumps(items, ensure_ascii=False, indent=2).replace("<",r"\u003c").replace(">",r"\u003e")
    return "const publications = " + encode(catalog) + ";\nconst siteContent = " + encode(content) + ";\n"


def verify(folder, catalog, content):
    body = (folder / "data.js").read_text(encoding="utf-8")
    if re.search(r"app\.notion\.com|notion-file-block:|file://|X-Amz-|secret_[\w-]{12,}|ntn_[\w-]{12,}", body, re.I):
        raise ValueError("Private references in public output")
    for item in catalog:
        for link in item["links"].values():
            public_link(link)
    for section in TABS.values():
        for item in content[section]:
            public_link(item["url"])
    for url in content["links"].values():
        public_link(url)
    images = [p["image"] for p in catalog if p.get("image")]
    images.extend(photo["src"] for entry in content["album"] for photo in entry["images"])
    if not all(re.fullmatch(r"(?:assets|album)/[\w.-]+",path) and (folder/path).is_file() for path in images):
        raise ValueError("Missing or invalid public image")
    print(len(catalog), "papers |", " | ".join(f"{len(content[k])} {k}" for k in TABS.values()))


def build(live):
    if OUT.is_symlink():
        raise RuntimeError("Unsafe output directory")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for src in ("index.html", "style.css", "app.js"):
        shutil.copyfile(SOURCE/src, OUT/src)
    shutil.copytree(SOURCE / "assets", OUT / "assets")
    catalog, content = read_snapshot()
    if live:
        secret = os.environ["NOTION_TOKEN"].strip()
        if not secret:
            raise ValueError("Missing Notion secret")
        query_filter = {"property": "Publish", "checkbox": {"equals": True}}
        approved = query(os.environ["NOTION_CONTENT_ID"], secret, query_filter)
        content = editorial(approved, content["links"], OUT)
        catalog = papers(query(os.environ["NOTION_PUBLICATIONS_ID"], secret), catalog)
    (OUT/"data.js").write_text(serialize(catalog, content), encoding="utf-8")
    (OUT/".nojekyll").touch()
    verify(OUT, catalog, content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Refresh the artifact via the Notion API")
    args = parser.parse_args()
    try:
        build(args.live)
    except (ValueError, KeyError, RuntimeError, OSError) as error:
        print("Build failed. Check Notion access, schema and public links.", type(error).__name__, file=sys.stderr)
        sys.exit(1)
