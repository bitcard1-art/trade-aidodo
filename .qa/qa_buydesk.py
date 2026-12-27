# -*- coding: utf-8 -*-
"""BUYDESK 1단계 프론트 + 첫 화면 2입구(trade.aidodo.kr / · /buydesk/) 검증 — 2026-12-27

  python3 .qa/qa_buydesk_20261227.py --base http://127.0.0.1:8199
  python3 .qa/qa_buydesk_20261227.py --base https://trade.aidodo.kr

검증: 360×800 · 390×844 · 412×915 · 1440×900
  · documentElement.scrollWidth <= innerWidth (overflow-x 0px) · 잘린 요소 0건
  · CLS < 0.05 · pageerror 0 · 금지 정보 0건
  · 메인 2입구(BUYDESK ↔ 글로벌 무역장터) · 기존 글로벌 무역장터 보존 요소
  · BUYDESK 랜딩(정의·3등급 가격·파일럿 조건·시작하기 버튼 상단+가격표 아래)
  · 워크스페이스 7탭 렌더 · 업종 템플릿(병원 포함) · 요청→견적→승인→발주→납품→TRACE 흐름
  · 스크린샷 downloads/buydesk-home-390.png · buydesk-landing-390.png · buydesk-workspace-390.png
"""
import os, sys, json, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"
OUT = "/workspace/downloads"
SHOTS = os.path.join(ROOT, ".qa", "shots")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8199")
ap.add_argument("--tag", default="local")
args = ap.parse_args()
BASE = args.base.rstrip("/")

