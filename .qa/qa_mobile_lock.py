# -*- coding: utf-8 -*-
"""trade.aidodo.kr 모바일 화면 고정·가로 넘침 0·BUYDESK 영상 위치 검증 (360/390/412).

  python3 .qa/qa_mobile_lock.py --base https://trade.aidodo.kr
  python3 .qa/qa_mobile_lock.py --base http://127.0.0.1:8199

검증
 1) /(글로벌·국내 모드) · /buydesk/ 360/390/412: documentElement.scrollWidth == innerWidth == body.scrollWidth
 2) 헤더(.site-header·.top-inner) · 모드 스위치(.mode-toggle) · 원산지 안내 바(.domestic-notice·.dn-inner) ·
    LIVE 통계 바(.mkt-ticker·.ticker-inner·.ticker-track) 내부 가로 넘침(scrollWidth>clientWidth) 0px
 3) 화면 밖으로 잘린 요소 0 (고정 위치·의도적 스크롤러 내부 제외)
 4) viewport meta 확대 잠금 · html/body overflow-x clip · touch-action pan-y · overscroll-behavior-x none
 5) 핀치(두 손가락 touchmove)·더블탭(dblclick) 기본동작 차단 / 모바일 입력창 font-size 16px
 6) 메인 / 에 BUYDESK 영상 없음(video·#buydesk-video·bdvid·mp4 src 0) / ☰ 서랍 'BUYDESK 소개 영상' → /buydesk/#video
 7) /buydesk/ #video 에 영상 정상 표시(video#bdVideo·source·poster·16:9 폭 화면 안)
 8) 콘솔 에러 0 · pageerror 0 / 390px 캡처
"""
import os, sys, json, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="https://trade.aidodo.kr")
ap.add_argument("--out", default="/workspace/downloads")
args = ap.parse_args()
BASE = args.base.rstrip("/")
OUT = args.out
os.makedirs(OUT, exist_ok=True)
TAG = "local" if ("127.0.0.1" in BASE or "localhost" in BASE) else "live"

R = {"base": BASE, "checks": [], "fail": [], "shots": [], "console_errors": [], "page_errors": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:400]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:400]) if detail and not cond else ""))


SCAN = r"""
() => {
  const vw = window.innerWidth;
  const de = document.documentElement, b = document.body;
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
    if (r.right > vw + 0.5 || r.left < -0.5) bad.push({tag: e.tagName, id: e.id, cls: String(e.className.baseVal !== undefined ? e.className.baseVal : e.className).slice(0, 40), l: Math.round(r.left), r: Math.round(r.right), txt: (e.textContent || '').trim().slice(0, 24)});
  }
  bad.sort((a, c) => (c.r - vw) - (a.r - vw));
  const m = document.querySelector('meta[name=viewport]');
  const hcs = getComputedStyle(de), bcs = getComputedStyle(b);
  const bars = {};
  for (const s of ['.site-header','.top-inner','.top-controls','.mode-toggle','.domestic-notice','.dn-inner','.dn-acts','.dn-foot','.mkt-ticker','.ticker-inner','.ticker-track','.bd-head','.bd-head-in','.bd-nav']) {
    const el = document.querySelector(s);
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none') continue;
    bars[s] = {sw: el.scrollWidth, cw: el.clientWidth, r: Math.round(el.getBoundingClientRect().right), l: Math.round(el.getBoundingClientRect().left)};
  }
  const smallInputs = [];
  const SKIP = {checkbox:1, radio:1, hidden:1, submit:1, button:1, reset:1, file:1, image:1, range:1, color:1};
  for (const el of document.querySelectorAll('input,select,textarea')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    if (el.tagName === 'INPUT' && SKIP[(el.getAttribute('type') || 'text').toLowerCase()]) continue;
    const fs = parseFloat(cs.fontSize);
    if (fs < 15.9) smallInputs.push({tag: el.tagName, id: el.id, type: el.getAttribute('type'), fs: fs});
  }
  return {vw, sw: de.scrollWidth, bsw: b.scrollWidth, bad: bad.slice(0, 8),
          vp: m ? m.getAttribute('content') : '', htmlOX: hcs.overflowX, bodyOX: bcs.overflowX,
          htmlTA: hcs.touchAction, bodyTA: bcs.touchAction, htmlOSB: hcs.overscrollBehaviorX, bodyOSB: bcs.overscrollBehaviorX,
          bars, smallInputs: smallInputs.slice(0, 5)};
}
"""

