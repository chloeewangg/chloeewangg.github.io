"""Local preview: run `python preview.py`, then open http://localhost:8000
The page reloads by itself whenever a file changes."""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

sys.dont_write_bytecode = True
from update_gallery import ROOT, photo_list

RELOAD = b"""<script>
let last;
setInterval(async () => {
  const now = await (await fetch("/__version")).text();
  if (last && now !== last) location.reload();
  last = now;
}, 1000);
</script>"""


def version():
    files = [*ROOT.glob("*.html"), *ROOT.glob("*.css"), *ROOT.glob("*.js"),
             ROOT / "photos", *(ROOT / "photos").iterdir()]
    return str(sorted((f.name, f.stat().st_mtime) for f in files))


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/__version":
            return self.send(version().encode(), "text/plain")
        if path == "/photos.json":
            return self.send(json.dumps(photo_list()).encode(), "application/json")
        page = ROOT / (path.lstrip("/") or "index.html")
        if page.suffix == ".html" and page.parent == ROOT and page.is_file():
            return self.send(page.read_bytes() + RELOAD, "text/html; charset=utf-8")
        super().do_GET()

    def log_message(self, *args):
        pass


print("Preparing photos...")
photo_list()
print("Preview at http://localhost:8000  (Ctrl+C to stop)")
ThreadingHTTPServer(("127.0.0.1", 8000), partial(Handler, directory=str(ROOT))).serve_forever()
