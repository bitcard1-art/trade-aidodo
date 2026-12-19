# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 🤖 호가 등록 시 AI 자동 매칭·매핑 엔진 (2026-12-19) QA.

  python3 .qa/qa_auto_match.py

· 로컬 백엔드(b2b-aidodo-api, 파일 저장소 · 실제 corporateSearch 정적 스냅샷) + 로컬 정적 서버(8139).
· UI 로 공급 오퍼(ASK) 등록 → '🤖 AI 자동 매칭 후보' 모달이 바로 열리고 1억+ DB 초대 후보가 보이는지.
· UI 로 구매 요청(BID) 등록 → 반대쪽 활성 호가 매칭 카드 + 원클릭 [AI 협상 시작] → 협상 라운드 진입.
· 1440×900 · 390×844: 가로 넘침 0px(document · modal), 콘솔/페이지 에러 0, 스크린샷 저장.
· 테스트 데이터는 로컬 임시 파일에만 남기고 종료 시 삭제한다(라이브 무관).
"""
import os, sys, json, time, asyncio, functools, http.server, socketserver, threading, subprocess, urllib.request, shutil

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

ROOT = "/workspace/work/trade-aidodo"
API_DIR = "/workspace/work/b2b-aidodo-api"
NODE = "/workspace/node22/bin/node"
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8139
API_PORT = 8811
TMP = "/workspace/tmp/trade-qa-automatch"
MARKET_FILE = os.path.join(TMP, "market.json")
OUT = "/workspace/downloads/trade-automatch-qa"
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

R = {"checks": [], "fail": [], "console_errors": [], "page_errors": [], "shots": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:240]) if detail and not cond else ""))


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve():
    handler = functools.partial(H, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def api(path, method="GET", body=None, headers=None):
    url = f"http://127.0.0.1:{API_PORT}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", "Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.status, json.loads(res.read().decode("utf-8"))


def start_backend():
    try:
        os.remove(MARKET_FILE)
    except FileNotFoundError:
        pass
    env = dict(os.environ)
    env.update({
        "PATH": "/workspace/node22/bin:" + env.get("PATH", ""),
        "PORT": str(API_PORT),
        "NODE_ENV": "development",
        "ALLOWED_ORIGINS": f"http://127.0.0.1:{PORT},http://localhost:{PORT}",
        "TRADE_MARKET_STORE_FILE": MARKET_FILE,
        # 라이브 Supabase 에는 절대 쓰지 않는다 — 로컬 임시 파일 저장소만 사용.
        "SUPABASE_URL": "",
        "SUPABASE_SERVICE_ROLE_KEY": "",
        "RESEND_API_KEY": "",
        "TRADE_MARKET_WRITE_RATE_LIMIT_PER_HOUR": "0",
        "TRADE_MARKET_SEARCH_RATE_LIMIT_PER_HOUR": "0",
        "TRADE_MARKET_INVITE_RATE_LIMIT_PER_HOUR": "0",
        "MINING_ENABLED": "false",
        "MINING_WORKER_COUNT": "0",
        "DIVISION_WORKERS_ENABLED": "false",
        "KAMF_COLLECT_DAILY_ENABLED": "false",
        "LOG_LEVEL": "error",
    })
    log = open(os.path.join(TMP, "api.log"), "w")
    proc = subprocess.Popen([NODE, "src/server.js"], cwd=API_DIR, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            st, body = api("/v1/trade/market/health")
            if st == 200 and body.get("ok"):
                return proc
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("backend did not start")


async def overflow(page):
    return await page.evaluate("""() => {
      const de = document.documentElement;
      const box = document.querySelector('#modalBox');
      return {
        doc: Math.max(de.scrollWidth, document.body ? document.body.scrollWidth : 0) - window.innerWidth,
        vw: window.innerWidth,
        modal: box && !document.getElementById('modalVeil').classList.contains('hidden') ? (box.scrollWidth - box.clientWidth) : 0,
        modalVisible: !document.getElementById('modalVeil').classList.contains('hidden'),
      };
    }""")


async def shot(page, name):
    p = os.path.join(OUT, name)
    await page.screenshot(path=p, full_page=False)
    R["shots"].append(p)


SUPPLY = {
    "title": "QA K-뷰티 수분 크림 OEM 공급",
    "product": "화장품 크림",
    "hs_code": "3304",
    "spec": "50ml private label OEM",
    "certifications": "ISO 22716, CPNP",
    "unit": "pcs",
    "moq_qty": "500",
    "fob_unit_price": "9.5",
    "lead_time_days": "30",
    "origin_country": "KR",
    "company_name": "QA Beauty Lab",
    "company_country": "KR",
    "company_domain": "qabeauty.example",
    "contact_name": "Kim",
    "contact_email": "kim@qabeauty.example",
}
DEMAND = {
    "title": "QA cosmetics cream moisturizer 600 pcs buyer",
    "product": "cosmetics cream moisturizer",
    "hs_code": "3304",
    "spec": "private label OEM cream",
    "certifications": "CPNP",
    "moq_qty": "600",
    "fob_unit_price": "10",
    "lead_time_days": "40",
    "destination_country": "US",
    "company_name": "QA Globex Imports",
    "company_country": "US",
    "company_domain": "qaglobex.example",
    "contact_name": "Ana",
    "contact_email": "ana@qaglobex.example",
}


async def fill_listing(page, kind, vals):
    await page.click(f'[data-open-listing="{kind}"]')
    await page.wait_for_selector("#listingForm")
    for k, v in vals.items():
        sel = f'#listingForm [name="{k}"]'
        tag = await page.evaluate("(s) => { const e=document.querySelector(s); return e ? e.tagName : ''; }", sel)
        if tag == "SELECT":
            await page.select_option(sel, v)
        else:
            await page.fill(sel, v)
    await page.click('#listingForm button[type="submit"]')


async def main():
    httpd = serve()
    proc = start_backend()
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
            page = await ctx.new_page()
            page.on("console", lambda m: R["console_errors"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: R["page_errors"].append(str(e)))
            await page.goto(f"http://127.0.0.1:{PORT}/?api=http://127.0.0.1:{API_PORT}&qa=1&lang=ko", wait_until="domcontentloaded")
            await page.wait_for_function("() => document.querySelector('#supplyList') && document.querySelector('#supplyList').children.length > 0", timeout=30000)

            # ── 1440: 공급 오퍼 등록 → AI 자동 매칭 모달 자동 열림 ──
            await fill_listing(page, "supply", SUPPLY)
            await page.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox .am-summary')", timeout=20000)
            modal_txt = await page.inner_text("#modalBox")
            check("1440 공급 등록 직후 AI 자동 매칭 후보 모달 자동 열림", "AI 자동 매칭 후보" in modal_txt)
            check("1440 1억+ DB 초대 후보 섹션 표시", "1억+ 통합 DB 초대 후보" in modal_txt)
            check("1440 품목 분류(HS 3304 · k_beauty) 표시", "HS 3304" in modal_txt and "k_beauty" in modal_txt, modal_txt[:200])
            pool_cards = await page.locator(".am-card").count()
            check("1440 DB 후보 카드가 표시된다(실제 정적 중소기업 스냅샷)", pool_cards >= 1, pool_cards)
            pool_txt = await page.inner_text("#modalBox")
            check("1440 DB 후보는 '초대 후보'로 표시(자동 발송 없음 안내)", "초대 후보" in pool_txt and "자동 이메일·메시지를 보내지 않습니다" in pool_txt)
            o = await overflow(page)
            check("1440 모달 가로 넘침 0px", o["modal"] <= 1, o)
            check("1440 문서 가로 넘침 0px", o["doc"] <= 1, o)
            await shot(page, "1440_supply_automatch.png")
            await page.click('#modalBox [data-modal-close]')

            # supply 상세 API — auto_match 저장 확인
            st, listed = api("/v1/trade/listings?include_test=1&kind=supply&limit=10")
            supply_ref = listed["items"][0]["ref"]
            st, detail = api(f"/v1/trade/listings/{supply_ref}", headers={"X-Trade-Test": "1"})
            check("API supply 상세에 auto_match 저장 요약", bool(detail.get("auto_match")) and detail["auto_match"]["pool_count"] >= 1, detail.get("auto_match"))

            # ── 1440: 구매 요청 등록 → 반대쪽 호가 매칭 카드 + 원클릭 [AI 협상 시작] ──
            await fill_listing(page, "demand", DEMAND)
            await page.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox').textContent.includes('AI 자동 매칭 후보') && document.querySelectorAll('#modalBox [data-action=\"confirm-neg\"]').length >= 1", timeout=20000)
            modal_txt2 = await page.inner_text("#modalBox")
            check("1440 구매 요청 등록 → 반대쪽 활성 호가 매칭 카드 표시", "① 장터 호가 매칭" in modal_txt2 and supply_ref in modal_txt2, modal_txt2[:300])
            check("1440 매칭 사유 표시(HS·검증 등)", "HS 3304" in modal_txt2)
            check("1440 원클릭 [AI 협상 시작] 버튼", "AI 협상 시작" in modal_txt2)
            o = await overflow(page)
            check("1440 구매 매칭 모달 가로 넘침 0px", o["modal"] <= 1 and o["doc"] <= 1, o)
            await shot(page, "1440_demand_automatch.png")
            # 원클릭 → 협상 라운드
            await page.click('#modalBox [data-action="confirm-neg"]')
            await page.wait_for_function("() => document.querySelector('#modalBox') && (document.querySelector('#modalBox').textContent.includes('AI 시장 협상') || document.querySelector('#negMsgForm'))", timeout=15000)
            neg_txt = await page.inner_text("#modalBox")
            check("1440 [AI 협상 시작] → 협상 모달 열림(라운드 접수)", "TN-" in neg_txt and ("접수" in neg_txt or "라운드" in neg_txt))
            await shot(page, "1440_negotiation_opened.png")
            await page.click('#modalBox [data-modal-close]')
            await ctx.close()

            # ── 390 모바일: 호가창 [매칭 보기] → AI 자동 매칭 모달(호가 매칭 + DB 후보 + 초대 버튼) ──
            ctx2 = await browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
            p2 = await ctx2.new_page()
            p2.on("console", lambda m: R["console_errors"].append(m.text) if m.type == "error" else None)
            p2.on("pageerror", lambda e: R["page_errors"].append(str(e)))
            await p2.goto(f"http://127.0.0.1:{PORT}/?api=http://127.0.0.1:{API_PORT}&qa=1&lang=ko", wait_until="domcontentloaded")
            await p2.wait_for_function("() => document.querySelector('#demandList') && document.querySelector('#demandList .ob-row')", timeout=30000)
            st_d, dl = api("/v1/trade/listings?include_test=1&kind=demand&limit=10")
            demand_item = dl["items"][0]
            await p2.click(f'[data-action="match"][data-ref="{demand_item["ref"]}"]')
            await p2.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox').textContent.includes('AI 자동 매칭 후보') && document.querySelectorAll('#modalBox .am-card').length >= 1", timeout=20000)
            mt = await p2.inner_text("#modalBox")
            check("390 모바일 AI 자동 매칭 모달 — 호가 매칭·DB 후보 모두 표시", "① 장터 호가 매칭" in mt and "② 1억+ 통합 DB 초대 후보" in mt)
            check("390 모바일 [AI 협상 시작] 버튼 표시", await p2.locator('#modalBox [data-action="confirm-neg"]').count() >= 1)
            o = await overflow(p2)
            check("390 모바일 모달 가로 넘침 0px", o["modal"] <= 1, o)
            check("390 모바일 문서 가로 넘침 0px", o["doc"] <= 1, o)
            await shot(p2, "390_automatch_modal.png")
            # DB 후보 '거래 요청·초대' → 초대 모달에 근거 거래 요청이 자동 선택되는지
            inv_btn = p2.locator('#modalBox [data-action="open-invite"]').first
            if await inv_btn.count():
                await inv_btn.click()
                await p2.wait_for_selector("#inviteForm")
                sel_val = await p2.eval_on_selector('#inviteForm select[name="source_listing_ref"]', "el => el.value")
                check("390 DB 후보 [거래 요청·초대] → 근거 거래 요청 자동 선택", sel_val == demand_item["ref"], sel_val)
                o2 = await overflow(p2)
                check("390 모바일 초대 모달 가로 넘침 0px", o2["modal"] <= 1 and o2["doc"] <= 1, o2)
                await shot(p2, "390_invite_from_pool.png")
                await p2.click('#modalBox [data-modal-close]')
            else:
                check("390 DB 후보에 초대 버튼이 있다", False, "no invite button")
            # 영문 전환 후 모달 제목 확인
            await p2.select_option("#langSelect", "en")
            await p2.click(f'[data-action="match"][data-ref="{demand_item["ref"]}"]')
            await p2.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox').textContent.includes('AI auto-match candidates')", timeout=20000)
            check("EN 전환 시 자동 매칭 모달 영문 표시", True)
            await ctx2.close()

            # API 검증 — GET 매칭 엔드포인트 응답 구조
            st, am = api(f"/v1/trade/listings/{demand_item['ref']}/matches", headers={"X-Trade-Test": "1"})
            check("API GET /listings/:ref/matches — 장터 호가 + DB 초대 후보 구분", am.get("ok") and len(am["marketplace_matches"]) >= 1 and len(am["pool_candidates"]) >= 1)
            check("API 응답 marketplace_matches[0].kyb_verified 필드", "kyb_verified" in am["marketplace_matches"][0])
            check("API 응답 pool_candidates[0].invite_only·auto_outreach=false", am["pool_candidates"][0]["invite_only"] is True and am["pool_candidates"][0]["auto_outreach"] is False)
            st, negs = api("/v1/trade/negotiations?include_test=1", headers={"X-Trade-Test": "1"})
            check("원클릭으로 협상 1건 생성됨", negs.get("count", 0) >= 1, negs.get("count"))
            st, health = api("/v1/trade/market/health")
            check("QA 저장소는 로컬 파일 모드(라이브 Supabase 미사용)", health["store"]["mode"] == "file", health["store"]["mode"])
            check("자동 초대(이메일 발송) 없음 — invites_queued 0", health["counts"]["invites_queued"] == 0, health["counts"])

            check("콘솔 에러 0", len(R["console_errors"]) == 0, R["console_errors"][:3])
            check("페이지 에러 0", len(R["page_errors"]) == 0, R["page_errors"][:3])
            await browser.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        httpd.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)

    with open(os.path.join(ROOT, ".qa", "auto_match_result.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=2)
    print(f"\n{len(R['checks']) - len(R['fail'])}/{len(R['checks'])} passed · shots {len(R['shots'])} · fail {len(R['fail'])}")
    if R["fail"]:
        print("FAILED:", R["fail"])
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