MAIN_VIDEO = r"""
() => {
  const vids = [...document.querySelectorAll('video')].map(v => ({id: v.id, srcs: [...v.querySelectorAll('source')].map(s => s.src), src: v.currentSrc || v.src || ''}));
  const rail = [...document.querySelectorAll('.trade-rail a')].find(a => (a.textContent || '').includes('BUYDESK'));
  const railV = [...document.querySelectorAll('.trade-rail a')].find(a => (a.textContent || '').includes('소개 영상'));
  return {videos: vids, videoCount: document.querySelectorAll('video').length,
          bdvSection: !!document.getElementById('buydesk-video'), bdvidClass: document.querySelectorAll('.bdvid').length,
          mp4Refs: [...document.querySelectorAll('source, a[href]')].filter(e => ((e.getAttribute('src') || e.getAttribute('href') || '')).includes('buydesk-sales')).length,
          railVideoHref: railV ? railV.getAttribute('href') : null, railVideoText: railV ? railV.textContent.trim() : null,
          railBpoHref: rail ? rail.getAttribute('href') : null};
}
"""

BUY_VIDEO = r"""
() => {
  const sec = document.getElementById('video');
  const v = document.getElementById('bdVideo');
  if (!sec || !v) return {exists: false};
  const sr = sec.getBoundingClientRect(), vr = v.getBoundingClientRect();
  const srcs = [...v.querySelectorAll('source')].map(s => s.getAttribute('src'));
  const poster = v.getAttribute('poster');
  const nav = [...document.querySelectorAll('.bd-nav a')].map(a => ({t: a.textContent.trim(), h: a.getAttribute('href')}));
  return {exists: true, secL: Math.round(sr.left), secR: Math.round(sr.right), secW: Math.round(sr.width),
          vL: Math.round(vr.left), vR: Math.round(vr.right), vW: Math.round(vr.width), vH: Math.round(vr.height),
          srcs, poster, preload: v.getAttribute('preload'), controls: v.hasAttribute('controls'),
          navVideo: nav.filter(n => (n.h || '') === '#video'), vw: innerWidth,
          h2: (sec.querySelector('h2') || {}).textContent || '', readyState: v.readyState};
}
"""


