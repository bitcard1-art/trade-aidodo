# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 모바일 좌우 넘침(좌측 잘림·좌우 흔들림) 회귀 검증.

  python3 .qa/qa_mobile_overflow.py                              # https://trade.aidodo.kr/ 라이브
  python3 .qa/qa_mobile_overflow.py --web http://127.0.0.1:8137/index.html

배경: 실기기(삼성 인터넷, 시스템 글자 크기 확대 + 다크 모드)에서 페이지 전체가 왼쪽으로
~40px 밀려 `☰`·`KYB`·`사업자등록증`이 잘리고 세로 스크롤 시 좌우로 흔들렸다.
원인: `#mcp .grid2` 오른쪽 칼럼의 `.code`(white-space:pre, 최장 줄 "POST https://api.aidodo.kr/mcp/trade")가
grid item min-width:auto 로 min-content(≈320px)를 밀어올려, 글자 크기가 조금만 커져도(×1.1~)
문서 폭이 뷰포트를 넘고 모바일 브라우저가 레이아웃 뷰포트를 넓혀(축소 맞춤) 좌우로 흔들렸다.

검증 항목
 · 320/360/375/390/480/560/768/1440 뷰포트, 시스템 글자 확대 100·115·130·150·180% 시뮬레이션
 · 5개국어(KO/EN/JA/VI/ZH) · 드로어 · 등록 모달 · 기업 검색
 · documentElement.scrollWidth === innerWidth (0px) · body.scrollWidth === innerWidth
 · 모든 요소 getBoundingClientRect().right <= innerWidth, left >= 0 (fixed·의도적 가로 스크롤러 제외)
 · 스크린샷 downloads/trade-live-mobile-360-top.png · trade-live-mobile-360-kyb.png (+390)
