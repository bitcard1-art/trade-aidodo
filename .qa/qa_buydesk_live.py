# -*- coding: utf-8 -*-
"""BUYDESK 실서버 정합 연동 E2E (trade.aidodo.kr/buydesk/ ↔ api.aidodo.kr/v1/trade-bpo/*) — 2026-12-27

  python3 .qa/qa_buydesk_live.py --base https://trade.aidodo.kr

검증:
  · 상단 배지 `서버 연결됨 (Storage)` (초록 .live) — 시연 체험 아님
  · 셀프 가입: 브라우저가 보내는 POST /v1/trade-bpo/companies body 에 is_test:true 를 덧붙여 **점검 행으로만** 생성
    (운영 회사 등록 안 함 · 실제 사업자번호 안 씀 — 무작위 가상 번호)
  · X-Trade-BPO-Token 헤더 전송 · 토큰이 DOM에 노출되지 않음(localStorage 저장만)
  · 국세청 확인(/companies/:id/verify) 응답 처리
  · 기준 저장 PUT /policy (금지 거래처 포함) → policy_version 증가
  · 요청 접수 POST /requests → PPR 구간
  · 견적 POST /requests/:id/quotes 3건(금지 거래처 자동 제외·중복 409) → 비교표 GET /quotes
  · 승인 POST /approve → 발주 POST /order → 납품 POST /delivery
  · TRACE GET /trace — 해시 체인 검증 정상
  · 자동 승인(auto) 요청 흐름 · requester 승인 403
  · 360·390·412·1440 가로 넘침 0 · CLS < 0.05 · pageerror 0 · 금지 정보 0
  · 스크린샷 downloads/buydesk-connected-390.png (+ 연결 후 탭별 shots)
"""
import os, sys, json, random, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"
OUT = "/workspace/downloads"
SHOTS = os.path.join(ROOT, ".qa", "shots")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="https://trade.aidodo.kr")
args = ap.parse_args()
BASE = args.base.rstrip("/")
API = "https://api.aidodo.kr"

R = {"base": BASE, "checks": [], "fail": [], "shots": [], "page_errors": [], "console_errors": [], "api": [], "evidence": {}}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:500]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:500]) if detail and not cond else ""))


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

FORBIDDEN = ["bitcard1@gmail.com", "010-6360-1849", "단가 절감 보장", "효과 보장", "보장"]


