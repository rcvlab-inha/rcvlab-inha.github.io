import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import publish as p


def rich(value, kind="rich_text"):
    return {"type":kind,kind:[{"type":"text","plain_text":value}]}


def post(section, live=True):
    return {"Publish":{"checkbox":live}, "Title":rich("Lab updates","title"),
            "Date":{"date":{"start":"2026-10-31"}}, "Link":{"type":"url","url":"https://example.org/"},
            "Section":{"type":"select","select":{"name":section}}, "Summary":rich("Public text"),
            "Internal note":rich("never-include"), "Photos":{"files":[{"type":"file"}]}}


class WebsiteTests(unittest.TestCase):
    def test_public_fields_only(self):
        rows=[post("News"),post("Unknown"),post("News",False),post("Album",False),post("Join Us")]
        result=p.editorial(rows,{},Path("."))
        self.assertEqual([len(result[g]) for g in ["news","album","join"]],[1,0,1])
        self.assertNotIn("never-include",json.dumps(result))
        rows[0]["Publish"]={"checkbox":"false"}
        self.assertFalse(p.editorial(rows,{},Path("."))["news"])

    def test_album_never_exposes_source_url(self):
        row=post("Album")
        row["Photos"]["files"]*=2
        output=p.editorial([row],{},Path("."),lambda f,d,n:"album/"+n+".webp")
        self.assertEqual([p["src"] for p in output["album"][0]["images"]],
                         ["album/photo-1-1.webp","album/photo-1-2.webp"])
        with self.assertRaises(ValueError):
            p.album_image({"type":"external"},Path("."),"bad")

    def test_unsafe_links(self):
        for value in ("http://example.org","javascript:alert(1)","https://app.notion.com/p/testing",
                      "https://example.org/?X-Amz-Signature=123","https://abc:secret@example.com"):
            with self.assertRaises(ValueError):
                p.public_link(value)
        self.assertNotIn("</script>",p.serialize([],{"test":"</script><script>"}))

    def test_bibliography_and_hidden_paper(self):
        props={"Date":{"date":{"start":"2026-08-01"}},"Name":rich("SyNeT","title"),
               "Publication":rich("IEEE Robotics and Automation Letters"),
               "Authors":{"multi_select":[{"name":"Lee"},{"name":"Kim"}]}}
        output=p.papers([props,dict(props,Publish={"checkbox":False})],
                        [{"title":"SyNeT","links":{"Paper":"https://doi.org/example"}}])
        self.assertEqual(len(output),1)
        self.assertEqual(output[0]["authors"],["Lee","Kim"])
        self.assertEqual(output[0]["year"],"2026")
        self.assertEqual(output[0]["links"]["Paper"],"https://doi.org/example")
        with self.assertRaises(ValueError):
            p.papers([],[])

    def test_pagination_and_trash(self):
        page={"object":"page","properties":{"marker":1}}
        one={"results":[page,dict(page,in_trash=True)],"next_cursor":"another","has_more":True}
        two={"results":[page],"has_more":False}
        with patch.object(p.time,"sleep"), patch.object(p,"get_bytes",side_effect=[json.dumps(one),json.dumps(two)]) as get:
            output=list(p.query("00000000-0000-0000-0000-000000000001","dummy",{"flag":True}))
            self.assertEqual(len(output),2)
            self.assertEqual(json.loads(get.call_args[0][2])["start_cursor"],"another")

    def test_public_snapshot(self):
        papers,sections=p.read_snapshot()
        self.assertTrue(papers)
        self.assertEqual(len({r['title'] for r in papers}),len(papers))
        p.verify(p.SOURCE,papers,sections)
