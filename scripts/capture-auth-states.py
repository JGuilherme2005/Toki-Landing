"""Capture every /auth/callback/ state (and a motion frame strip) with installed Chrome.

Local-only: it just opens the page with the query strings the page already understands.
Usage: python -I scripts/capture-auth-states.py <base-url> <out-dir> [label]
"""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import websockets
from PIL import Image

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
STATES = {
    "loading": ("", True),
    "ready": ("?token_hash=x&type=email", False),
    "confirmed": ("?flow=signup&code=abc", False),
    "recovery": ("?flow=recovery&code=abc", False),
    "expired": ("?error_code=otp_expired", False),
    "error": ("?error=access_denied", False),
}
SIZES = {"1280x800": (1280, 800, 1), "1366x768": (1366, 768, 1), "390x844": (390, 844, 2)}

async def main(base, out, label):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    prof = tempfile.mkdtemp()
    proc = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9333", f"--user-data-dir={prof}", "--hide-scrollbars", "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")); break
            except Exception: time.sleep(.2)
        ws_url = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
        async with websockets.connect(ws_url, max_size=None) as ws:
            seq = 0
            async def cmd(method, params=None):
                nonlocal seq; seq += 1
                await ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
                while True:
                    m = json.loads(await ws.recv())
                    if m.get("id") == seq: return m.get("result", {})
            async def shot(path, clip=None):
                p = {"format": "png"}
                if clip: p["clip"] = {**clip, "scale": 1}
                r = await cmd("Page.captureScreenshot", p)
                Path(path).write_bytes(base64.b64decode(r["data"]))
            await cmd("Page.enable")
            for size, (w, h, dpr) in SIZES.items():
                await cmd("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": dpr, "mobile": w < 500})
                for name, (q, nojs) in STATES.items():
                    await cmd("Emulation.setScriptExecutionDisabled", {"value": nojs})
                    await cmd("Page.navigate", {"url": base + q}); await asyncio.sleep(1.6)
                    await shot(out / f"{name}-{size}{label}.png")
            await cmd("Emulation.setScriptExecutionDisabled", {"value": False})
            # motion strip: 8 frames over ~8 s of the confirmed state (1280x800)
            await cmd("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})
            await cmd("Page.navigate", {"url": base + STATES["confirmed"][0]}); await asyncio.sleep(1.0)
            frames = []
            for i in range(8):
                p = out / f"_frame{i}.png"; await shot(p); frames.append(Image.open(p).crop((0, 120, 820, 800))); await asyncio.sleep(1.0)
            fw, fh = frames[0].size; sheet = Image.new("RGB", (fw * 4, fh * 2))
            for i, f in enumerate(frames): sheet.paste(f, ((i % 4) * fw, (i // 4) * fh))
            sheet.save(out / "motion-frames-confirmed.png")
            for i in range(8): (out / f"_frame{i}.png").unlink()
    finally:
        proc.terminate()

asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