async def pinch_and_dblclick(page):
    return await page.evaluate("""() => {
      const res = {};
      try{
        const t = new Touch({identifier: 1, target: document.body, clientX: 120, clientY: 300});
        const t2 = new Touch({identifier: 2, target: document.body, clientX: 260, clientY: 300});
        const ev = new TouchEvent('touchmove', {touches: [t, t2], targetTouches: [t, t2], bubbles: true, cancelable: true});
        document.body.dispatchEvent(ev);
        res.pinchPrevented = ev.defaultPrevented;
      }catch(e){ res.pinchErr = String(e); }
      try{
        const d = new MouseEvent('dblclick', {bubbles: true, cancelable: true});
        document.body.dispatchEvent(d);
        res.dblPrevented = d.defaultPrevented;
      }catch(e){ res.dblErr = String(e); }
      const m = document.querySelector('meta[name=viewport]');
      res.vp = m ? m.getAttribute('content') : '';
      res.scrollX = window.scrollX;
      res.visualScale = window.visualViewport ? window.visualViewport.scale : null;
      return res;
    }""")


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        sizes = [(360, 780), (390, 844), (412, 915)]
        for w, h in sizes:
            for path in ["/", "/?mode=domestic", "/buydesk/"]:
                tag = f"{w} {path}"
                ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
                page = await ctx.new_page()
                page.on("pageerror", lambda e, t=tag: R["page_errors"].append(t + ":" + str(e)[:200]))
                page.on("console", lambda m, t=tag: R["console_errors"].append(t + ":" + m.text[:200]) if m.type == "error" else None)
                resp = await page.goto(BASE + path + (("&" if "?" in path else "?") + "ml=1"), wait_until="domcontentloaded")
                await page.wait_for_timeout(2600)
                check(f"{tag} 첫 응답 200", bool(resp and resp.status == 200), resp.status if resp else None)
                r = await page.evaluate(SCAN)
                check(f"{tag} 가로 넘침 0px (scrollWidth==innerWidth==body.scrollWidth)", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"] and r["sw"] == r["vw"], r)
                check(f"{tag} 잘린 요소 0건", not r["bad"], r["bad"])
                over_bars = {k: v for k, v in r["bars"].items() if v["sw"] > v["cw"] + 0.5 or v["l"] < -1 or v["r"] > r["vw"] + 0.5}
                check(f"{tag} 헤더·스위치·원산지·LIVE 바 내부/외부 넘침 0px", not over_bars, over_bars)
                check(f"{tag} viewport 확대 잠금 meta", "maximum-scale=1" in r["vp"] and "user-scalable=no" in r["vp"] and "minimum-scale=1" in r["vp"], r["vp"])
                check(f"{tag} html/body overflow-x clip", r["htmlOX"] in ("clip", "hidden") and r["bodyOX"] in ("clip", "hidden"), (r["htmlOX"], r["bodyOX"]))
                check(f"{tag} html/body touch-action pan-y", r["htmlTA"] == "pan-y" and r["bodyTA"] == "pan-y", (r["htmlTA"], r["bodyTA"]))
                check(f"{tag} overscroll-behavior-x none", r["htmlOSB"] in ("none", "contain") and r["bodyOSB"] in ("none", "contain"), (r["htmlOSB"], r["bodyOSB"]))
                check(f"{tag} 모바일 입력창 font-size 16px", not r["smallInputs"], r["smallInputs"])
                eb = await pinch_and_dblclick(page)
                check(f"{tag} 핀치 줌 차단 · 더블탭 확대 차단", eb.get("pinchPrevented") is True and eb.get("dblPrevented") is True, eb)

                if path == "/":
                    mv = await page.evaluate(MAIN_VIDEO)
                    check(f"{tag} 메인에 BUYDESK 영상 없음 (video 0·#buydesk-video 0·bdvid 0·mp4 0)", mv["videoCount"] == 0 and not mv["bdvSection"] and mv["bdvidClass"] == 0 and mv["mp4Refs"] == 0, mv)
                    check(f"{tag} ☰ 서랍 'BUYDESK 소개 영상' → /buydesk/#video", mv["railVideoHref"] == "/buydesk/#video" and mv["railBpoHref"] == "/buydesk/", mv)
                if path == "/buydesk/":
                    bv = await page.evaluate(BUY_VIDEO)
                    okv = (bv.get("exists") and bv["vL"] >= 0 and bv["vR"] <= bv["vw"] + 0.5 and bv["vW"] > 0 and bv["vH"] > 0 and len(bv["srcs"]) >= 2 and bv["poster"] and bv["controls"] and len(bv["navVideo"]) >= 1)
                    check(f"{tag} #video 에 영상 정상 표시 (video#bdVideo·source 2·poster·controls·화면 안)", okv, bv)

                if path == "/" and w == 390:
                    await page.screenshot(path=f"{OUT}/trade-mobile-lock-390-top-{TAG}.png")
                    R["shots"].append(f"{OUT}/trade-mobile-lock-390-top-{TAG}.png")
                    # 국내 모드 안내 바 포함 캡처
                    await page.goto(BASE + "/?mode=domestic&ml=1&shot=1", wait_until="domcontentloaded")
                    await page.wait_for_timeout(2000)
                    await page.screenshot(path=f"{OUT}/trade-mobile-lock-390-domestic-{TAG}.png")
                    R["shots"].append(f"{OUT}/trade-mobile-lock-390-domestic-{TAG}.png")
                if path == "/" and w == 390:
                    # 실제 클릭: ☰ 서랍 → 'BUYDESK 소개 영상' → /buydesk/#video 이동·영상 섹션 화면 안
                    await page.evaluate("window.scrollTo(0,0)")
                    await page.click("#railOpen"); await page.wait_for_timeout(250)
                    link = page.locator(".trade-rail a", has_text="소개 영상").first
                    await link.click()
                    try:
                        await page.wait_for_url("**/buydesk/**", timeout=15000)
                    except Exception:
                        pass
                    await page.wait_for_timeout(2200)
                    nv = await page.evaluate("() => { const v = document.getElementById('video'); const r = v ? v.getBoundingClientRect() : null; return {url: location.href, hasVideo: !!document.getElementById('bdVideo'), top: r ? Math.round(r.top) : null, vw: innerWidth, sw: document.documentElement.scrollWidth}; }")
                    check(f"{tag} ☰ 서랍 클릭 → /buydesk/#video 이동 + 영상 섹션 화면 안", "/buydesk/" in nv["url"] and "#video" in nv["url"] and nv["hasVideo"] and nv["top"] is not None and -50 <= nv["top"] <= 400 and nv["sw"] <= nv["vw"], nv)
                if path == "/buydesk/" and w == 390:
                    await page.evaluate("document.documentElement.style.scrollBehavior='auto'; document.getElementById('video').scrollIntoView({block:'start'}); window.scrollBy(0,-70)")
                    await page.wait_for_timeout(700)
                    await page.screenshot(path=f"{OUT}/trade-mobile-lock-buydesk-video-390-{TAG}.png")
                    R["shots"].append(f"{OUT}/trade-mobile-lock-buydesk-video-390-{TAG}.png")
                await ctx.close()

        # 서브페이지 넘침·잠금 (360/390) — 404·privacy·terms·ai-trade-guide
        for w in (360, 390):
            for path in ["/404.html", "/privacy.html", "/terms.html", "/ai-trade-guide/"]:
                tag = f"{w} {path}"
                ctx = await browser.new_context(viewport={"width": w, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
                page = await ctx.new_page()
                page.on("console", lambda m, t=tag: R["console_errors"].append(t + ":" + m.text[:200]) if m.type == "error" else None)
                await page.goto(BASE + path + "?ml=1", wait_until="domcontentloaded")
                await page.wait_for_timeout(700)
                r = await page.evaluate(SCAN)
                check(f"{tag} 가로 넘침 0px · 잘림 0 · viewport 잠금", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"] and not r["bad"] and "maximum-scale=1" in r["vp"] and "user-scalable=no" in r["vp"], r)
                await ctx.close()

        await browser.close()

    cerr = R["console_errors"]
    if TAG == "local":
        cerr = [e for e in cerr if ("CORS" not in e and "ERR_FAILED" not in e and "api.aidodo.kr" not in e)]
    check("콘솔 에러 0" + (" (로컬 CORS 제외)" if TAG == "local" else ""), not cerr, cerr[:4])
    check("페이지 에러 0", not R["page_errors"], R["page_errors"][:4])
    R["ok"] = len(R["fail"]) == 0
    print(f"\nRESULT: {len(R['checks']) - len(R['fail'])}/{len(R['checks'])} PASS" + ("" if R["ok"] else f" — FAIL: {R['fail']}"))
    outj = os.path.join(ROOT, ".qa", f"qa_mobile_lock_{TAG}_result.json")
    with open(outj, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("saved", outj)
    return 0 if R["ok"] else 1


sys.exit(asyncio.run(main()))
