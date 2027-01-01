"""Check the public website and package it for GitHub Pages. No network access."""
from html.parser import HTMLParser
import ipaddress
import json
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ROUTES = {"home", "research", "publications", "members", "alumni", "partner-labs", "projects", "formula", "news", "album", "join"}
IMAGES = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
MEDIA = IMAGES | {".ico", ".woff2", ".pdf", ".mp4", ".webm"}
PRIVATE = re.compile(
    r"notion(?:-static)?\.(?:site|so|com)\b|notion-file-block:|file://|collection://|"
    r"x-amz-|(?:secret_|ntn_|github_pat_|ghp_)[\w-]{12,}|[?&](?:token|signature|access_key)=",
    re.I,
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(f"Duplicate id: {attrs['id']}")
            self.ids.add(attrs["id"])
        for key in ("href", "src", "poster"):
            if attrs.get(key):
                self.links.append(attrs[key])


def public_files(source):
    files = {}
    for file in source.rglob("*"):
        path = file.relative_to(source)
        if any(part.startswith(".") for part in path.parts):
            continue
        if file.is_symlink():
            raise ValueError(f"Symlinks cannot be published: {path}")
        if not file.is_file():
            continue
        if len(path.parts) == 1:
            include = file.name in {"index.html", "favicon.ico"} or file.suffix in {".css", ".js"}
        else:
            include = path.parts[0] == "assets" and (
                file.suffix.lower() in MEDIA or file.name in {"OFL.txt", "Octicons-MIT.txt"}
            )
        if include:
            files[path.as_posix()] = file
    return files


def check_link(value, files, ids):
    if not value or value in files:
        return
    if PRIVATE.search(unquote(value)) or re.search(r"[\s\\]", value):
        raise ValueError("Remove a private or malformed link")
    if value.startswith("#"):
        anchor = value[1:].split("?", 1)[0]
        if anchor not in ids:
            raise ValueError(f"Missing page or target: {anchor}")
        return
    if re.fullmatch(r"mailto:[^@\s?]+@[^@\s?]+", value):
        return
    url = urlsplit(value)
    host = (url.hostname or "").rstrip(".")
    if url.scheme != "https" or not host or url.username is not None or url.password is not None:
        raise ValueError("Expected an existing local file, page or public HTTPS link")
    try:
        blocked = not ipaddress.ip_address(host).is_global
    except ValueError:
        blocked = "." not in host or host.endswith((".localhost", ".local", ".internal"))
    if blocked:
        raise ValueError("Local network URL in public content")


def check_data(value, files, ids, field=""):
    if isinstance(value, dict):
        for key, item in value.items():
            check_data(item, files, ids, "url" if field == "links" else key.lower())
    elif isinstance(value, list):
        for item in value:
            check_data(item, files, ids, "" if isinstance(item, dict) else field)
    elif isinstance(value, str) and value:
        if field in {"photo", "image", "preview", "src"} and value not in files:
            raise ValueError("Missing local image in public data")
        if field in {"url", "href", "link", "links", "crediturl"} or re.match(r"^\w+://|^assets/|^javascript:|^data:", value, re.I):
            check_link(value, files, ids)


def check_image(item, files, kind):
    if "illustration" in item and not isinstance(item["illustration"], bool):
        raise ValueError(f"Expected a boolean illustration flag for {item['title']}")
    image = item.get("image")
    for asset in (image, item.get("preview", image)):
        if (not isinstance(asset, str) or not asset.startswith("assets/") or asset not in files
                or files[asset].suffix.lower() not in IMAGES or not files[asset].stat().st_size):
            raise ValueError(f"Expected a local {kind} image for {item['title']}")
    alt = item.get("alt")
    if (not isinstance(alt, str) or not any(char.isalnum() for char in alt)
            or alt.strip() in {image, files[image].name}):
        raise ValueError(f"Describe the {kind} image in alt text for {item['title']}")


def validate(files):
    text = {}
    for name, file in files.items():
        if file.suffix in {".html", ".js", ".css", ".svg"}:
            text[name] = file.read_text(encoding="utf-8")
            if PRIVATE.search(text[name]):
                raise ValueError(f"Private reference in {name}")
    page = Page()
    page.feed(text["index.html"])
    missing = ROUTES - page.ids
    if missing:
        raise ValueError(f"Missing site sections: {sorted(missing)}")
    for target in page.links:
        check_link(target, files, page.ids)
    for name, content in text.items():
        if name.endswith(".css"):
            for target in re.findall(r"""url\(\s*['"]?([^'")\s]+)""", content):
                check_link(target, files, page.ids)
    for name in ("directory.js", "data.js", "app.js", "style.css"):
        if name not in page.links:
            raise ValueError(f"Missing resource in index.html: {name}")

    def dataset(filename, name):
        # Each declaration contains a JSON value, never executable input.
        start = re.search(r"\bconst\s+" + name + r"\s*=\s*", text[filename])
        if not start:
            raise ValueError(f"Missing {name} in {filename}")
        data, _ = json.JSONDecoder().raw_decode(text[filename], start.end())
        check_data(data, files, page.ids)
        return data

    papers = dataset("data.js", "publications")
    content = dataset("data.js", "siteContent")
    directory = dataset("directory.js", "directory")
    if not papers:
        raise ValueError("Missing publications")
    titles = set()
    for paper in papers:
        names = [paper.get("title")]
        if "alternateTitle" in paper:
            names.append(paper["alternateTitle"])
        for value in names:
            title = " ".join(value.casefold().split()) if isinstance(value, str) else ""
            if not title or title in titles:
                raise ValueError("Missing or duplicate publication titles")
            titles.add(title)
        if paper.get("scope", "International") not in ("Domestic", "International"):
            raise ValueError(f"Invalid publication scope for {paper['title']}")
        if "alternateAuthors" in paper:
            authors = paper["alternateAuthors"]
            if (not isinstance(authors, list) or len(authors) != len(paper.get("authors", []))
                    or not all(isinstance(name, str) and name.strip() for name in authors)):
                raise ValueError(f"Check alternate authors for {paper['title']}")
        check_image(paper, files, "publication")
    for name in ("news", "album", "join"):
        if not isinstance(content[name], list):
            raise ValueError(f"Expected a list of {name} entries")
    for story in content["news"]:
        check_image(story, files, "news")
        if "imageFocus" in story and story["imageFocus"] not in ("center", "bottom"):
            raise ValueError("Invalid news image focus")
        if not isinstance(story.get("credit"), str) or not story["credit"].strip():
            raise ValueError("Missing news image credit")
        if "creditUrl" in story and (not isinstance(story["creditUrl"], str)
                                    or not story["creditUrl"].startswith("https://")):
            raise ValueError("Expected an HTTPS image credit URL")
    for name in ("members", "alumni", "partnerLabs", "projects"):
        if not isinstance(directory.get(name), list):
            raise ValueError(f"Expected a list of {name} entries")
    for person in directory["members"] + directory["alumni"]:
        if not all(person.get(field, "").strip() for field in ("name", "group", "photo")):
            raise ValueError("Missing name, group or portrait in directory")
        if person.get("scholar"):
            check_link(person["scholar"], files, page.ids)
    lab_urls = set()
    for lab in directory["partnerLabs"]:
        if not all(isinstance(lab.get(key), str) and lab[key].strip()
                   for key in ("name", "affiliation", "pi", "photo", "url")):
            raise ValueError("Incomplete partner lab profile")
        if not lab["url"].startswith("https://") or lab["url"] in lab_urls:
            raise ValueError("Invalid or duplicate partner lab website")
        lab_urls.add(lab["url"])
        if lab.get("scholar"):
            check_link(lab["scholar"], files, page.ids)
        if "paper" in lab:
            paper = lab["paper"]
            if not isinstance(paper, dict) or not paper.get("title", "").strip() or not paper.get("url", "").startswith("https://"):
                raise ValueError("Incomplete partner lab paper")
    for project in directory["projects"]:
        if not project.get("title", "").strip() or project.get("status") not in {"Ongoing", "Completed"}:
            raise ValueError("Invalid project title or status")
        for field in ("start", "end"):
            if field in project and not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", project[field]):
                raise ValueError("Use YYYY-MM for project dates")
        if "end" in project and ("start" not in project or project["start"] > project["end"]):
            raise ValueError("Invalid project period")


def build(source=ROOT / "site", output=ROOT / "dist"):
    files = public_files(source)
    validate(files)
    if output.is_symlink() or output.resolve() in (source.resolve(), *source.resolve().parents):
        raise ValueError("Unsafe output directory")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    for name, path in files.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    (output / ".nojekyll").touch()
    print(f"Verified and packaged {len(files)} files")


if __name__ == "__main__":
    build()