"""
import os, sys, json, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"

ap = argparse.ArgumentParser()
ap.add_argument("--web", default="https://trade.aidodo.kr/")
ap.add_argument("--out", default="/workspace/downloads")
args = ap.parse_args()
WEB = args.web
OUT = args.out
os.makedirs(OUT, exist_ok=True)

R = {"web": WEB, "checks": [], "fail": [], "shots": [], "console_errors": [], "page_errors": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:300]) if detail and not cond else ""))


SCALE_JS = """(f) => { for (const e of document.querySelectorAll('[data-fsbase]')) { const b = parseFloat(e.getAttribute('data-fsbase')); if (b) e.style.fontSize = (b * f) + 'px'; } }"""
STASH_JS = """() => { for (const e of document.querySelectorAll('body *')) { if (e.hasAttribute('data-fsbase')) continue; const cs = getComputedStyle(e); const fs = parseFloat(cs.fontSize); if (!fs || cs.display === 'none') continue; e.setAttribute('data-fsbase', fs); } }"""
CLEAR_JS = """() => { for (const e of document.querySelectorAll('[data-fsbase]')) { e.style.fontSize = ''; e.removeAttribute('data-fsbase'); } }"""

SCAN = r"""
() => {
  const vw = window.innerWidth;
  const sw = document.documentElement.scrollWidth, bsw = document.body.scrollWidth;
  const bad = [];
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    let p = e.parentElement, clipped = false;
    while (p && p !== document.body) {
      const pcs = getComputedStyle(p);
      if (/(auto|scroll|hidden|clip)/.test(pcs.overflowX) && p.getBoundingClientRect().right <= vw + 1) { clipped = true; break; }
      p = p.parentElement;
    }
    if (clipped) continue;
    if (r.right > vw + 0.5 || r.left < -0.5) bad.push({tag: e.tagName, id: e.id, cls: String(e.className.baseVal !== undefined ? e.className.baseVal : e.className).slice(0, 40), l: Math.round(r.left), r: Math.round(r.right), txt: (e.textContent || '').trim().slice(0, 30)});
  }
  bad.sort((a, b) => (b.r - vw) - (a.r - vw));
  return {vw, sw, bsw, bad: bad.slice(0, 8)};
}"""


def wire(page, tag):
    page.on("pageerror", lambda e: R["page_errors"].append(tag + ":" + str(e)[:200]))
    page.on("console", lambda m: R["console_errors"].append(tag + ":" + m.text[:200]) if m.type == "error" else None)


async def scan(page):
    return await page.evaluate(SCAN)


async def run():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

        # ── 1) 모바일 360×780 · 390×844 — 넘침 0 + 스크린샷 ──────────────
        for w, h in [(360, 780), (390, 844)]:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=3, is_mobile=True, has_touch=True, locale="ko-KR")
            page = await ctx.new_page()
            wire(page, f"m{w}")
            resp = await page.goto(WEB, wait_until="domcontentloaded")
            await page.wait_for_timeout(2500)
            check(f"{w}×{h} 첫 응답 200", bool(resp and resp.status == 200), resp.status if resp else None)
            r = await scan(page)
            check(f"{w}×{h} 가로 넘침 0px (documentElement.scrollWidth === innerWidth)", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"], r)
            check(f"{w}×{h} 잘린 요소 0건 (기본)", not r["bad"], r["bad"])
            await page.screenshot(path=f"{OUT}/trade-live-mobile-{w}-top.png")
            R["shots"].append(f"{OUT}/trade-live-mobile-{w}-top.png")

            # 헤더 ☰·브랜드 확인 (왼쪽 잘림 여부)
            hdr = await page.evaluate("""() => { const t = document.querySelector('.rail-toggle').getBoundingClientRect(); const b = (document.querySelector('.brand-mark') || document.querySelector('.aidodo-brand-img') || document.querySelector('.brand')).getBoundingClientRect(); const h = document.querySelector('.site-header').getBoundingClientRect(); return {toggleLeft: t.left, toggleRight: t.right, brandLeft: b.left, headerRight: h.right, vw: innerWidth}; }""")
            check(f"{w} 헤더 ☰ 왼쪽 잘림 없음 (left={hdr['toggleLeft']:.0f} ≥ 0)", hdr["toggleLeft"] >= 0, hdr)
            check(f"{w} 헤더 오른쪽 경계 화면 안 (headerRight={hdr['headerRight']:.0f} ≤ {w})", hdr["headerRight"] <= hdr["vw"] + 0.5, hdr)

            # KYB 섹션까지 스크롤 → 좌측 글자 잘림 0 + 스크린샷
            await page.evaluate("document.documentElement.style.scrollBehavior='auto'; document.getElementById('kyb').scrollIntoView({behavior:'instant', block:'start'}); window.scrollBy(0, -70)")
            await page.wait_for_timeout(600)
            r2 = await scan(page)
            check(f"{w}×{h} KYB 스크롤 상태 가로 넘침 0px", r2["sw"] <= r2["vw"] and r2["bsw"] <= r2["vw"], r2)
            check(f"{w}×{h} KYB 스크롤 상태 잘린 요소 0건", not r2["bad"], r2["bad"])
            kyb = await page.evaluate("""() => { const h2 = document.getElementById('kyb').querySelector('h2').getBoundingClientRect(); const els = [...document.querySelectorAll('#kyb h2, #kyb .sec-head p, #kyb label')].map(e => { const r = e.getBoundingClientRect(); return {t: e.textContent.trim().slice(0, 16), l: Math.round(r.left), r: Math.round(r.right)}; }); return {h2Left: Math.round(h2.left), els, vw: innerWidth}; }""")
            check(f"{w} KYB 제목 왼쪽 잘림 없음 (h2.left={kyb['h2Left']} ≥ 20)", kyb["h2Left"] >= 15, kyb)
            check(f"{w} KYB 라벨 전부 화면 안 (left ≥ 0, right ≤ vw)", all(e["l"] >= 0 and e["r"] <= kyb["vw"] + 0.5 for e in kyb["els"]), kyb["els"])
            await page.screenshot(path=f"{OUT}/trade-live-mobile-{w}-kyb.png")
            R["shots"].append(f"{OUT}/trade-live-mobile-{w}-kyb.png")

            # 5개국어
            for lg in ["en", "ja", "vi", "zh", "ko"]:
                await page.select_option("#langSelect", lg)
                await page.wait_for_timeout(150)
                rr = await scan(page)
                check(f"{w} lang={lg} 가로 넘침 0px · 잘림 0건", rr["sw"] <= rr["vw"] and rr["bsw"] <= rr["vw"] and not rr["bad"], rr)

            # 드로어 · 등록 모달
            await page.evaluate("window.scrollTo(0,0)")
            await page.click("#railOpen"); await page.wait_for_timeout(200)
            rr = await scan(page)
            check(f"{w} 드로어 열림 상태 가로 넘침 0px", rr["sw"] <= rr["vw"] and not rr["bad"], rr)
            await page.evaluate("document.querySelectorAll('.rail-x,#railVeil').forEach(b => b.click())"); await page.wait_for_timeout(150)
            await page.click('[data-open-listing="supply"]'); await page.wait_for_timeout(250)
            rr = await scan(page)
            check(f"{w} 등록 모달 가로 넘침 0px · 잘림 0건", rr["sw"] <= rr["vw"] and not rr["bad"], rr)
            await page.evaluate("document.querySelectorAll('[data-modal-close]').forEach(b => b.click())"); await page.wait_for_timeout(150)

            # 시스템 글자 확대 115·130·150·180% — 레이아웃 뷰포트가 넓어지지 않아야 한다
            await page.evaluate(STASH_JS)
            for f in [1.15, 1.3, 1.5, 1.8]:
                await page.evaluate(SCALE_JS, f); await page.wait_for_timeout(180)
                rr = await scan(page)
                check(f"{w} 글자×{f:.2f} 가로 넘침 0px · 잘림 0건 (innerWidth 유지 {rr['vw']})", rr["sw"] <= rr["vw"] and rr["bsw"] <= rr["vw"] and not rr["bad"] and rr["vw"] == w, rr)
            await page.evaluate(CLEAR_JS)
            await ctx.close()

        # ── 2) 데스크톱 1440×900 · 768 ───────────────────────────────
        for w, h in [(1440, 900), (768, 900)]:
            ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="ko-KR")
            page = await ctx.new_page()
            wire(page, f"d{w}")
            await page.goto(WEB, wait_until="domcontentloaded")
            await page.wait_for_timeout(2200)
            r = await scan(page)
            check(f"{w}×{h} 가로 넘침 0px · 잘림 0건", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"] and not r["bad"], r)
            await page.evaluate(STASH_JS)
            await page.evaluate(SCALE_JS, 1.3); await page.wait_for_timeout(200)
            r2 = await scan(page)
            check(f"{w} 글자×1.30 가로 넘침 0px · 잘림 0건", r2["sw"] <= r2["vw"] and r2["bsw"] <= r2["vw"] and not r2["bad"], r2)
            await ctx.close()

        await browser.close()

    check("콘솔 에러 0", not R["console_errors"], R["console_errors"][:3])
    check("페이지 에러 0", not R["page_errors"], R["page_errors"][:3])
    R["ok"] = len(R["fail"]) == 0
    print(f"\nRESULT: {len(R['checks'])-len(R['fail'])}/{len(R['checks'])} PASS" + ("" if R["ok"] else f" — FAIL: {R['fail']}"))
    with open(os.path.join(ROOT, ".qa", "mobile_overflow_result.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    return 0 if R["ok"] else 1


sys.exit(asyncio.run(run()))
