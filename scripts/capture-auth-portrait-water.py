"""Capture three portrait callback motion moments and a side-by-side strip."""
import asyncio
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets
from PIL import Image

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

async def main(url, out, width=390):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    profile = tempfile.mkdtemp()
    proc = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9334",
                             f"--user-data-dir={profile}", "--hide-scrollbars",
                             "--no-first-run", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9334/json"))
                break
            except Exception:
                time.sleep(.2)
        ws_url = next(tab["webSocketDebuggerUrl"] for tab in tabs if tab["type"] == "page")
        async with websockets.connect(ws_url, max_size=None) as ws:
            seq = 0
            async def cmd(method, params=None):
                nonlocal seq
                seq += 1
                await ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get("id") == seq:
                        return msg.get("result", {})
            await cmd("Page.enable")
            await cmd("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": 844, "deviceScaleFactor": 1, "mobile": True})
            await cmd("Page.navigate", {"url": url})
            frames = []
            for i, wait in enumerate((1.2, 3.4, 4.3)):
                await asyncio.sleep(wait)
                shot = await cmd("Page.captureScreenshot", {"format": "png"})
                path = out / f"portrait-water-{width}-{i + 1}.png"
                path.write_bytes(base64.b64decode(shot["data"]))
                frames.append(Image.open(path).convert("RGB"))
            strip = Image.new("RGB", (width * 3, 844))
            for i, frame in enumerate(frames):
                strip.paste(frame, (width * i, 0))
            strip.save(out / f"portrait-water-{width}x844-strip.png")
    finally:
        proc.terminate()

asyncio.run(main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 390))
