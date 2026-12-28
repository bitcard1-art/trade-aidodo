# -*- coding: utf-8 -*-
"""헤더·모드 스위치·원산지 안내 바·LIVE 통계 바의 내부 가로 넘침(scrollWidth>clientWidth) 측정."""
import os, sys, argparse, asyncio, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"

JS = """() => {
  const sel = ['.site-header','.top-inner','.top-controls','.mode-toggle','.domestic-notice','.dn-inner','.dn-acts','.dn-foot',
               '.mkt-ticker','.ticker-inner','.ticker-track','.gate2','.gate2-grid','.bd-head','.bd-head-in','.bd-nav'];
  const out = {};
  for (const s of sel) {
    const el = document.querySelector(s);
    if (!el) continue;
    const r = el.getBoundingClientRect();
    out[s] = {sw: el.scrollWidth, cw: el.clientWidth, w: Math.round(r.width), l: Math.round(r.left), r: Math.round(r.right),
              ovx: getComputedStyle(el).overflowX, disp: getComputedStyle(el).display};
  }
  return {vw: innerWidth, deSW: document.documentElement.scrollWidth, bodySW: document.body.scrollWidth, els: out,
          domesticVisible: !document.getElementById('domesticNotice')?.classList.contains('hidden')};
}"""

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://trade.aidodo.kr")
    args = ap.parse_args()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox","--disable-dev-shm-usage"])
        for path in ["/?mode=domestic", "/buydesk/"]:
            for w in (360, 390, 412):
                ctx = await b.new_context(viewport={"width": w, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
                p = await ctx.new_page()
                await p.goto(args.base + path + ("&x=1" if "?" in path else "?x=1"), wait_until="domcontentloaded")
                await p.wait_for_timeout(2200)
                r = await p.evaluate(JS)
                print(f"\n=== {path} @{w} === deSW={r['deSW']} vw={r['vw']} dom={r['domesticVisible']}")
                for k, v in r["els"].items():
                    flag = "OVER" if v["sw"] > v["cw"] + 0.5 else "ok"
                    print(f"  {flag:4} {k:18} sw={v['sw']:4} cw={v['cw']:4} w={v['w']} l={v['l']} r={v['r']} ovx={v['ovx']} disp={v['disp']}")
                await ctx.close()
        await b.close()

asyncio.run(main())
