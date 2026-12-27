# -*- coding: utf-8 -*-
"""BUYDESK 시장조사 포지셔닝 블록(#why) 390px 스크린샷 + 넘침/금지 문구 검증.
  python3 .qa/qa_buydesk_market_shot.py --base http://127.0.0.1:8199
"""
import os, sys, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8199")
ap.add_argument("--out", default="/workspace/downloads/buydesk-market-copy-390.png")
args = ap.parse_args()
BASE = args.base.rstrip("/")

MUST = [
    "소프트웨어가 아니라, 월 정액 구매담당 직원 0.15명 값",
    "중위연봉 3,800만 원", "375~417만 원", "[추정]",
    "월 980만 원", "월 1,980만 원", "월 3,980만 원",
    "[추정 · 수수료 5% 가정]",
    "직원 10~299인", "피부·성형·모발·동물 병의원",
    "의약품·의료기기 직접 매입/대금 수탁 없음",
]
BAD = ["bitcard1@", "010-6360-1849", "보장", "Supabase", "localStorage", "Storage"]


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        p = await ctx.new_page()
        await p.goto(BASE + "/buydesk/?t=market-shot", wait_until="domcontentloaded")
        await p.wait_for_timeout(2500)
        el = await p.query_selector("#why")
        await el.screenshot(path=args.out)
        info = await p.evaluate("""() => {
            const el = document.getElementById('why');
            const t = el ? el.innerText.replace(/\\s+/g,' ') : '';
            return {exists: !!el, text: t, sw: document.documentElement.scrollWidth, vw: innerWidth,
                    box: el ? {h: Math.round(el.getBoundingClientRect().height)} : null};
        }""")
        fails = []
        if not info["exists"]:
            fails.append("no #why")
        for m in MUST:
            if m not in info["text"]:
                fails.append("missing: " + m)
        for x in BAD:
            if x in info["text"]:
                fails.append("forbidden: " + x)
        if info["sw"] > info["vw"]:
            fails.append(f"overflow {info['sw']}>{info['vw']}")
        print("market block:", info["box"], "text_len:", len(info["text"]), "overflow:", info["sw"], "<=", info["vw"])
        print("RESULT:", "PASS" if not fails else "FAIL " + str(fails))
        print("saved", args.out)
        await b.close()
        return 0 if not fails else 1

sys.exit(asyncio.run(main()))