R = {"base": BASE, "checks": [], "fail": [], "shots": [], "page_errors": [], "console_errors": [], "cls": {}}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:400]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:400]) if detail and not cond else ""))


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
}
"""

CLS_JS = r"""
() => new Promise(res => {
  let v = 0;
  try { new PerformanceObserver(list => { for (const e of list.getEntries()) { if (!e.hadRecentInput) v += e.value; } }).observe({type: 'layout-shift', buffered: true}); } catch(e) {}
  setTimeout(() => res(Math.round(v * 10000) / 10000), 250);
})
"""

OVERLAP_JS = r"""
() => {
  // 같은 부모 안에서 형제 요소끼리 서로 겹치는지(텍스트 카드 겹침) 간단 점검 — 겹침 0건 기대
  const out = [];
  const els = [...document.querySelectorAll('.gate-card, .bd-quote, .bd-plan, .bd-step, .bd-tab, .bd-btn, .bd-tpl, .ppr')];
  for (let i = 0; i < els.length; i++) {
    for (let j = i + 1; j < els.length; j++) {
      const a = els[i].getBoundingClientRect(), b = els[j].getBoundingClientRect();
      if (a.width === 0 || b.width === 0) continue;
      if (els[i].contains(els[j]) || els[j].contains(els[i])) continue;
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 2 && oy > 2) out.push({a: els[i].className, b: els[j].className, ox: Math.round(ox), oy: Math.round(oy)});
    }
  }
  return out.slice(0, 6);
}
"""

FORBIDDEN = ["bitcard1@gmail.com", "010-6360-1849", "단가 절감 보장", "효과 보장", "보장"]


def wire(page, tag):
    page.on("pageerror", lambda e: R["page_errors"].append(tag + ":" + str(e)[:200]))
    page.on("console", lambda m: R["console_errors"].append(tag + ":" + m.text[:200]) if m.type == "error" else None)


async def scan(page):
    return await page.evaluate(SCAN)


async def cls(page):
    return await page.evaluate(CLS_JS)


async def main_checks(browser, w, h, shot=None):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 500 else 1, is_mobile=(w < 500), has_touch=(w < 500), locale="ko-KR")
    page = await ctx.new_page()
    wire(page, f"main{w}")
    resp = await page.goto(BASE + "/?lang=ko", wait_until="domcontentloaded")
    await page.wait_for_timeout(2500)
    c = await cls(page)
    R["cls"][f"main-{w}"] = c
    check(f"[main {w}×{h}] HTTP 200", bool(resp and resp.status == 200), resp.status if resp else None)
    r = await scan(page)
    check(f"[main {w}] 가로 넘침 0px (scrollWidth {r['sw']} ≤ innerWidth {r['vw']})", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"], r)
    check(f"[main {w}] 잘린 요소 0건", not r["bad"], r["bad"])
    check(f"[main {w}] CLS < 0.05 (={c})", c < 0.05, c)
    ov = await page.evaluate(OVERLAP_JS)
    check(f"[main {w}] 2입구 카드 겹침 0건", not ov, ov)

    g = await page.evaluate("""() => {
      const bpo = document.getElementById('gateBpo'), tr = document.getElementById('gateTrade');
      if (!bpo || !tr) return null;
      const rb = bpo.getBoundingClientRect(), rt = tr.getBoundingClientRect();
      const hero = document.getElementById('heroTitle');
      return {
        bpoHref: bpo.getAttribute('href'), tradeHref: tr.getAttribute('href'),
        bpoText: bpo.innerText.replace(/\\s+/g,' ').trim(), tradeText: tr.innerText.replace(/\\s+/g,' ').trim(),
        bpoTop: Math.round(rb.top + scrollY), tradeTop: Math.round(rt.top + scrollY), heroTop: Math.round(hero.getBoundingClientRect().top + scrollY),
        market: !!document.getElementById('market'), neg: !!document.getElementById('negotiations'),
        kyb: !!document.getElementById('kyb'), mcp: !!document.getElementById('mcp'), howto: !!document.getElementById('howto'),
        railBuy: !!document.querySelector('.rail-nav a[href="/buydesk/"]'), footBuy: !!document.querySelector('footer a[href="/buydesk/"]'),
        text: document.body.innerText
      };
    }""")
    check(f"[main {w}] 2입구 존재", bool(g), g is None)
    if g:
        check(f"[main {w}] 입구1 BUYDESK → /buydesk/", g["bpoHref"] == "/buydesk/", g["bpoHref"])
        check(f"[main {w}] 입구1 문구 (구매담당 대행·월 정액·재고/여신 0원)", ("1~300인 기업 구매담당 대행" in g["bpoText"] and "월 정액" in g["bpoText"] and "재고/여신 0원" in g["bpoText"]), g["bpoText"])
        check(f"[main {w}] 입구2 글로벌 무역장터 (FOB 2~3%·오픈테스트 무료)", ("글로벌 무역장터" in g["tradeText"] and "FOB 2~3%" in g["tradeText"] and "오픈테스트 무료" in g["tradeText"]), g["tradeText"])
        check(f"[main {w}] 입구가 히어로(h1)보다 위", g["bpoTop"] < g["heroTop"] and g["tradeTop"] < g["heroTop"], (g["bpoTop"], g["heroTop"]))
        check(f"[main {w}] 글로벌 무역장터 기존 화면 보존 (#market·#negotiations·#kyb·#mcp·#howto)", g["market"] and g["neg"] and g["kyb"] and g["mcp"] and g["howto"], g)
        check(f"[main {w}] 서랍·푸터에 BUYDESK 링크", g["railBuy"] and g["footBuy"], (g["railBuy"], g["footBuy"]))
        bad = [f for f in FORBIDDEN if f in g["text"]]
        check(f"[main {w}] 금지 정보 0건", not bad, bad)

    if shot:
        await page.screenshot(path=shot)
        R["shots"].append(shot)

    # 5개국어 전환 — 2입구 번역 + 넘침 0
    if w in (390, 1440):
        for lg in ["en", "ja", "vi", "zh", "ko"]:
            await page.select_option("#langSelect", lg)
            await page.wait_for_timeout(200)
            rr = await scan(page)
            txt = await page.evaluate("() => document.getElementById('gateBpo').innerText + ' | ' + document.getElementById('gateTrade').innerText")
            ok = rr["sw"] <= rr["vw"] and not rr["bad"]
            if lg == "en":
                ok = ok and ("BUYDESK Purchase BPO" in txt) and ("FOB 2–3%" in txt)
            check(f"[main {w} lang={lg}] 넘침 0 · 2입구 번역", ok, (txt[:120], rr["bad"][:2]))
    await ctx.close()


async def buydesk_checks(browser, w, h, landing_shot=None, ws_shot=None):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 500 else 1, is_mobile=(w < 500), has_touch=(w < 500), locale="ko-KR")
    page = await ctx.new_page()
    wire(page, f"bd{w}")
    resp = await page.goto(BASE + "/buydesk/", wait_until="domcontentloaded")
    await page.wait_for_timeout(2600)
    c = await cls(page)
    R["cls"][f"buydesk-{w}"] = c
    check(f"[buydesk {w}×{h}] HTTP 200", bool(resp and resp.status == 200), resp.status if resp else None)
    r = await scan(page)
    check(f"[buydesk {w}] 가로 넘침 0px (scrollWidth {r['sw']} ≤ innerWidth {r['vw']})", r["sw"] <= r["vw"] and r["bsw"] <= r["vw"], r)
    check(f"[buydesk {w}] 잘린 요소 0건", not r["bad"], r["bad"])
    check(f"[buydesk {w}] CLS < 0.05 (={c})", c < 0.05, c)
    ov = await page.evaluate(OVERLAP_JS)
    check(f"[buydesk {w}] 카드·버튼 겹침 0건", not ov, ov)

    L = await page.evaluate("""() => {
      const t = document.body.innerText.replace(/\\s+/g,' ');
      const starts = [...document.querySelectorAll('a[data-start]')].map(a => { const r = a.getBoundingClientRect(); return {top: Math.round(r.top + scrollY), txt: a.innerText.trim(), href: a.getAttribute('href')}; });
      const pricing = document.getElementById('pricing').getBoundingClientRect();
      const plans = [...document.querySelectorAll('.bd-plan')].map(p => p.innerText.replace(/\\s+/g,' ').trim());
      const pilot = document.querySelector('.bd-pilot').innerText.replace(/\\s+/g,' ').trim();
      return {t, starts, pricingTop: Math.round(pricing.top + scrollY), plans, pilot, mode: document.getElementById('modeChip').innerText};
    }""")
    txt = L["t"]
    check(f"[buydesk {w}] 한 줄 정의 문구", "구매담당 직원 1명" in txt and "판크 명함 + AI 사전 조율" in txt and "월 정액" in txt, txt[:160])
    check(f"[buydesk {w}] 3등급 가격 (49만/99만/199만 · VAT 별도 · [협의 예정])",
          all(x in txt for x in ["49만", "99만", "199만", "VAT 별도", "[협의 예정]"]), L["plans"])
    check(f"[buydesk {w}] 파일럿 조건 (첫 달 49만 차감·세팅비 0원·자동갱신 없음·해지 시 기록 기업 소유)",
          ("첫 달 49만 원" in L["pilot"] and "정식 전환 시 차감" in L["pilot"] and "세팅비 0원" in L["pilot"] and "자동갱신 없음" in L["pilot"] and "기록은 기업 소유" in L["pilot"]), L["pilot"])
    top_starts = [s for s in L["starts"] if s["top"] < L["pricingTop"]]
    below_starts = [s for s in L["starts"] if s["top"] > L["pricingTop"]]
    check(f"[buydesk {w}] 시작하기 버튼 — 상단(히어로) 1개 이상", len(top_starts) >= 1 and all("시작하기 →" in s["txt"] for s in top_starts), L["starts"])
    check(f"[buydesk {w}] 시작하기 버튼 — 가격표 아래 1개 이상", len(below_starts) >= 1, L["starts"])
    check(f"[buydesk {w}] 시연 체험·백엔드 상태 표시", ("시연 체험" in L["mode"]) or ("서버 연결됨" in L["mode"]), L["mode"])
    bad = [f for f in FORBIDDEN if f in txt]
    check(f"[buydesk {w}] 금지 정보 0건", not bad, bad)

    if landing_shot:
        await page.screenshot(path=landing_shot)
        R["shots"].append(landing_shot)

    # 워크스페이스로 스크롤 → 스크린샷
    await page.evaluate("document.documentElement.style.scrollBehavior='auto'; const e=document.getElementById('ws'); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 58);")
    await page.wait_for_timeout(400)
    r2 = await scan(page)
    check(f"[buydesk {w}] 워크스페이스 스크롤 상태 넘침 0px·잘림 0건", r2["sw"] <= r2["vw"] and not r2["bad"], r2)
    if ws_shot:
        await page.screenshot(path=ws_shot)
        R["shots"].append(ws_shot)

    # 7탭 모두 렌더 + 넘침 확인
    tabs = await page.evaluate("() => [...document.querySelectorAll('.bd-tab')].map(b => b.innerText.trim())")
    check(f"[buydesk {w}] 워크스페이스 7탭 존재", len(tabs) == 7, tabs)
    for i in range(7):
        await page.click(f'[data-tab-go="{i}"]')
        await page.wait_for_timeout(250)
        rr = await scan(page)
        check(f"[buydesk {w}] 탭{i+1} 넘침 0 · 잘림 0", rr["sw"] <= rr["vw"] and not rr["bad"], rr["bad"])
        if w == 390:
            await page.screenshot(path=os.path.join(SHOTS, f"buydesk-ws-tab{i+1}-390.png"))

    # 업종 템플릿 — 병원 템플릿
    await page.click('[data-tab-go="1"]'); await page.wait_for_timeout(250)
    tpls = await page.evaluate("() => [...document.querySelectorAll('.bd-tpl')].map(b => b.innerText.trim())")
    check(f"[buydesk {w}] 업종 템플릿 목록에 병원 템플릿 포함", any("병원(피부·성형·모발·동물) 구매담당 템플릿" in t for t in tpls), tpls)
    await page.click('[data-tpl="clinic"]'); await page.wait_for_timeout(300)
    cl = await page.evaluate("() => ({note: document.querySelector('.bd-tpl-note').innerText.replace(/\\s+/g,' '), ppr: document.querySelector('.bd-ppr3').innerText.replace(/\\s+/g,' '), shot: !!document.querySelector('[data-tpl=\"clinic\"][aria-pressed=\"true\"]')})")
    check(f"[buydesk {w}] 병원 템플릿 품목 예시(소모품·진료재료·장비)", "소모품 · 진료재료 · 장비" in cl["note"], cl["note"])
    check(f"[buydesk {w}] 병원 템플릿 안내(의약품·의료기기 직접 매입/재판매 및 대금 수탁 없음 · 병원-공급사 직접 결제 · 원장 승인 필수)",
          "의약품·의료기기 직접 매입/재판매 및 대금 수탁 없음 · 병원-공급사 직접 결제 · 원장 승인 필수" in cl["note"], cl["note"])
    check(f"[buydesk {w}] 병원 템플릿 → ③ 원장 승인 표시", "원장 승인" in cl["ppr"], cl["ppr"])
    if w == 390:
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-ws-clinic-template-390.png"))
    rr = await scan(page)
    check(f"[buydesk {w}] 병원 템플릿 상태 넘침 0", rr["sw"] <= rr["vw"] and not rr["bad"], rr["bad"])
    # 일반 템플릿으로 되돌리기(흐름 테스트 기준)
    await page.click('[data-tpl="general"]'); await page.wait_for_timeout(200)

    # 흐름: 요청 등록 → 견적 선택 → 승인 → 발주 → 납품 → 정산 → TRACE
    await page.click('[data-tab-go="2"]'); await page.wait_for_timeout(250)
    await page.fill("#rTitle", "테스트 구매 요청 — 포장재 100박스")
    await page.fill("#rItem", "포장재")
    await page.fill("#rQty", "100")
    await page.fill("#rUnit", "박스")
    await page.fill("#rBudget", "3000000")
    await page.click("#actCreateRequest"); await page.wait_for_timeout(600)
    flow1 = await page.evaluate("() => ({panel: document.getElementById('wsPanel').innerText.slice(0,200), tabSel: document.querySelector('.bd-tab[aria-selected=\"true\"]').innerText})")
    check(f"[buydesk {w}] 요청 등록 → ④ 견적 비교로 이동", "④" in flow1["tabSel"] and "견적 비교표" in flow1["panel"], flow1)
    await page.click('[data-pick-quote="q1"]'); await page.wait_for_timeout(350)
    await page.click('[data-tab-go="4"]'); await page.wait_for_timeout(300)
    await page.fill("#aName", "이영도")
    await page.fill("#aTitle", "대표")
    await page.click("#actApprove"); await page.wait_for_timeout(500)
    appr = await page.evaluate("() => ({tab: document.querySelector('.bd-tab[aria-selected=\"true\"]').innerText, t: document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ')})")
    check(f"[buydesk {w}] 승인 → ⑥ 발주·납품으로 이동", "⑥" in appr["tab"] and "발주·납품" in appr["t"], appr["t"][:160])
    await page.click("#actOrder"); await page.wait_for_timeout(350)
    st1 = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ')")
    await page.click("#actDeliver"); await page.wait_for_timeout(350)
    st2 = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ')")
    await page.click("#actSettle"); await page.wait_for_timeout(350)
    od = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ')")
    check(f"[buydesk {w}] 발주 기록 → 발주번호 PO-· 발주됨 (비수탁)", ("발주번호: PO-" in st1 and "발주됨" in st1), st1[:260])
    check(f"[buydesk {w}] 납품 확인 기록 → 납품 확인됨", "납품 확인됨" in st2, st2[:260])
    check(f"[buydesk {w}] 정산 확인 기록 (기업 직접 결제)", "정산 확인 (기업 직접 결제)" in od, od[:260])
    await page.click('[data-tab-go="6"]'); await page.wait_for_timeout(300)
    tr = await page.evaluate("() => ({n: document.querySelectorAll('.bd-trace li').length, t: document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ')})")
    check(f"[buydesk {w}] TRACE 타임라인 — 승인·발주·납품·정산 기록 쌓임", tr["n"] >= 4 and "사람 승인" in tr["t"] and "발주 기록" in tr["t"] and "납품 확인" in tr["t"], (tr["n"], tr["t"][:200]))
    rr = await scan(page)
    check(f"[buydesk {w}] 흐름 완료 후 넘침 0", rr["sw"] <= rr["vw"] and not rr["bad"], rr["bad"])
    if w == 390:
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-ws-trace-390.png"))

    # 국세청 확인(① 탭) — 실 입력에 대한 응답 처리 확인 (390만 1회)
    if w == 390:
        await page.click('[data-tab-go="0"]'); await page.wait_for_timeout(250)
        await page.click("#actVerify")
        await page.wait_for_timeout(4500)
        vr = await page.evaluate("() => document.getElementById('verifyResult').innerText.replace(/\\s+/g,' ')")
        check(f"[buydesk 390] 국세청 사업자번호 확인 응답 처리(일치/불일치/확인불가)", any(k in vr for k in ["일치", "불일치", "확인 불가"]), vr[:200])
        rr = await scan(page)
        check(f"[buydesk 390] 확인 결과 표시 후 넘침 0", rr["sw"] <= rr["vw"] and not rr["bad"], rr["bad"])

    await ctx.close()


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        for (w, h) in [(360, 800), (390, 844), (412, 915), (1440, 900)]:
            shot = os.path.join(OUT, "buydesk-home-390.png") if w == 390 else None
            await main_checks(browser, w, h, shot=shot)
        for (w, h) in [(360, 800), (390, 844), (412, 915), (1440, 900)]:
            ls = os.path.join(OUT, "buydesk-landing-390.png") if w == 390 else None
            ws = os.path.join(OUT, "buydesk-workspace-390.png") if w == 390 else None
            await buydesk_checks(browser, w, h, landing_shot=ls, ws_shot=ws)
        await browser.close()

    check("pageerror 0", not R["page_errors"], R["page_errors"][:5])
    local = ("127.0.0.1" in BASE) or ("localhost" in BASE)
    net_errs = [e for e in R["console_errors"] if "Failed to load resource" not in e and "ERR_" not in e and not (local and "CORS policy" in e)]
    check("콘솔 에러 0 (네트워크/CORS 차단 제외)", not net_errs, net_errs[:5])
    R["console_errors_net"] = [e for e in R["console_errors"] if e not in net_errs]
    R["ok"] = len(R["fail"]) == 0
    print(f"\nRESULT[{args.tag}]: {len(R['checks'])-len(R['fail'])}/{len(R['checks'])} PASS" + ("" if R["ok"] else f" — FAIL: {R['fail']}"))
    out = os.path.join(ROOT, ".qa", f"buydesk_qa_result_{args.tag}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("saved", out)
    return 0 if R["ok"] else 1


sys.exit(asyncio.run(main()))
