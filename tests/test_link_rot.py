import contextlib
import io
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import link_rot as lr


def urls(text):
    return [x.url for x in lr.links(Path("x.md"), text)[0]]


class Reading(unittest.TestCase):
    def test_kinds_of_links(self):
        self.assertEqual(urls('[a](one.md "title") and [b](<two words.md>)'), ["one.md", "two words.md"])
        self.assertEqual(urls("[wiki](https://en.wikipedia.org/wiki/A_(b))"), ["https://en.wikipedia.org/wiki/A_(b)"])
        self.assertEqual(urls("[![badge](b.svg)](ci.md)"), ["ci.md", "b.svg"])
        self.assertEqual(urls('<img src="a.png"> <a class="x" href=\'b.md\'>b</a> <https://x.org>'), ["a.png", "b.md", "https://x.org"])
        self.assertEqual(urls("[ref]: target.md\n[^1]: a footnote"), ["target.md"])

    def test_code_and_comments_are_skipped(self):
        self.assertEqual(urls("```md\n[a](no.md)\n```\n`[b](no.md)` <!-- [c](no.md)\n[d](no.md) -->\n~~~~\n~~~\n[e](no.md)\n~~~~\n[f](yes.md)"), ["yes.md"])

    def test_undefined_references(self):
        _, bad = lr.links(Path("x.md"), "[text][good] [text][Bad] a[1][2] m[i][j]\n\n[good]: x.md")
        self.assertEqual([b.link.url for b in bad], ["[text][Bad]"])

    def test_anchors(self):
        text = "# Hello, World!\n## `npm` run\n## Setup\n## Setup\nTitle here\n===\n## İki çok-güzel_şey\n## A [link](x.md) **bold**\n<a name=\"old\"></a>\n```\n# not me\n```\n## Q & A"
        self.assertEqual(lr.anchors(text) - {"i̇ki-çok-güzel_şey"}, {"hello-world", "npm-run", "setup", "setup-1", "title-here", "a-link-bold", "old", "q--a"})


class Checking(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "docs/Guide.md").write_text("# Start here\n[up](../README.md#usage) [root](/README.md) [bad](nope.md)", "utf-8")
        (self.root / "a b.png").write_bytes(b"")

    def why(self, text, **kw):
        (self.root / "README.md").write_text("## Usage\n" + text, "utf-8")
        return {b.link.url: b.why for b in lr.check([self.root], self.root, **kw)[1]}

    def test_local(self):
        bad = self.why("[ok](docs/Guide.md#start-here) [dir](docs/) [img](a%20b.png) [self](#usage) [mail](mailto:a@b.c) [no](docs/Guide.md#end) [me](#gone) [e]()")
        self.assertEqual(bad, {"nope.md": "file not found", "docs/Guide.md#end": 'no heading "#end"', "#gone": 'no heading "#gone"'})

    def test_wrong_case(self):
        self.assertIn("docs/guide.md", self.why("[x](docs/guide.md)"))

    def test_web(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response({"/ok": 200, "/robots": 403}.get(self.path, 404))
                self.end_headers()

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        text = f"[a]({base}/ok#part) [b]({base}/robots) [c]({base}/gone) [d]({base}/skip/1)"
        self.assertEqual(self.why(text, web=True, ignore=("*/skip/*",)), {"nope.md": "file not found", f"{base}/gone": "HTTP 404"})
        self.assertEqual(self.why(text), {"nope.md": "file not found"})

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = lr.main([str(self.root), "--github"])
        self.assertEqual(code, 1)
        self.assertIn("nope.md  (file not found)", out.getvalue())
        self.assertIn("::error file=", out.getvalue())


if __name__ == "__main__":
    unittest.main()
