import json
from pathlib import Path
import tempfile
import unittest

from scripts import publish


class StaticSiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site, self.dist = Path(temp.name) / "site", Path(temp.name) / "dist"
        (self.site / "assets").mkdir(parents=True)
        (self.site / "assets/face.jpg").write_bytes(b"fixture")
        (self.site / "app.js").touch()
        (self.site / "style.css").write_text("img { background:url('assets/face.jpg') }")
        page = '<link href="style.css"><a href="#publications?q=robot">Papers</a>'
        page += "".join(f'<script src="{name}.js"></script>' for name in ("data", "directory", "app"))
        page += "".join(f'<section id="{name}"></section>' for name in publish.ROUTES)
        (self.site / "index.html").write_text(page)
        (self.site / "directory.js").write_text(
            'const directory = {"members":[{"name":"Test","group":"Faculty","photo":"assets/face.jpg"}],'
            '"alumni":[],"projects":[]};')
        self.set_papers([{"title":"A paper","links":{"Paper":"https://doi.org/123"}}])

    def set_papers(self, papers):
        (self.site / "data.js").write_text("const publications = " + json.dumps(papers)
            + ';\nconst siteContent = {"news":[],"album":[],"join":[]};\n')

    def test_only_public_files_are_staged(self):
        (self.site / "private.md").touch()
        (self.site / "assets/draft.json").touch()
        (self.site / "assets/.hidden.jpg").touch()
        publish.build(self.site, self.dist)
        files = {str(p.relative_to(self.dist)) for p in self.dist.rglob("*") if p.is_file()}
        self.assertEqual(files, {".nojekyll","directory.js","data.js","app.js","index.html",
                                 "style.css","assets/face.jpg"})

    def test_missing_image(self):
        (self.site / "assets/face.jpg").unlink()
        with self.assertRaises(ValueError):
            publish.build(self.site, self.dist)

    def test_directory_entries(self):
        for person in ({"name":"No photo","group":"Faculty"}, {"photo":"assets/face.jpg"}):
            with self.subTest(person=person), self.assertRaisesRegex(ValueError, "portrait"):
                data = {"members":[],"alumni":[person],"projects":[]}
                (self.site / "directory.js").write_text("const directory = " + json.dumps(data) + ";")
                publish.build(self.site, self.dist)

    def test_project_filter_and_dates(self):
        for change in ({"status":"Old"}, {"start":"2024-14"}, {"end":"2024-02"}, {"title":""}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "project"):
                project = {"status":"Ongoing","start":"2025-04","title":"Test",**change}
                data = {"members":[],"alumni":[],"projects":[project]}
                (self.site / "directory.js").write_text("const directory = " + json.dumps(data) + ";")
                publish.build(self.site, self.dist)

    def test_missing_page(self):
        with (self.site / "index.html").open("a") as output:
            output.write('<a href="#missing">Missing</a>')
        with self.assertRaisesRegex(ValueError, "Missing page"):
            publish.build(self.site, self.dist)

    def test_duplicate_papers(self):
        self.set_papers([{"title":"One paper"},{"title":" one  PAPER "}])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            publish.build(self.site, self.dist)

    def test_links_and_backend_references(self):
        for url in ("https://example.notion.site/a", "https://app.notion.com/x",
                    "http://example.org", "https://example.org/?X-Amz-Signature=abc",
                    "javascript:alert(1)", "https://localhost/", "https://127.0.0.1",
                    "https://name:pass@example.org", "//example.org", "../hidden.txt"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.set_papers([{"title":"Example","links":{"Paper":url}}])
                publish.build(self.site, self.dist)

    def test_symlink_never_enters_artifact(self):
        (self.site / "assets/link.jpg").symlink_to(self.site / "app.js")
        with self.assertRaisesRegex(ValueError, "Symlinks"):
            publish.build(self.site, self.dist)
