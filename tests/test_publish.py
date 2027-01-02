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
        (self.site / "assets/papers").mkdir()
        (self.site / "assets/papers/figure.png").write_bytes(b"figure fixture")
        (self.site / "app.js").touch()
        (self.site / "style.css").write_text("img { background:url('assets/face.jpg') }")
        page = '<link href="style.css"><a href="#publications?q=robot">Papers</a>'
        page += "".join(f'<script src="{name}.js"></script>' for name in ("data", "directory", "app"))
        page += "".join(f'<section id="{name}"></section>' for name in publish.ROUTES)
        (self.site / "index.html").write_text(page)
        (self.site / "directory.js").write_text(
            'const directory = {"members":[{"name":"Test","group":"Faculty","photo":"assets/face.jpg"}],'
            '"alumni":[],"partnerLabs":[],"projects":[]};')
        self.paper = {"title": "A paper", "links": {"Paper": "https://doi.org/123"},
                      "image": "assets/papers/figure.png", "alt": "Measured and estimated robot paths"}
        self.set_papers([self.paper])

    def set_papers(self, papers, news=()):
        (self.site / "data.js").write_text("const publications = " + json.dumps(papers)
            + ';\nconst siteContent = {"news":' + json.dumps(news) + ',"album":[],"join":[]};\n')

    def test_news_image_and_credit(self):
        story = {"title": "Campus demo", "image": "assets/face.jpg", "alt": "A student with a robot",
                 "credit": "RCV Lab", "creditUrl": "https://example.org/demo"}
        self.set_papers([self.paper], [story])
        publish.build(self.site, self.dist)
        for change in ({"image": None}, {"image": "missing.jpg"}, {"preview": "app.js"},
                       {"alt": "face.jpg"}, {"credit": " "}, {"creditUrl": "http://example.org"},
                       {"creditUrl": "#news"}, {"creditUrl": 42}, {"illustration": "false"},
                       {"imageFocus": "off-screen"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.set_papers([self.paper], [{**story, **change}])
                publish.build(self.site, self.dist)

    def test_only_public_files_are_staged(self):
        (self.site / "private.md").touch()
        (self.site / "favicon.ico").write_bytes(b"icon fixture")
        (self.site / "draft.ico").touch()
        (self.site / "assets/draft.json").touch()
        (self.site / "assets/.hidden.jpg").touch()
        publish.build(self.site, self.dist)
        files = {str(p.relative_to(self.dist)) for p in self.dist.rglob("*") if p.is_file()}
        self.assertEqual(files, {".nojekyll","directory.js","data.js","app.js","index.html","favicon.ico",
                                 "style.css","assets/face.jpg","assets/papers/figure.png"})

    def test_missing_image(self):
        (self.site / "assets/face.jpg").unlink()
        with self.assertRaises(ValueError):
            publish.build(self.site, self.dist)

    def test_publication_image(self):
        (self.site / "assets/paper.pdf").write_bytes(b"pdf fixture")
        (self.site / "assets/empty.png").touch()
        for image in (None, "", [], "app.js", "assets/paper.pdf", "assets/empty.png",
                      "assets/missing.jpg", "https://example.org/remote.jpg"):
            with self.subTest(image=image), self.assertRaisesRegex(ValueError, "image"):
                self.set_papers([self.paper, {**self.paper, "title": "Another paper", "image": image}])
                publish.build(self.site, self.dist)
        with self.assertRaisesRegex(ValueError, "image"):
            self.set_papers([{"title": "Missing image", "alt": "Measured robot paths"}])
            publish.build(self.site, self.dist)

    def test_optional_preview(self):
        for path in ("assets/papers/missing.webp", "https://example.org/image.png", "app.js"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "image"):
                self.set_papers([{**self.paper, "preview":path}])
                publish.build(self.site, self.dist)
        (self.site / "assets/papers/thumb.webp").write_bytes(b"preview fixture")
        self.set_papers([{**self.paper, "preview":"assets/papers/thumb.webp"}])
        publish.build(self.site, self.dist)
        self.assertTrue((self.dist / "assets/papers/thumb.webp").is_file())

    def test_publication_alt_text(self):
        for alt in (None, 42, "", "   ", "-", "figure.png", self.paper["image"]):
            with self.subTest(alt=alt), self.assertRaisesRegex(ValueError, "alt text"):
                self.set_papers([{**self.paper, "alt": alt}])
                publish.build(self.site, self.dist)
        with self.assertRaisesRegex(ValueError, "alt text"):
            self.set_papers([{"title": "Missing description", "image": self.paper["image"]}])
            publish.build(self.site, self.dist)

    def test_directory_entries(self):
        for person in ({"name":"No photo","group":"Faculty"}, {"photo":"assets/face.jpg"}):
            with self.subTest(person=person), self.assertRaisesRegex(ValueError, "portrait"):
                data = {"members":[],"alumni":[person],"partnerLabs":[],"projects":[]}
                (self.site / "directory.js").write_text("const directory = " + json.dumps(data) + ";")
                publish.build(self.site, self.dist)

    def test_partner_labs(self):
        lab = {"name":"Lab", "pi":"Test", "photo":"assets/face.jpg",
               "affiliation":"University", "url":"https://example.org/lab"}

        def check(labs):
            data = {"members":[], "alumni":[], "partnerLabs":labs, "projects":[]}
            (self.site / "directory.js").write_text("const directory = " + json.dumps(data) + ";")
            publish.build(self.site, self.dist)

        check([lab])
        check([{**lab, "scholar":"https://scholar.google.com/citations?user=example"}])
        with self.assertRaisesRegex(ValueError, "Publications"):
            check([{**lab, "paper":{"title":"Paper","url":"https://example.org/paper"}}])
        for labs in ([lab,lab], [{**lab, "pi":""}], [{**lab, "photo":"assets/missing.png"}],
                     [{**lab, "url":"#alumni"}], [{**lab, "scholar":"http://example.org"}]):
            with self.subTest(labs=labs), self.assertRaises(ValueError):
                check(labs)

    def test_project_filter_and_dates(self):
        for change in ({"status":"Old"}, {"start":"2024-14"}, {"end":"2024-02"}, {"title":""}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "project"):
                project = {"status":"Ongoing","start":"2025-04","title":"Test",**change}
                data = {"members":[],"alumni":[],"partnerLabs":[],"projects":[project]}
                (self.site / "directory.js").write_text("const directory = " + json.dumps(data) + ";")
                publish.build(self.site, self.dist)

    def test_missing_page(self):
        with (self.site / "index.html").open("a") as output:
            output.write('<a href="#missing">Missing</a>')
        with self.assertRaisesRegex(ValueError, "Missing page"):
            publish.build(self.site, self.dist)

    def test_duplicate_papers(self):
        self.set_papers([self.paper, {**self.paper, "title": " a  PAPER "}])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            publish.build(self.site, self.dist)

    def test_domestic_publication(self):
        paper = {**self.paper, "title": "국내 논문", "alternateTitle": "A paper",
                 "authors": ["김연구"], "alternateAuthors": ["Researcher Kim"],
                 "scope": "Domestic", "illustration": True,
                 "links": {"Program": "https://example.org/program.pdf#page=42"}}
        self.set_papers([paper])
        publish.build(self.site, self.dist)
        self.set_papers([paper, self.paper])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            publish.build(self.site, self.dist)
        for change in ({"scope": "Local"}, {"alternateAuthors": []}, {"alternateAuthors": [" "]},
                       {"alternateTitle": 42}, {"illustration": "false"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.set_papers([{**paper, **change}])
                publish.build(self.site, self.dist)

    def test_links_and_backend_references(self):
        for url in ("https://example.notion.site/a", "https://app.notion.com/x",
                    "http://example.org", "https://example.org/?X-Amz-Signature=abc",
                    "javascript:alert(1)", "https://localhost/", "https://127.0.0.1",
                    "https://name:pass@example.org", "//example.org", "../hidden.txt"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.set_papers([{**self.paper, "links": {"Paper": url}}])
                publish.build(self.site, self.dist)

    def test_symlink_never_enters_artifact(self):
        (self.site / "assets/link.jpg").symlink_to(self.site / "app.js")
        with self.assertRaisesRegex(ValueError, "Symlinks"):
            publish.build(self.site, self.dist)
