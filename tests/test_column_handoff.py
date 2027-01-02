"""Exercise the real publisher without writing to the actual site or starting Actions."""
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import publish_columns as pub


class Clock(datetime):
    value = datetime.fromisoformat("2027-01-03T08:59:59+09:00")

    @classmethod
    def now(cls, tz=None):
        return cls.value.astimezone(tz) if tz else cls.value.replace(tzinfo=None)


class JanuaryHandoff(unittest.TestCase):
    def test_due_gate_and_archive_and_feed_safety(self):
        all_entries = pub.load_entries()
        upcoming = [e for e in all_entries if e["publish_at"][:10] == "2027-01-03"]
        self.assertEqual([e["publish_at"][11:16] for e in upcoming],["09:00","11:00","13:00","15:00","18:00"])
        self.assertEqual(len({e["headline"] for e in upcoming}),5)
        archival = [e for e in all_entries if e["publish_at"][:10] < "2027-01-03"]
        # Use opaque bytes to confirm a pre-existing archive is never overwritten.
        with tempfile.TemporaryDirectory() as d:
            temp=Path(d)
            for e in archival:
                (temp/(e["slug"]+".html")).write_bytes(e["slug"].encode())
            with patch.multiple(pub, COLUMNS_DIR=temp, RSS_PATH=temp/"rss.xml", SITEMAP_PATH=temp/"sitemap.xml", datetime=Clock):
                Clock.value=datetime.fromisoformat("2027-01-03T08:59:59+09:00")
                pub.main()
                self.assertTrue(all(not (temp/(e["slug"]+".html")).exists() for e in upcoming))
                for pos,e in enumerate(upcoming):
                    Clock.value=datetime.fromisoformat(e["publish_at"])
                    pub.main()
                    page=(temp/(e["slug"]+".html")).read_text()
                    self.assertIn(e["headline"],page)
                    self.assertIn(e["summary"],page)
                    self.assertIn(e["headline"],(temp/"index.html").read_text())
                    items=ET.parse(temp/"rss.xml").findall("./channel/item")
                    self.assertEqual(items[0].findtext("title"),e["headline"])
                    self.assertIn(e["summary"],items[0].findtext("description"))
                    urls=[n.text for n in ET.parse(temp/"sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
                    links=[item.findtext("link") for item in items]
                    self.assertEqual(len(links),len(set(links)))
                    self.assertEqual(urls.count(items[0].findtext("link")),1)
                    for future in upcoming[pos+1:]:
                        self.assertFalse((temp/(future["slug"]+".html")).exists())
                        self.assertFalse(any(link.endswith("/"+future["slug"]) for link in links+urls))
                for e in archival:
                    self.assertEqual((temp/(e["slug"]+".html")).read_bytes(),e["slug"].encode())
                ceiling=next(i for i in items if "ceiling" in i.findtext("link"))
                for field in ("description","{http://purl.org/rss/1.0/modules/content/}encoded"):
                    body=ceiling.findtext(field)
                    for required in ("젖은 전등이나 콘센트에는 가까이 가지 마세요", "마른 곳에서 차단기에 안전하게 닿을 때만", "차단기나 접근 경로가 젖었다면 직접 조작하지 말고", "안전한 곳에서 관리실이나 전기 전문가에게 연락하세요", "사진은 안전이 확보된 곳에서만"):
                        self.assertIn(required,body)
                    self.assertLess(body.index("전기 안전:"),body.index("촬영하기"))


if __name__ == "__main__":
    unittest.main()