def ev_find(ev, *keys):
    for k in keys:
        if k in ev and ev[k] is not None:
            return ev[k]
    return None


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        page = await ctx.new_page()
        page.on("pageerror", lambda e: R["page_errors"].append(str(e)[:200]))
        page.on("console", lambda m: R["console_errors"].append(m.text[:200]) if m.type == "error" else None)

        tok_state = {"token": None}

        def on_response(resp):
            u = resp.url
            if "/v1/trade-bpo/" in u:
                hdr = resp.request.headers.get("x-trade-bpo-token")
                rec = {"method": resp.request.method, "url": u.replace(API, ""), "status": resp.status, "token_header": bool(hdr)}
                if hdr and tok_state["token"] and hdr == tok_state["token"]:
                    rec["token_match"] = True
                R["api"].append(rec)

        page.on("response", on_response)

        async def handle_route(route):
            req = route.request
            if req.method == "POST" and req.url.split("?")[0].endswith("/v1/trade-bpo/companies"):
                try:
                    body = json.loads(req.post_data or "{}")
                except Exception:
                    body = {}
                body["is_test"] = True
                await route.continue_(post_data=json.dumps(body))
            else:
                await route.continue_()

        await page.route("**/v1/trade-bpo/**", handle_route)

        # ── 1. 첫 진입: 서버 연결 배지 ─────────────────────────
        resp = await page.goto(BASE + "/buydesk/", wait_until="domcontentloaded")
        check("[live] /buydesk/ HTTP 200", bool(resp and resp.status == 200), resp.status if resp else None)
        health_resolved = True
        try:
            await page.wait_for_function("() => { const el = document.getElementById('modeChip'); return !!el && (el.innerText || '').indexOf('확인 중') < 0; }", timeout=20000)
        except Exception:
            health_resolved = False
        await page.wait_for_timeout(500)
        check("[live] health 응답 후 상태 배지 확정", health_resolved, await page.evaluate("() => document.getElementById('modeChip').innerText"))
        c0 = await page.evaluate(CLS_JS)
        R["cls_load"] = c0
        await page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0);")
        await page.wait_for_timeout(200)
        badge = await page.evaluate("""() => { const el = document.getElementById('modeChip'); return {text: (el.innerText||'').trim(), cls: el.className, title: el.title, chip2: (document.getElementById('modeChip2').innerText||'').trim()}; }""")
        check("[live] 상단 배지 초록 '서버 연결됨' (내부 저장소 용어 미노출)", badge["text"] == "서버 연결됨" and "live" in badge["cls"] and "demo" not in badge["cls"], badge)
        check("[live] 워크스페이스 배지도 '서버 연결됨' · 가입 전 시연 안내", "서버 연결됨" in badge["chip2"] and "셀프 가입" in badge["chip2"], badge["chip2"])
        leaked = await page.evaluate("() => { const t = document.body.innerText + ' ' + document.getElementById('modeChip').title + ' ' + document.getElementById('modeChip2').title; return ['Storage','Supabase','append-only','schema','trade_bpo_','localStorage','member_token','company_key'].filter(k => t.indexOf(k) >= 0); }")
        check("[live] 첫 화면에 내부 배관 용어(Storage·Supabase·append-only·schema·trade_bpo_·localStorage) 0건", not leaked, leaked)
        check("[live] 로드 CLS < 0.05 (=%s)" % c0, c0 < 0.05, c0)
        r0 = await page.evaluate(SCAN)
        check("[live 390] 첫 화면 가로 넘침 0px", r0["sw"] <= r0["vw"] and r0["bsw"] <= r0["vw"] and not r0["bad"], r0)

        shot = os.path.join(OUT, "buydesk-connected-390.png")
        await page.screenshot(path=shot)
        R["shots"].append(shot)

        # ── 2. ① 셀프 가입 (is_test) ──────────────────────────────
        biz = "8" + "".join(str(random.randint(0, 9)) for _ in range(9))
        await page.click('.bd-tab[data-tab-go="0"]')
        await page.wait_for_timeout(300)
        await page.fill("#fName", "BUYDESK 연동점검(주) [화면 점검]")
        await page.fill("#fBiz", biz)
        await page.fill("#fCeo", "점검대표")
        await page.fill("#fOpen", "2020-01-02")
        await page.fill("#fContact", "점검담당")
        await page.fill("#fEmail", "buydesk-qa@example.com")
        async with page.expect_response(lambda r: r.url.split("?")[0].endswith("/v1/trade-bpo/companies") and r.request.method == "POST", timeout=30000) as ri:
            await page.click("#actSaveSignup")
        sresp = await ri.value
        sjson = {}
        try:
            sjson = await sresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(900)
        check("[live] 셀프 가입 POST /companies → 201", sresp.status == 201 and sjson.get("ok") is True, (sresp.status, str(sjson)[:300]))
        co = sjson.get("company") or {}
        tok = sjson.get("member_token") or ""
        R["evidence"]["company_ref"] = co.get("company_ref")
        R["evidence"]["company_id"] = co.get("id")
        R["evidence"]["panc_card_ref"] = (sjson.get("panc_card") or {}).get("card_ref")
        R["evidence"]["subscription"] = (sjson.get("subscription") or {}).get("plan")
        R["evidence"]["is_test_biz_no"] = biz
        tok_state["token"] = tok
        check("[live] 가입 응답에 member_token·company_key·panc_card·subscription·policy", bool(tok.startswith("bpo_m_")) and str((sjson.get("company_key") or "")).startswith("bpo_c_") and bool((sjson.get("panc_card") or {}).get("card_ref")) and bool(sjson.get("subscription")) and bool(sjson.get("policy")), list(sjson.keys()))
        conn = await page.evaluate("""() => { const el = document.getElementById('connResult'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; }""")
        check("[live] 가입 후 화면 '✓ 서버 연결됨' 결과 카드 (회사참조·판크 명함)", "서버 연결됨" in conn and str(co.get("company_ref") or "BC-") in conn and "판크 구매담당 명함" in conn and "PC-" in conn, conn)
        st_store = await page.evaluate("""() => { try { const s = JSON.parse(localStorage.getItem('buydesk_ws_v1')||'{}'); const c = (s.company||{}); return {token: c.token||'', server: !!c.server, id: c.id||'', role: c.role||'', plan: c.plan||''}; } catch(e) { return {}; } }""")
        check("[live] member_token 이 localStorage 에 저장 (서버 연결 상태)", st_store.get("token", "").startswith("bpo_m_") and st_store.get("server") is True and st_store.get("id") == co.get("id"), {k: (v if k != "token" else "bpo_m_***") for k, v in st_store.items()})
        dom_has_tok = await page.evaluate("(t) => document.documentElement.innerHTML.indexOf(t) >= 0", tok)
        check("[live] 토큰 원문이 화면 DOM 에 노출되지 않음", dom_has_tok is False, dom_has_tok)
        ws_chip2 = await page.evaluate("() => document.getElementById('modeChip2').innerText.trim()")
        check("[live] 가입 후 워크스페이스 배지 '저장됩니다' 안내로 갱신", "저장됩니다" in ws_chip2, ws_chip2)
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-tab1-signup-390.png"))

        # ── 3. ① 국세청 확인 ────────────────────────────────────
        async with page.expect_response(lambda r: "/verify" in r.url and r.request.method == "POST", timeout=40000) as vi:
            await page.click("#actVerify")
        vresp = await vi.value
        vjson = {}
        try:
            vjson = await vresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(700)
        check("[live] 국세청 확인 POST /companies/:id/verify → 200 · available/verify_status", vresp.status == 200 and vjson.get("available") in (True, False), (vresp.status, vjson.get("available"), vjson.get("verify_status"), vjson.get("reason")))
        R["evidence"]["verify"] = {"status": vresp.status, "available": vjson.get("available"), "verify_status": vjson.get("verify_status"), "reason": vjson.get("reason")}
        vr = await page.evaluate("() => document.getElementById('verifyResult').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] 국세청 확인 결과가 화면에 표시 (일치/불일치/확인 불가)", any(k in vr for k in ["일치", "불일치", "확인 불가"]), vr[:240])

        # ── 4. ② 기준 저장 (금지 거래처 포함) ──────────────────────
        await page.click('.bd-tab[data-tab-go="1"]')
        await page.wait_for_timeout(900)
        await page.fill("#pAuto", "300000")
        await page.fill("#pDel", "1000000")
        await page.fill("#bName", "테스트금지공급사")
        await page.fill("#bReason", "연동 점검")
        await page.click("#actAddBlocked")
        await page.wait_for_timeout(300)
        async with page.expect_response(lambda r: "/policy" in r.url and r.request.method == "PUT", timeout=30000) as pi:
            await page.click("#actSavePolicy")
        presp = await pi.value
        pjson = {}
        try:
            pjson = await presp.json()
        except Exception:
            pass
        await page.wait_for_timeout(700)
        check("[live] 구매 기준 PUT /policy → 200 changed · policy_version 2", presp.status == 200 and pjson.get("changed") is True and pjson.get("policy_version") == 2 and pjson.get("previous_version") == 1, (presp.status, pjson.get("changed"), pjson.get("policy_version"), pjson.get("changed_fields")))
        R["evidence"]["policy"] = {"version": pjson.get("policy_version"), "changed_fields": pjson.get("changed_fields"), "forbidden": [v.get("name") for v in (pjson.get("policy") or {}).get("forbidden_vendors", [])]}
        pnote = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] 기준 저장 후 화면에 서버 기준 v2 표시", "서버 기준 v2" in pnote, pnote[-260:])
        # 변경 없음(unchanged) 재확인 — 같은 값으로 다시 PUT
        pj2 = await page.evaluate("""async () => { const s = JSON.parse(localStorage.getItem('buydesk_ws_v1')); const c = s.company; const pol = s.policy; const r = await fetch('https://api.aidodo.kr/v1/trade-bpo/companies/' + encodeURIComponent(c.id) + '/policy', { method:'PUT', credentials:'include', headers: {'Content-Type':'application/json','X-Trade-BPO-Token': c.token}, body: JSON.stringify({ auto_max_krw: pol.auto_limit, coordinate_max_krw: pol.delegate_limit, forbidden_vendors: (pol.blocked||[]).map(b=>({name:b.name, ...(b.biz_no?{biz_no:b.biz_no}:{}), ...(b.reason?{reason:b.reason}:{})})) }) }); const j = await r.json(); return {status: r.status, unchanged: j.unchanged, policy_version: j.policy_version}; }""")
        check("[live] 같은 기준 재저장 → unchanged · 버전 그대로(v2)", pj2.get("status") == 200 and pj2.get("unchanged") is True and pj2.get("policy_version") == 2, pj2)
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-tab2-policy-390.png"))

        # ── 5. ③ 구매 요청 (조율 구간 50만 원) ────────────────────
        await page.click('.bd-tab[data-tab-go="2"]')
        await page.wait_for_timeout(800)
        await page.fill("#rTitle", "연동 점검 — 복합기 토너 20박스")
        await page.fill("#rItem", "복합기 토너")
        await page.fill("#rQty", "20")
        await page.fill("#rUnit", "박스")
        await page.fill("#rDue", "2027-01-10")
        await page.fill("#rBudget", "500000")
        await page.fill("#rNote", "호환 토너 · 1월 중순 납기")
        async with page.expect_response(lambda r: r.url.split("?")[0].endswith("/v1/trade-bpo/requests") and r.request.method == "POST", timeout=30000) as ri2:
            await page.click("#actCreateRequest")
        rresp = await ri2.value
        rjson = {}
        try:
            rjson = await rresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(1200)
        req1 = rjson.get("item") or {}
        R["evidence"]["request_ref"] = req1.get("request_ref")
        R["evidence"]["request_ppr_zone"] = rjson.get("ppr_zone")
        check("[live] 구매 요청 POST /requests → 201 · PPR coordinate(조율해서 처리)", rresp.status == 201 and rjson.get("ppr_zone") == "coordinate" and str(req1.get("request_ref", "")).startswith("BR-"), (rresp.status, rjson.get("ppr_zone"), req1.get("request_ref")))
        tsel = await page.evaluate("() => document.querySelector('.bd-tab[aria-selected=\"true\"]').innerText")
        panel_txt = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] 요청 접수 후 ④ 견적 비교 화면 · BR- 번호 · ② 조율해서 처리", "④" in tsel and str(req1.get("request_ref")) in panel_txt and "② 조율해서 처리" in panel_txt and "견적 등록" in panel_txt, (tsel, panel_txt[:300]))

        # ── 6. ④ 견적 3건 (금지 거래처 자동 제외 + 중복 409) ───────
        async def add_quote(supplier, unit_price, qty="20", lead="", notes=""):
            await page.fill("#qSupplier", supplier)
            await page.fill("#qUnitPrice", str(unit_price))
            await page.fill("#qQty", str(qty))
            await page.fill("#qLead", str(lead))
            await page.fill("#qNotes", notes)
            async with page.expect_response(lambda r: "/quotes" in r.url and r.request.method == "POST", timeout=30000) as qi:
                await page.click("#actAddQuote")
            qr = await qi.value
            qj = {}
            try:
                qj = await qr.json()
            except Exception:
                pass
            await page.wait_for_timeout(900)
            return qr.status, qj

        s1, q1 = await add_quote("한빛오피스(주)", 24000, 20, 5, "규격 동일")
        check("[live] 견적 1 POST /quotes → 201 (한빛오피스 480,000원)", s1 == 201 and q1.get("excluded") is False and (q1.get("item") or {}).get("amount_krw") == 480000, (s1, (q1.get("item") or {}).get("amount_krw")))
        R["evidence"]["quote1"] = {"ref": (q1.get("item") or {}).get("quote_ref"), "amount": (q1.get("item") or {}).get("amount_krw")}
        s2, q2 = await add_quote("테스트금지공급사", 10000, 20, 3, "")
        excl_box = await page.evaluate("""() => { const el = document.querySelector('.bd-excluded'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; }""")
        notice_txt = await page.evaluate("""() => { const el = document.querySelector('#wsPanel .bd-result'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; }""")
        check("[live] 금지 거래처 견적 → 201 excluded:true (forbidden_vendor)", s2 == 201 and q2.get("excluded") is True and q2.get("excluded_reason") == "forbidden_vendor", (s2, q2.get("excluded"), q2.get("excluded_reason")))
        check("[live] 금지 거래처 제외 안내(화면 배너 + 제외 목록)", "금지 거래처" in notice_txt and "테스트금지공급사" in excl_box, (notice_txt[:120], excl_box[:160]))
        R["evidence"]["excluded_quote_ref"] = (q2.get("item") or {}).get("quote_ref")
        s3, q3 = await add_quote("대성문구(주)", 22000, 20, 3, "")
        check("[live] 견적 3 POST /quotes → 201 (대성문구 440,000원)", s3 == 201 and q3.get("excluded") is False, s3)
        R["evidence"]["quote3"] = {"ref": (q3.get("item") or {}).get("quote_ref"), "amount": (q3.get("item") or {}).get("amount_krw")}
        cards = await page.evaluate("""() => [...document.querySelectorAll('.bd-quote')].map(e => ({t: e.innerText.replace(/\\s+/g,' ').trim().slice(0,120), rec: !!e.querySelector('.bd-badge.rec'), sel: e.classList.contains('sel')}))""")
        check("[live] 비교표 카드 2건(제외 1건 빠짐) · 최저가 '대성문구(주)' 추천 배지", len(cards) == 2 and any("대성문구" in c["t"] and c["rec"] for c in cards) and any("한빛오피스" in c["t"] for c in cards), cards)
        check("[live] 비교표 추천 근거에 '최저가' 표시", any("최저가" in c["t"] for c in cards), cards)
        # 중복 견적 409 duplicate_quote
        sdup, qdup = await add_quote("대성문구(주)", 22000, 20, 3, "")
        notice_dup = await page.evaluate("""() => { const el = document.querySelector('#wsPanel .bd-result'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; }""")
        check("[live] 같은 공급사·같은 금액 중복 견적 → 409 duplicate_quote 표시", sdup == 409 and qdup.get("error") == "duplicate_quote" and "이미 있습니다" in notice_dup, (sdup, qdup.get("error"), notice_dup[:160]))

        # 견적 선택 (추천 = 대성문구) → POST /select-quote (견적 선택 저장·TRACE quote.selected)
        async with page.expect_response(lambda r: "/select-quote" in r.url and r.request.method == "POST", timeout=30000) as si:
            await page.locator(".bd-quote", has_text="대성문구").locator("[data-pick-quote]").click()
        ssel = await si.value
        try:
            sselj = await ssel.json()
        except Exception:
            sselj = {}
        try:
            await page.wait_for_function("() => !!document.querySelector('.bd-quote.sel')", timeout=8000)
        except Exception:
            pass
        picked = await page.evaluate("""() => { const e = document.querySelector('.bd-quote.sel'); return e ? e.innerText.replace(/\\s+/g,' ').trim().slice(0,80) : ''; }""")
        check("[live] 비교표에서 추천 견적 선택 — POST /select-quote 200 · 선택 표시", ssel.status == 200 and "대성문구" in picked, (ssel.status, picked))
        R["evidence"]["quote_selected"] = {"status": ssel.status, "selected_quote_ref": sselj.get("selected_quote_ref"), "changed": sselj.get("changed")}
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-tab4-quotes-390.png"))

        # ── 7. ⑤ 승인 ────────────────────────────────────────────
        await page.click('.bd-tab[data-tab-go="4"]')
        await page.wait_for_timeout(1100)
        ap_panel = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] ⑤ 승인 화면 — 토큰 승인자 표시 · 승인/반려 버튼", "승인자:" in ap_panel and "점검담당" in ap_panel and "대표(승인권자)" in ap_panel, ap_panel[:260])
        await page.fill("#aMemo", "연동 점검 승인")
        async with page.expect_response(lambda r: "/approve" in r.url and r.request.method == "POST", timeout=30000) as ai:
            await page.click("#actApprove")
        aresp = await ai.value
        ajson = {}
        try:
            ajson = await aresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(1100)
        R["evidence"]["approval"] = {"status": aresp.status, "decision": ajson.get("decision"), "selected_quote_ref": ajson.get("selected_quote_ref"), "approved_amount_krw": ajson.get("approved_amount_krw")}
        check("[live] 승인 POST /approve → 200 approved · 선택 견적 BQ- · 440,000원", aresp.status == 200 and ajson.get("decision") == "approved" and str(ajson.get("selected_quote_ref", "")).startswith("BQ-") and ajson.get("approved_amount_krw") == 440000, (aresp.status, ajson.get("decision"), ajson.get("selected_quote_ref"), ajson.get("approved_amount_krw")))
        tsel2 = await page.evaluate("() => document.querySelector('.bd-tab[aria-selected=\"true\"]').innerText")
        check("[live] 승인 후 ⑥ 발주·납품 화면으로 이동", "⑥" in tsel2, tsel2)

        # ── 8. ⑥ 발주 → 납품 ─────────────────────────────────────
        await page.fill("#oAck", "PO-QA-UI-001")
        async with page.expect_response(lambda r: "/order" in r.url and r.request.method == "POST", timeout=30000) as oi:
            await page.click("#actOrder")
        oresp = await oi.value
        ojson = {}
        try:
            ojson = await oresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(1100)
        ordv = ojson.get("order") or {}
        R["evidence"]["order"] = {"status": oresp.status, "order_ref": ordv.get("order_ref"), "purchase_order_no": ordv.get("purchase_order_no"), "non_custodial": ojson.get("non_custodial"), "custody": ojson.get("custody")}
        check("[live] 발주 POST /order → 201 · BO- · 비수탁(non_custodial:true, custody:'none')", oresp.status == 201 and ojson.get("non_custodial") is True and ojson.get("custody") == "none" and str(ordv.get("order_ref", "")).startswith("BO-"), (oresp.status, ojson.get("non_custodial"), ojson.get("custody"), ordv.get("order_ref")))
        od_txt = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] 발주 기록 후 화면 — 발주번호 PO-QA-UI-001 · 발주됨 · 비수탁", "PO-QA-UI-001" in od_txt and "발주됨" in od_txt, od_txt[:260])
        settle_btn = await page.evaluate("() => !!document.getElementById('actSettle')")
        check("[live] 서버 연결 상태에서는 정산 버튼 없음(비수탁 · 정산 API 없음)", settle_btn is False, settle_btn)
        async with page.expect_response(lambda r: "/delivery" in r.url and r.request.method == "POST", timeout=30000) as di:
            await page.click("#actDeliver")
        dresp = await di.value
        djson = {}
        try:
            djson = await dresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(1100)
        R["evidence"]["delivery"] = {"status": dresp.status, "delivery_status": djson.get("delivery_status"), "delivered_qty": (djson.get("order") or {}).get("delivered_qty")}
        check("[live] 납품 POST /delivery → 200 delivered (20/20)", dresp.status == 200 and djson.get("delivery_status") == "delivered" and (djson.get("order") or {}).get("delivered_qty") == 20, (dresp.status, djson.get("delivery_status"), (djson.get("order") or {}).get("delivered_qty")))
        dl_txt = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] 납품 확인 후 화면 — 납품 확인됨", "납품 확인됨" in dl_txt, dl_txt[:260])
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-tab6-order-390.png"))

        # ── 9. ⑦ TRACE ───────────────────────────────────────────
        async with page.expect_response(lambda r: "/v1/trade-bpo/trace" in r.url and r.request.method == "GET", timeout=30000) as ti:
            await page.click('.bd-tab[data-tab-go="6"]')
        tresp = await ti.value
        tjson = {}
        try:
            tjson = await tresp.json()
        except Exception:
            pass
        await page.wait_for_timeout(900)
        chain = tjson.get("chain") or {}
        R["evidence"]["trace"] = {"count": tjson.get("count"), "chain_valid": chain.get("valid"), "checked_events": chain.get("checked_events"), "head_seq": chain.get("head_seq"), "append_only": tjson.get("append_only")}
        check("[live] TRACE GET /trace → 200 · chain.valid true · append_only true", tresp.status == 200 and chain.get("valid") is True and tjson.get("append_only") is True, (tresp.status, chain.get("valid"), tjson.get("append_only")))
        tr = await page.evaluate("""() => ({n: document.querySelectorAll('.bd-trace li').length, t: document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()})""")
        need = ["기록 무결성 검증 정상", "가입", "국세청 확인", "기준 변경", "요청", "견적", "견적 선택", "금지 거래처 제외", "승인", "발주", "납품"]
        miss = [k for k in need if k not in tr["t"]]
        check("[live] TRACE 타임라인 — 기록 무결성 정상 · 가입→국세청→기준→요청→견적→선택→제외→승인→발주→납품", tr["n"] >= 9 and not miss, (tr["n"], miss, tr["t"][:260]))
        await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-tab7-trace-390.png"))

        # ── 10. auto 구간 요청 → 자동 승인 화면 ───────────────────
        await page.click('.bd-tab[data-tab-go="2"]')
        await page.wait_for_timeout(900)
        await page.fill("#rTitle", "연동 점검 — 복사용지 10박스 (auto)")
        await page.fill("#rItem", "복사용지")
        await page.fill("#rQty", "10")
        await page.fill("#rUnit", "박스")
        await page.fill("#rBudget", "100000")
        async with page.expect_response(lambda r: r.url.split("?")[0].endswith("/v1/trade-bpo/requests") and r.request.method == "POST", timeout=30000) as ri3:
            await page.click("#actCreateRequest")
        r3resp = await ri3.value
        r3json = {}
        try:
            r3json = await r3resp.json()
        except Exception:
            pass
        await page.wait_for_timeout(1000)
        R["evidence"]["auto_request"] = {"ref": (r3json.get("item") or {}).get("request_ref"), "ppr_zone": r3json.get("ppr_zone"), "approval": (r3json.get("approval") or {}).get("decision")}
        check("[live] auto 구간(10만 원) 요청 → ppr_zone auto · approval.auto_approved(사전 자동 승인·예산 기준) · approved_amount_krw null", r3resp.status == 201 and r3json.get("ppr_zone") == "auto" and (r3json.get("approval") or {}).get("decision") == "auto_approved" and (r3json.get("approval") or {}).get("amount_basis") == "estimated_amount" and (r3json.get("item") or {}).get("approved_amount_krw") is None, (r3resp.status, r3json.get("ppr_zone"), (r3json.get("approval") or {}).get("decision"), (r3json.get("approval") or {}).get("amount_basis")))
        await page.click('.bd-tab[data-tab-go="4"]')
        await page.wait_for_timeout(1000)
        auto_txt = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
        check("[live] ⑤ 승인 화면에 '사전 자동 승인(예산 기준)' 표시", "사전 자동 승인(예산 기준)" in auto_txt and "⑥ 발주·납품으로 이동" in auto_txt, auto_txt[:260])

        # ── 11. requester 권한 403 (API 레벨) ─────────────────────
        perm = await page.evaluate("""async () => {
          const s = JSON.parse(localStorage.getItem('buydesk_ws_v1'));
          const c = s.company;
          const h = (t) => ({ 'Content-Type': 'application/json', 'X-Trade-BPO-Token': t });
          const base = 'https://api.aidodo.kr/v1/trade-bpo';
          const mres = await fetch(base + '/companies/' + encodeURIComponent(c.id) + '/members', { method: 'POST', credentials: 'include', headers: h(c.token), body: JSON.stringify({ name: '점검요청자', role: 'requester' }) });
          const mj = await mres.json();
          const rtok = mj.member_token;
          const list = await (await fetch(base + '/requests?limit=100', { credentials: 'include', headers: h(c.token) })).json();
          const target = (list.items || []).find(x => x.ppr_zone === 'coordinate') || (list.items || [])[0];
          const ares = await fetch(base + '/requests/' + encodeURIComponent(target.id) + '/approve', { method: 'POST', credentials: 'include', headers: h(rtok), body: JSON.stringify({ decision: 'approved' }) });
          const aj = await ares.json();
          return { member_status: mres.status, role: (mj.member || {}).role, approve_status: ares.status, error: aj.error, message: aj.message };
        }""")
        check("[live] requester 토큰 승인 시도 → 403 forbidden_role", perm.get("member_status") == 201 and perm.get("role") == "requester" and perm.get("approve_status") == 403 and perm.get("error") == "forbidden_role", perm)
        R["evidence"]["requester_403"] = perm

        # ── 12. 연결 상태 7탭 전환 + 360/390/412/1440 넘침 0 ────────
        for (w, h) in [(360, 800), (390, 844), (412, 915), (1440, 900)]:
            await page.set_viewport_size({"width": w, "height": h})
            await page.wait_for_timeout(450)
            for i in range(7):
                await page.click(f'.bd-tab[data-tab-go="{i}"]')
                await page.wait_for_timeout(550)
                rr = await page.evaluate(SCAN)
                ok = rr["sw"] <= rr["vw"] and rr["bsw"] <= rr["vw"] and not rr["bad"]
                check(f"[live {w}] 탭{i+1} 넘침 0 · 잘림 0", ok, rr["bad"][:2])
            if w == 1440:
                await page.click('.bd-tab[data-tab-go="3"]')
                await page.wait_for_timeout(900)
                await page.screenshot(path=os.path.join(SHOTS, "buydesk-live-1440-quotes.png"))

        # 서버 연결 상태에서 금지 정보·토큰 노출 0
        txt = await page.evaluate("() => document.body.innerText")
        badf = [f for f in FORBIDDEN if f in txt]
        check("[live] 서버 연결 흐름 전체 금지 정보 0건", not badf, badf)
        dom_tok2 = await page.evaluate("(t) => document.documentElement.innerHTML.indexOf(t) >= 0", tok)
        check("[live] 흐름 완료 후에도 토큰 원문 DOM 노출 없음", dom_tok2 is False, dom_tok2)

        check("[live] pageerror 0", not R["page_errors"], R["page_errors"][:3])
        net_errs = [e for e in R["console_errors"] if "Failed to load resource" not in e and "ERR_" not in e]
        check("[live] 콘솔 에러 0 (네트워크 리소스 오류 제외)", not net_errs, net_errs[:3])

        # 인증 헤더 증거: 가입 이후 요청에 X-Trade-BPO-Token 전송 확인
        authed = [a for a in R["api"] if a.get("token_header") and "/companies" != a["url"] or (a.get("token_header") and a["url"].endswith("/companies"))]
        after = [a for a in R["api"] if a.get("token_match")]
        check("[live] 가입 이후 요청에 X-Trade-BPO-Token 헤더 전송(토큰 일치)", len(after) >= 12, len(after))

        await ctx.close()
        await browser.close()

    R["ok"] = len(R["fail"]) == 0
    print(f"\nRESULT[live]: {len(R['checks'])-len(R['fail'])}/{len(R['checks'])} PASS" + ("" if R["ok"] else f" — FAIL: {R['fail']}"))
    out = os.path.join(ROOT, ".qa", "buydesk_live_qa_result.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("saved", out)
    print("EVIDENCE", json.dumps(R["evidence"], ensure_ascii=False))
    return 0 if R["ok"] else 1


sys.exit(asyncio.run(main()))
