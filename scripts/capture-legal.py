import asyncio
import base64
import json
import subprocess
import tempfile
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler
from socketserver import TCPServer
import threading
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
OUT_DIR = ROOT / 'docs' / 'screenshots' / 'legal'

class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)
    def log_message(self, format, *args):
        pass

async def capture_page(ws, url, width, height, out_file):
    seq = 0
    async def cmd(method, params=None):
        nonlocal seq
        seq += 1
        await ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == seq:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    await cmd("Page.enable")
    await cmd("Runtime.enable")
    await cmd("Emulation.setDeviceMetricsOverride", {
        "width": width,
        "height": height,
        "deviceScaleFactor": 1,
        "mobile": width < 600
    })
    await cmd("Page.navigate", {"url": url})
    await asyncio.sleep(2)

    # Check horizontal overflow
    eval_res = await cmd("Runtime.evaluate", {
        "expression": "({ overflow: document.documentElement.scrollWidth - window.innerWidth, title: document.title })",
        "returnByValue": True
    })
    val = eval_res["result"]["value"]
    print(f"[{width}px] {url} -> {val['title']} (overflow: {val['overflow']}px)")
    if val["overflow"] > 0:
        print(f"WARNING: Horizontal overflow of {val['overflow']}px on {url} at {width}px!")

    # Capture viewport screenshot
    res = await cmd("Page.captureScreenshot", {"format": "png"})
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(base64.b64decode(res["data"]))
    print(f"Saved: {out_file} ({len(res['data']) * 3 // 4} bytes)")

async def main():
    port = 5192
    server = TCPServer(("127.0.0.1", port), QuietHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    chrome = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        chrome_proc = subprocess.Popen([
            str(chrome),
            "--headless=new",
            "--hide-scrollbars",
            "--no-first-run",
            "--remote-debugging-port=9444",
            f"--user-data-dir={profile}"
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    tab = json.load(urllib.request.urlopen("http://127.0.0.1:9444/json"))[0]
                    break
                except Exception:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Chrome debugging port did not open")

            async with websockets.connect(tab["webSocketDebuggerUrl"], max_size=100_000_000) as ws:
                pages = [
                    ("terms", "terms/"),
                    ("privacy", "privacy/")
                ]
                resolutions = [
                    (360, 800),
                    (1440, 900)
                ]
                for page_name, path in pages:
                    url = f"http://127.0.0.1:{port}/{path}"
                    for w, h in resolutions:
                        out = OUT_DIR / f"{page_name}-{w}.png"
                        await capture_page(ws, url, w, h, out)
        finally:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)
            server.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
