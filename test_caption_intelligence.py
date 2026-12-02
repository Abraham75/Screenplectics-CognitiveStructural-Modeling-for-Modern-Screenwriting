import unittest
from caption_intelligence import parse, convert, inspect, publish_review
from shared_intelligence import Intent, SharedContext

SRT = "1\n00:00:01,000 --> 00:00:03,000\n[Música] Café\n"

class CaptionTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(parse(SRT,"srt"), parse(convert(SRT,"srt","vtt"),"vtt"))
        self.assertEqual(parse(SRT,"srt"), parse(convert(convert(SRT,"srt","vtt"),"vtt","srt"),"srt"))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse(SRT.replace("03,000","00,000"),"srt")
        with self.assertRaises(ValueError):
            convert(SRT,"srt","scc")
    def test_markup_rejected(self):
        with self.assertRaises(ValueError):
            parse(SRT.replace("Café","<i>Café</i>"),"srt")
    def test_review(self):
        ctx = SharedContext(Intent("p","Accessible film",(),()),{"qc","human"},{"human"})
        issues = publish_review(ctx,"qc",SRT,"srt","clip","run",media_duration_ms=2000)
        self.assertIn((1,"outside_media"),issues)
        self.assertEqual(len(ctx.snapshot("human")),1)
