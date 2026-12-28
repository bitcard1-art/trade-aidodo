# -*- coding: utf-8 -*-
"""트레이드 모바일 넘침 진단 — 폭별 scrollWidth / 넘치는 요소 목록.
  python3 .qa/diag_mobile_overflow.py [--base https://trade.aidodo.kr]
"""
import os, sys, argparse, asyncio, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"

JS = """() => {
  const vw = window.innerWidth;
  const de = document.documentElement, b = document.body;
  const out = [];
  const all = document.querySelectorAll('body *');
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    const right = r.right + window.scrollX, left = r.left + window.scrollX;
    if (right > vw + 1 || left < -1) {
      if (cs.position === 'fixed') continue;
      out.push({tag: el.tagName, id: el.id, cls: (el.className||'').toString().slice(0,80),
                l: Math.round(left), r: Math.round(right), w: Math.round(r.width),
                sw: el.scrollWidth, cw: el.clientWidth});
    }
  }
  // sort by right desc, take top 25
  out.sort((a,b)=> b.r - a.r);
  return {vw, deSW: de.scrollWidth, bodySW: b.scrollWidth, deCW: de.clientWidth,
          htmlOX: getComputedStyle(de).overflowX, bodyOX: getComputedStyle(b).overflowX,
          top: out.slice(0, 25), topCount: out.length};
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://trade.aidodo.kr")
    ap.add_argument("--paths", default="/,/buydesk/")
    args = ap.parse_args()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        for path in args.paths.split(","):
            for w in (360, 390, 412):
                ctx = await b.new_context(viewport={"width": w, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
                p = await ctx.new_page()
                errs = []
                p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                p.on("pageerror", lambda e: errs.append(str(e)))
                await p.goto(args.base + path + ("?t=diag" if "?" not in path else "&t=diag"), wait_until="domcontentloaded")
                await p.wait_for_timeout(2500)
                r = await p.evaluate(JS)
                # also domestic mode (switch to domestic to reveal notice)
                print(f"\n=== {path} @{w} === deSW={r['deSW']} bodySW={r['bodySW']} cw={r['deCW']} overflowX={r['htmlOX']}/{r['bodyOX']} over={r['topCount']} errs={len(errs)}")
                for t in r["top"][:12]:
                    print("  ", t["tag"], "#"+t["id"] if t["id"] else "", "."+t["cls"], f"l={t['l']} r={t['r']} w={t['w']} sw={t['sw']} cw={t['cw']}")
                if errs:
                    print("  console errors:", errs[:5])
                await ctx.close()
        await b.close()

asyncio.run(main())
