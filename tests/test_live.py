"""Exercise the entire export offline. No real credentials or signed URLs."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import publish as web
from test_publish import post, rich

try:
    from PIL import Image, __version__ as pil
except ImportError:
    pil = "0"


class LiveWorkflow(unittest.TestCase):
    @unittest.skipUnless(int(pil.split(".")[0]) >= 10, "Install Pillow 10+ for media test")
    def test_live_export(self):
        catalog,_ = web.read_snapshot()
        pub_rows = [{"Name":rich(p["title"],"title"),"Publication":rich(p["venue"]),
                     "Date":{"date":{"start":p["year"]+"-01-01"}},
                     "Authors":{"multi_select":[{"name":a} for a in p["authors"]]}}
                    for p in catalog]
        approved = [post("News"),post("Join Us"),post("Album"),post("Album",False)]
        approved[-1]["Title"]=rich("Unpublished draft","title")
        for album in approved[2:]:
            album["Photos"]["files"] = [{"type":"file","file":{
                "url":"https://prod-files-secure.s3.us-west-2.amazonaws.com/"+name}}
                for name in ("synet.jpg","mro.png")]
        def fetch(url, headers, payload=None):
            if "amazonaws.com" in url:
                self.assertFalse(headers)
                return (web.SOURCE/"assets"/url.rsplit("/",1)[1]).read_bytes()
            self.assertEqual(headers["Authorization"],"Bearer example-dummy-key")
            if "000000000001" in url:
                self.assertEqual(json.loads(payload)["filter"]["checkbox"],{"equals":True})
                data = approved
            else:
                data = pub_rows
            return json.dumps({"has_more":False,"results":[
                {"object":"page","properties":p} for p in data]}).encode()
        config={"NOTION_TOKEN":"example-dummy-key",
                "NOTION_CONTENT_ID":"00000000-0000-0000-0000-000000000001",
                "NOTION_PUBLICATIONS_ID":"00000000-0000-0000-0000-000000000002"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ",config), \
                patch.object(web,"OUT",Path(tmp)/"out"), patch.object(web,"get_bytes",fetch):
            web.build(True)
            content=(web.OUT/"data.js").read_text()
            for forbidden in ("Unpublished draft","example-dummy-key","amazonaws.com","never-include"):
                self.assertNotIn(forbidden,content)
            files=list((web.OUT/"album").glob("*.webp"))
            self.assertEqual(len(files),2)
            for image in files:
                with Image.open(image) as data:
                    self.assertFalse(data.getexif())
                    data.verify()
