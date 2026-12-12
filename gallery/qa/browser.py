"""Verify the offline catalog in a new Chromium profile, including local downloads.

python browser.py GALLERY_DIR_OR_ZIP RESULT_DIR
Requires Playwright Python, Pillow, and Chromium on PATH.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import threading
from urllib.parse import unquote, urlparse
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class QuietFiles(SimpleHTTPRequestHandler):
    def copyfile(self, source, output):
        try:
            super().copyfile(source, output)
        except (BrokenPipeError, ConnectionResetError):
            # A rapid jump between works can cancel a previous image request.
            pass

    def log_message(self, *args):
        pass


@contextmanager
def entry_point(home, loopback):
    if not loopback:
        yield home.as_uri()
        return
    handler = partial(QuietFiles, directory=str(home.parent))
    with ThreadingHTTPServer(("127.0.0.1",0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/{home.name}"
        finally:
            server.shutdown()
            thread.join()


def isolate(context, entry_url):
    if entry_url.startswith("file:"):
        context.set_offline(True)
    else:
        origin = urlparse(entry_url).netloc
        context.route("**/*", lambda route: route.continue_()
                      if urlparse(route.request.url).netloc == origin else route.abort())


def open_gallery(context, entry_url, problems, requests):
    page = context.new_page()
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.on("request", lambda request: requests.add(request.url))
    page.goto(entry_url, wait_until="load")
    assert page.locator(".card").count() == 100
    assert page.locator("body").inner_text().split() == [f"{n:03}" for n in range(1,101)]
    assert not page.locator("dialog").is_visible()
    return page


def visible_width(page):
    return page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def verify_relative_startup(home):
    class Dependencies(HTMLParser):
        def __init__(self):
            super().__init__()
            self.sources = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag in {"link","script"}:
                self.sources.append(attrs.get("src",attrs.get("href","")))

    parsed = Dependencies()
    parsed.feed(home.read_text(encoding="utf-8"))
    assert parsed.sources == ["ui/gallery.css","catalog.js","ui/gallery.js"]
    for ref in parsed.sources:
        url = urlparse(ref)
        assert not url.scheme and not url.netloc and not ref.startswith("/")
        assert (home.parent/ref).is_file()
    # Static relative scripts avoid module/CORS/fetch restrictions on file URLs.
    app = (home.parent/"ui/gallery.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|importScripts)\s*\(", app)
    return parsed.sources


def verify(home, out, loopback):
    startup = verify_relative_startup(home)
    problems, requests, records, downloaded = [], set(), [], {}
    out.mkdir(parents=True, exist_ok=True)
    with entry_point(home, loopback) as entry_url, sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        chromium_version = browser.version
        context = browser.new_context(locale="ja-JP", viewport={"width":1440,"height":940}, accept_downloads=True)
        isolate(context, entry_url)
        page = open_gallery(context, entry_url, problems, requests)
        assert visible_width(page)
        assert page.locator(".gallery").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 4
        catalog = page.evaluate("window.IROBAN_CATALOG")
        kinds = {item["kind"] for item in catalog}
        assert kinds and kinds <= {"Material", "Collection", "Object"}
        if len(kinds) == 1:
            download_ids = {"001", "050", "100"}
        else:
            download_ids = {next(item["id"] for item in catalog if item["kind"] == kind) for kind in kinds}
        related_total = 0
        for n,item in enumerate(catalog,1):
            assert item["id"] == f"{n:03}" and item["file"].endswith(".blend")
            for key in ("image","file"):
                local = Path(item[key])
                assert not urlparse(item[key]).scheme and not local.is_absolute() and ".." not in local.parts
                assert (home.parent/local).is_file()
        page.locator(".card img").first.evaluate("el => el.decode()")
        page.screenshot(path=str(out/"browser-desktop.png"),animations="disabled")

        # Native keyboard activation and focus trap inside the open modal.
        page.keyboard.press("Tab")
        assert page.locator(".card").first.evaluate("el => el === document.activeElement")
        page.keyboard.press("Enter")
        page.locator("dialog").wait_for(state="visible")
        for _ in range(8):
            page.keyboard.press("Tab")
            assert page.evaluate("document.activeElement === document.body || !!document.activeElement.closest('dialog')")
        page.keyboard.press("Escape")
        assert page.locator(".card").first.evaluate("el => el === document.activeElement")
        # Cursor navigation on the grid is separate from previous/next inside the dialog.
        page.keyboard.press("ArrowDown")
        assert page.locator(".card").nth(4).evaluate("el => el === document.activeElement")
        page.keyboard.press("Home")
        page.keyboard.press("Space")
        page.locator("dialog").wait_for(state="visible")
        page.keyboard.press("ArrowLeft")
        assert page.locator("#work-id").inner_text() == "100"
        page.locator("#next").click()
        assert page.locator("#work-id").inner_text() == "001"

        for item in catalog:
            detail = page.evaluate("""async () => {
                const el = id => document.getElementById(id);
                const image = el('work-image');
                await image.decode();
                return {
                    id:el('work-id').textContent,title:el('work-title').textContent,description:el('work-description').textContent,
                    controls:el('work-controls').textContent,instructions:el('import-steps').innerText,
                    relatedVisible:!el('related-section').hidden,
                    related:[...el('related-parts').querySelectorAll('a')].map(a=>[a.hash.slice(1),a.textContent]),
                    validRelatedPaths:[...el('related-parts').querySelectorAll('a')].every(a=>
                        a.getAttribute('href') === (window.IROBAN_PARTS_PATH || 'parts/index.html') + a.hash),
                    uri:el('work-file').href, dimensions:[image.naturalWidth,image.naturalHeight]
                };
            }""")
            for key in ("id","title","description","controls"):
                assert detail[key] == item[key], (key,item["id"])
            assert item["kind"] in detail["instructions"] and item["asset"] in detail["instructions"]
            parts = item.get("parts", [])
            assert detail["relatedVisible"] == bool(parts)
            assert detail["related"] == [[part["id"], part["id"]+"　"+part["title"]] for part in parts]
            assert detail["validRelatedPaths"]
            related_total += len(parts)
            dimensions = detail["dimensions"]
            file_link = page.locator("#work-file")
            url = detail["uri"]
            path = (home.parent/item["file"]).resolve()
            url_path = unquote(urlparse(url).path)
            assert url_path == ("/"+item["file"] if loopback else str(path))
            assert path.is_file()
            with Image.open(home.parent/item["image"]) as im:
                assert im.format in {"WEBP","PNG","JPEG"} and list(im.size)==dimensions
            if item["id"] in download_ids:
                page.locator("#browser-help summary").click()
                assert item["asset"] in page.locator("#browser-instructions").inner_text()
                with page.expect_download(timeout=8000) as pending:
                    file_link.click()
                transfer = pending.value
                assert transfer.failure() is None and transfer.suggested_filename == path.name
                assert digest(transfer.path()) == digest(path)
                downloaded[item["id"]] = {"kind":item["kind"],"file":path.name,"sha256":digest(path)}
                if item["id"] == min(download_ids):
                    page.screenshot(path=str(out/"browser-detail.png"),animations="disabled")
            records.append(item["id"])
            page.keyboard.press("ArrowRight")
        assert page.locator("#work-id").inner_text()=="001"
        page.locator("#close").click()
        assert page.locator(".card").first.evaluate("el => el === document.activeElement")
        page.locator(".card").nth(47).click()
        assert page.locator("#work-id").inner_text()=="048"
        page.mouse.click(2,2)
        assert not page.locator("dialog").is_visible()
        assert page.locator(".card").nth(47).evaluate("el => el === document.activeElement")
        related_trips = []
        linked_works = [i for i,item in enumerate(catalog) if item.get("parts")]
        matched_part_targets = set()
        if linked_works:
            for i in sorted({linked_works[0],linked_works[len(linked_works)//2],linked_works[-1]}):
                page.locator(".card").nth(i).click()
                part = catalog[i]["parts"][0]
                page.locator("#related-parts a").first.click()
                page.wait_for_function("id => document.querySelector('dialog').open && document.querySelector('#work-id').textContent === id",arg=part["id"])
                assert page.locator("#work-title").inner_text() == part["title"]
                if not matched_part_targets:
                    target_titles = page.evaluate("Object.fromEntries(window.IROBAN_CATALOG.map(r=>[r.id,r.title]))")
                    for group in catalog:
                        for linked in group.get("parts", []):
                            assert target_titles[linked["id"]] == linked["title"]
                            matched_part_targets.add(linked["id"])
                page.go_back()
                page.wait_for_function("id => document.querySelector('dialog').open && document.querySelector('#work-id').textContent === id",arg=catalog[i]["id"])
                page.keyboard.press("Escape")
                related_trips.append([catalog[i]["id"],part["id"]])
        page.goto(entry_url+"#083")
        page.locator("dialog").wait_for(state="visible")
        assert page.locator("#work-id").inner_text() == "083"
        page.keyboard.press("Escape")
        # The native dialog dispatches its close event on a subsequent frame.
        page.wait_for_function("!document.querySelector('dialog').open && !location.hash && document.activeElement === document.querySelectorAll('.card')[82]",timeout=3000)
        context.close()

        mobile = browser.new_context(locale="ja-JP",viewport={"width":390,"height":844},
                                     device_scale_factor=1,is_mobile=True,has_touch=True)
        isolate(mobile, entry_url)
        small = open_gallery(mobile, entry_url, problems, requests)
        assert visible_width(small)
        assert small.locator(".gallery").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")==2
        small.locator(".card img").first.evaluate("el => el.decode()")
        small.screenshot(path=str(out/"browser-mobile.png"),animations="disabled")
        small.locator(".card").nth(99).tap()
        assert small.locator("#work-id").inner_text() == "100"
        assert small.locator("dialog").evaluate("d=>d.getBoundingClientRect().width<=innerWidth")
        assert small.locator("#detail-scroll").evaluate("el=>el.scrollWidth===el.clientWidth")
        small.locator("#previous").tap()
        assert small.locator("#work-id").inner_text() == "099"
        small.locator("#close").tap()
        mobile.close()
        browser.close()
    assert not problems, problems
    assert all(urlparse(url).scheme == ("http" if loopback else "file") and urlparse(url).netloc == urlparse(entry_url).netloc for url in requests), requests
    assert set(downloaded) == download_ids
    result = {"result":"PASS","browser":"Chromium "+chromium_version,"scheme":urlparse(entry_url).scheme,
              "mode":"loopback only; managed Chromium disallows file URLs" if loopback else "native local file URL",
              "external_requests":0,"javascript_errors":problems,
              "startup_files":{name:digest(home.parent/name) for name in startup},
              "index_html_sha256":digest(home),"local_relative_images_and_assets":200,
              "initial_visible_text":"001 through 100 only","desktop_columns_at_1440px":4,
              "mobile_columns_at_390px":2,"verified_detail_and_decoded_image_ids":records,
              "individual_blend_links":len(records),"byte_identical_browser_downloads":downloaded,
              "deep_link_open_and_close_focus":"083","related_links_matched":related_total,
              "related_unique_target_titles_verified":len(matched_part_targets),
              "related_page_and_history_back_verified":related_trips,
              "navigation":["click","touch","Tab/Enter/Space","grid arrows and Home",
                            "previous/next buttons","left/right arrows and wrap","Escape","outside click",
                            "restore opening card focus after scrolling and changing slides"]}
    (out/"browser.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(f"{result['browser']}: {result['mode']}; 100 cards, previews, local links and {len(downloaded)} downloads passed.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--loopback",action="store_true",help="Test with a local-only HTTP server if browser policy disallows file URLs.")
    opts=parser.parse_args()
    if opts.source.is_dir():
        verify((opts.source/"index.html").resolve(),opts.out,opts.loopback)
        return
    with tempfile.TemporaryDirectory(prefix="色版 offline gallery ") as tmp:
        root=Path(tmp)
        with ZipFile(opts.source) as archive:
            assert archive.testzip() is None
            archive.extractall(root)
        home=min(root.rglob("index.html"),key=lambda p:len(p.relative_to(root).parts))
        verify(home,opts.out,opts.loopback)


if __name__=="__main__":
    main()
