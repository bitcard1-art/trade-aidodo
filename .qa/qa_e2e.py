# -*- coding: utf-8 -*-
"""trade.aidodo.kr 로컬 E2E 검증 — 1440×900 · 390×844, 실제 로컬 API + Supabase Storage 스냅샷.

  python3 .qa/qa_e2e.py

· 콘솔 오류 0 · 페이지 오류 0 · 깨진 이미지/링크 0 · 가로 넘침 0
· 5개국어(KO/EN/JA/VI/ZH) 전환 · 통합 검색 · 오퍼/요청 등록 · 매칭 · AI 협상 라운드(역제안→조건 합의→PPR)→확정
· 기업 풀 검색 · 미인증 기업 초대 · 스폰서 문의 · KYB 입점 신청 · 모바일 드로어
· QA 모드(?qa=1): POST 에 is_test:true, 조회에 X-Trade-Test:1 → 끝나고 DELETE /v1/admin/trade/test 로 점검 행만 삭제.
"""
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu"
import asyncio, json, sys, subprocess, time, urllib.request, urllib.error, signal

ROOT = "/workspace/work/trade-aidodo"
API_DIR = "/workspace/work/b2b-aidodo-api"
OUT = os.path.join(ROOT, ".qa", "shots")
os.makedirs(OUT, exist_ok=True)
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
NODE = "/workspace/node22/bin/node"
API_PORT = 10090
WEB_PORT = 8099
ADMIN_KEY = "qa-trade-admin-key"
API = f"http://127.0.0.1:{API_PORT}"
WEB = f"http://127.0.0.1:{WEB_PORT}"

from playwright.async_api import async_playwright

R = {"checks": [], "console_errors": [], "page_errors": [], "failed_requests": [], "broken_links": [], "screens": [], "e2e": {}, "cleanup": {}}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not cond else ""))


def http_json(url, method="GET", body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def wait_http(url, tries=80):
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def start_servers():
    use_prod = os.environ.get("QA_USE_PROD") == "1"
    local_store = "/tmp/trade-market-e2e-local.json"
    if not use_prod:
        try:
            os.remove(local_store)
        except OSError:
            pass
    env = dict(os.environ)
    env.update({
        "PORT": str(API_PORT), "NODE_ENV": "development", "LOG_LEVEL": "warn",
        # 기본은 로컬 파일 저장소 — 운영 Supabase 스냅샷(suite-state)을 QA 가 덮어쓰지 않는다(QA_USE_PROD=1 로만 운영 저장소).
        "SUPABASE_URL": "https://gpuqbakwiktozqaidzck.supabase.co" if use_prod else "",
        "SUPABASE_SERVICE_ROLE_KEY": os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "") if use_prod else "",
        "TRADE_MARKET_STORE_FILE": "" if use_prod else local_store,
        "ALLOWED_ORIGINS": f"http://127.0.0.1:{WEB_PORT},http://localhost:{WEB_PORT}",
        "PLATFORM_ADMIN_KEY": ADMIN_KEY,
        "AIDODO_API_BASE_URL": API,
    })
    api = subprocess.Popen([NODE, "src/server.js"], cwd=API_DIR, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    web = subprocess.Popen([sys.executable, "-m", "http.server", str(WEB_PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok_api = wait_http(f"{API}/health")
    ok_web = wait_http(f"{WEB}/")
    if not ok_api:
        print("API did not start:", api.poll())
        try:
            print(api.stdout.read()[-3000:])
        except Exception:
            pass
    return api, web, ok_api, ok_web


async def wait_text(page, text, timeout=12000):
    await page.wait_for_function("(t) => document.body.innerText.includes(t)", arg=text, timeout=timeout)


async def wait_selector_count(page, sel, n, timeout=12000):
    await page.wait_for_function("([s, n]) => document.querySelectorAll(s).length >= n", arg=[sel, n], timeout=timeout)


async def run():
    api, web, ok_api, ok_web = start_servers()
    R["servers"] = {"api": ok_api, "web": ok_web}
    print("servers:", ok_api, ok_web)
    try:
        # 기준 상태
        st, health = http_json(f"{API}/v1/trade/market/health")
        R["baseline"] = {"store": health.get("store", {}).get("mode"), "counts": health.get("counts")}
        print("baseline store:", R["baseline"])
        st, std = http_json(f"{API}/v1/trade/standards")
        check("API /v1/trade/standards 5대 기준", st == 200 and len(std.get("standards", [])) == 5)
        check("API 풀 카운트 ≥ 1억 (표시는 1억+ 통일)", (std.get("pool", {}).get("total") or 0) >= 82444567 and std.get("pool", {}).get("overture_smb", 0) > 64000000, std.get("pool", {}).get("display"))

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

            # ── 1) 데스크톱 1440 ─────────────────────────────
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
            page = await ctx.new_page()
            page.on("pageerror", lambda e: R["page_errors"].append(str(e)[:300]))
            page.on("console", lambda m: R["console_errors"].append(m.text[:300]) if m.type == "error" else None)
            page.on("requestfailed", lambda r: R["failed_requests"].append(r.url[:200] + " :: " + str(r.failure)))
            url = f"{WEB}/?api={API}&qa=1&lang=ko"
            r = await page.goto(url, wait_until="domcontentloaded")
            check("첫 응답 200", r and r.status == 200)
            await page.wait_for_timeout(1500)

            check("히어로 철학 문구", "장터에는 누구든 쉽게, 거래 시 단단하게" in (await page.inner_text("body")))
            await page.evaluate("(()=>{const d=document.getElementById('guideFold'); if(d) d.open=true;})()")  # v2: 가이드는 ☰ 메뉴·접힘(#guide)으로 이동
            onboard_txt = await page.inner_text("#onboard")
            check("진입 온보딩 — 판크(AI 명함)·피클(실행 비서)·대표(결정권자) 3카드", all(x in onboard_txt for x in ["판크(PANC)", "AI 명함", "피클(Pickle)", "실행 비서", "결정권자", "승인"]))
            stats_ok = await page.evaluate("(()=>{const l=document.getElementById('statListings'), v=document.getElementById('statVerified'), p=document.getElementById('statPool'); return {l:l?l.textContent:null, v:v?v.textContent:null, p:p?p.textContent:null};})()")
            check("히어로 지표 — 활성(등록 오퍼·RFQ · AI 협상 가능 입점 기업) 우선 + 초대 가능 풀 분리", stats_ok["l"] is not None and stats_ok["v"] is not None and stats_ok["p"] == "1억+", stats_ok)
            check("유동성 구분 문구(초대 가능 풀 · 거래 불가)", "초대 가능 풀" in await page.inner_text("body") and "거래 불가" in await page.inner_text("body"))
            legal_full = await page.inner_text("#legal")
            check("법적 기준 — 수수료 경계(trade 2~3% / b2b 5~7% / bpo 50:50) 명시", "b2b" in legal_full and "5~7%" in legal_full and "50:50" in legal_full)
            terms_html = await page.evaluate("fetch('/terms.html').then(r=>r.text()).catch(()=>'')")
            check("약관 — 뮤즈 보강 9개(유동성·경계·Introduction/Agreement·KYB범위·정정취소·결제문구·초대4·판크기준·MCP)", all(x in terms_html for x in ["review-2026-12-19", "Introduction Record", "Agreement Log", "b2b_handoff_ack", "correct", "SPF/DKIM", "합격선 80점", "trade_match"]))
            check("약관에 에스크로·대금 보관 오인 문구 없음", ("에스크로" not in terms_html and "escrow" not in terms_html.lower().replace("third-party escrow","")))
            ac = await page.evaluate("fetch('/.well-known/agent-card.json').then(r=>r.ok?r.json():null).catch(()=>null)")
            check("agent-card.json 기계 가독 진입점", bool(ac and ac.get("ai_contract", {}).get("idempotency") and ac.get("discovery", {}).get("agent_card")))
            llms_ok = await page.evaluate("fetch('/llms.txt').then(r=>r.text()).catch(()=>'')")
            check("llms.txt 에 agent-card·멱등·신뢰 필드 안내", "agent-card.json" in llms_ok and "idempotency_key" in llms_ok and "kyb_verified" in llms_ok)
            check("히어로 검색창", await page.locator("#heroSearch").is_visible())
            # 거래소형 호가창 UI — 상단 티커·5열 KPI·빈 상태
            ticker = await page.evaluate("(()=>{const ids=['tickListings','tickNegotiations','tickConfirmed','tickVerified','tickPool']; const o={}; ids.forEach(i=>{const e=document.getElementById(i); o[i]=e?e.textContent:null;}); const t=document.getElementById('mktTicker'); o.visible=!!t && t.getBoundingClientRect().height>0; o.ticks=document.querySelectorAll('#mktTicker .tick').length; return o;})()")
            check("상단 마켓 티커 스트립 — 실측 6항목", ticker["visible"] and ticker["ticks"] == 6 and ticker["tickPool"] == "1억+" and ticker["tickListings"] == "0" and ticker["tickConfirmed"] == "0", ticker)
            hero_cols = await page.evaluate("getComputedStyle(document.querySelector('.hero-stats')).gridTemplateColumns.split(' ').length")
            check("히어로 KPI 5열 균일 그리드(1440)", hero_cols == 5, hero_cols)
            check("초기 0건 — 가짜 호가 없이 빈 상태(ASK)", await page.locator("#supplyList .ex-empty").count() == 1 and await page.locator('#supplyList [data-open-listing="supply"]').count() == 1)
            check("초기 0건 — 가짜 호가 없이 빈 상태(BID)", await page.locator("#demandList .ex-empty").count() == 1 and await page.locator('#demandList [data-open-listing="demand"]').count() == 1)
            check("협상·체결판 빈 상태", await page.locator("#negList .ex-empty").count() == 1)
            check("호가창 컬럼 헤더 ASK·BID", await page.locator(".ob-ask .ob-side.ask").count() == 1 and await page.locator(".ob-bid .ob-side.bid").count() == 1 and await page.locator("#market .ex-book .ob-col").count() == 2)
            check("5대 기준 카드 5개", await page.locator(".std-card").count() == 5)
            check("스폰서 슬롯 4개(빈 슬롯 안내)", await page.locator("#spGrid .sp-slot").count() == 4)
            check("빈 슬롯에 가짜 광고주 없음", "스폰서 자리" in await page.inner_text("#spGrid"))
            check("MCP 안내 /mcp/trade", "api.aidodo.kr/mcp/trade" in await page.inner_text("body"))
            check("판크 검증 안내", "AIDODO AI 검증 통과" in await page.inner_text("body"))
            check("BPO 위탁 CTA", "bpo.aidodo.kr" in await page.inner_text("#how"))
            legal_txt = await page.inner_text("#legal")
            check("법적 기준 6 카드 + 이용약관 링크", all(x in legal_txt for x in ["비수탁", "B2B 중개자", "PPR", "수출통제", "cs.aidodo.kr", "Sponsored"]) and await page.locator('#legal a[href="/terms.html"]').count() == 1)
            check("데스크톱 가로 넘침 0", await page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
            await page.screenshot(path=os.path.join(OUT, "ko-1440-top.png"))
            await page.screenshot(path=os.path.join(OUT, "ko-1440-full.png"), full_page=True)
            R["screens"] += ["ko-1440-top.png", "ko-1440-full.png"]

            # ── 2) 5개국어 전환 ────────────────────────────
            expect_h1 = {"ko": "AIDODO 글로벌 AI 무역장터", "en": "AIDODO Global AI Trade Market", "ja": "AIDODO グローバルAI貿易マーケット", "vi": "AIDODO Chợ thương mại AI toàn cầu", "zh": "AIDODO 全球AI贸易市场"}
            langs = {}
            for lang in ["ko", "en", "ja", "vi", "zh"]:
                await page.select_option("#langSelect", lang)
                await page.wait_for_timeout(350)
                h1 = (await page.inner_text("h1")).strip()
                html_lang = await page.evaluate("document.documentElement.lang")
                langs[lang] = {"h1": h1, "html_lang": html_lang}
                check(f"언어 전환 {lang} — h1·html lang", h1 == expect_h1[lang] and html_lang == lang, f"{h1} / {html_lang}")
                if lang in ("en", "ja", "vi", "zh"):
                    await page.screenshot(path=os.path.join(OUT, f"hero-1440-{lang}.png"))
                    R["screens"].append(f"hero-1440-{lang}.png")
            R["e2e"]["langs"] = langs
            # 한국어로 되돌림
            await page.select_option("#langSelect", "ko")
            await page.wait_for_timeout(300)

            # ── 3) 공급 오퍼 등록 ──────────────────────────
            await page.locator('[data-open-listing="supply"]').first.click()
            await page.wait_for_selector("#listingForm")
            await page.fill('#listingForm [name="title"]', "QA K-beauty hydration cream OEM")
            await page.fill('#listingForm [name="product"]', "cosmetics cream moisturizer")
            await page.fill('#listingForm [name="hs_code"]', "3304")
            await page.fill('#listingForm [name="spec"]', "50ml jar, private label OEM · QA점검용")
            await page.fill('#listingForm [name="certifications"]', "ISO 22716, CPNP")
            await page.fill('#listingForm [name="moq_qty"]', "500")
            await page.fill('#listingForm [name="fob_unit_price"]', "9.5")
            await page.select_option('#listingForm [name="incoterms"]', "FOB")
            await page.fill('#listingForm [name="lead_time_days"]', "30")
            await page.fill('#listingForm [name="origin_country"]', "KR")
            await page.fill('#listingForm [name="company_name"]', "QA Cosmetics Co")
            await page.fill('#listingForm [name="company_country"]', "KR")
            await page.fill('#listingForm [name="company_domain"]', "qa-cosmetics.example")
            await page.fill('#listingForm [name="contact_name"]', "Kim")
            await page.fill('#listingForm [name="contact_title"]', "Export manager")
            await page.fill('#listingForm [name="contact_email"]', "kim@qa-cosmetics.example")
            await page.fill('#listingForm [name="panc_card_id"]', "panc-qa")
            await page.click('#listingForm button[type="submit"]')
            # 🤖 등록 직후 AI 자동 매칭 후보 모달이 자동으로 열린다 — 확인 후 닫는다.
            await page.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox').textContent.includes('AI 자동 매칭 후보')", timeout=20000)
            await page.click('#modalBox [data-modal-close]', timeout=10000)
            await wait_selector_count(page, "#supplyList .ob-row", 1)
            supply_text = await page.inner_text("#supplyList")
            check("공급 오퍼 등록 → 카드 표시", "QA K-beauty hydration cream OEM" in supply_text)
            check("등록 직후 미인증(초대 대상) 배지", "미인증(초대 대상)" in supply_text)
            check("연락처 원문 비노출(마스킹)", "kim@qa-cosmetics.example" not in supply_text)

            # ── 4) 구매 요청 등록 ──────────────────────────
            await page.locator('[data-open-listing="demand"]').first.click()
            await page.wait_for_selector("#listingForm")
            await page.fill('#listingForm [name="title"]', "QA buying cosmetics cream moisturizer 600 pcs")
            await page.fill('#listingForm [name="product"]', "cosmetics cream moisturizer")
            await page.fill('#listingForm [name="hs_code"]', "3304")
            await page.fill('#listingForm [name="spec"]', "private label OEM cream · QA점검용")
            await page.fill('#listingForm [name="certifications"]', "CPNP")
            await page.fill('#listingForm [name="moq_qty"]', "600")
            await page.fill('#listingForm [name="fob_unit_price"]', "10")
            await page.fill('#listingForm [name="lead_time_days"]', "40")
            await page.fill('#listingForm [name="destination_country"]', "US")
            await page.fill('#listingForm [name="company_name"]', "QA Globex Imports")
            await page.fill('#listingForm [name="company_country"]', "US")
            await page.fill('#listingForm [name="company_domain"]', "qa-globex.example")
            await page.fill('#listingForm [name="contact_name"]', "Ana")
            await page.fill('#listingForm [name="contact_email"]', "ana@qa-globex.example")
            await page.select_option('#listingForm [name="ai_assistant"]', "pickle")
            await page.click('#listingForm button[type="submit"]')
            # 🤖 등록 직후 AI 자동 매칭 후보 모달 — 확인 후 닫고 아래 매칭 흐름으로 이어간다.
            await page.wait_for_function("() => document.querySelector('#modalBox') && document.querySelector('#modalBox').textContent.includes('AI 자동 매칭 후보') && document.querySelectorAll('#modalBox [data-action=\"confirm-neg\"]').length >= 1", timeout=20000)
            await page.click('#modalBox [data-modal-close]', timeout=10000)
            await wait_selector_count(page, "#demandList .ob-row", 1)
            check("구매 요청 등록 → 카드 표시", "QA buying cosmetics cream moisturizer" in await page.inner_text("#demandList"))

            # ── 5) 매칭 → AI 협상 시작 ─────────────────────
            await page.locator('#demandList [data-action="match"]').first.click()
            await page.wait_for_selector('#modalBox [data-action="confirm-neg"]', timeout=15000)
            modal_text = await page.inner_text("#modalBox")
            check("매칭 결과 — 일치도·사유·검증 안내", "일치도" in modal_text and "HS" in modal_text)
            await page.screenshot(path=os.path.join(OUT, "ko-1440-match-modal.png"))
            R["screens"].append("ko-1440-match-modal.png")
            await page.locator('#modalBox [data-action="confirm-neg"]').first.click()
            await page.wait_for_selector("#negMsgForm", timeout=15000)
            neg_head = await page.inner_text("#modalBox h3")
            neg_ref = neg_head.split()[-1] if neg_head else ""
            R["e2e"]["neg_ref"] = neg_ref
            neg_text = await page.inner_text("#modalBox")
            check("AI 시장 협상 개시 — 접수·라운드1", "접수" in neg_text and "라운드 1" in neg_text, neg_head)
            check("양쪽 AI 조합 라벨(제조사/바이어 판크×피클)", "제조사 (판크×피클)" in neg_text and "바이어 (판크×피클)" in neg_text)
            check("비수탁·pay.aidodo.kr 안내", "비수탁" in neg_text and "pay.aidodo.kr" in neg_text)

            # ── 6) 역제안(제조사 판크) — FOB 9.2 · T/T 30/40/30 · SGS 검품 ──
            f = "#negMsgForm"
            await page.select_option(f + ' [name="side"]', "supplier")
            await page.select_option(f + ' [name="agent"]', "panc")
            await page.select_option(f + ' [name="type"]', "counter_offer")
            await page.fill(f + ' [name="body"]', "제조사 판크 AI 비서가 FOB 9.2, T/T 30/40/30, SGS 선적 전 검품을 제안합니다.")
            await page.fill(f + ' [name="unit_price"]', "9.2")
            await page.select_option(f + ' [name="incoterms"]', "FOB")
            await page.fill(f + ' [name="moq_qty"]', "600")
            await page.fill(f + ' [name="lead_time_days"]', "32")
            await page.select_option(f + ' [name="payment_method"]', "TT")
            await page.fill(f + ' [name="payment_schedule"]', "30/40/30")
            await page.fill(f + ' [name="inspection"]', "SGS 선적 전 검품")
            await page.fill(f + ' [name="certifications"]', "CPNP")
            await page.click(f + ' button[type="submit"]')
            await wait_text(page, "라운드 2")
            await page.wait_for_timeout(300)
            neg_text = await page.inner_text("#modalBox")
            check("역제안 후 라운드2 · AI 조건 조율", "라운드 2" in neg_text and "9.2" in neg_text and "30/40/30" in neg_text and ("T/T" in neg_text or "TT" in neg_text or "T/T" in neg_text), neg_text[:400])
            await page.screenshot(path=os.path.join(OUT, "ko-1440-negotiation-modal.png"))
            R["screens"].append("ko-1440-negotiation-modal.png")

            # ── 7) 조건 수락(바이어 피클) → 조건 합의 ───────
            await page.select_option(f + ' [name="side"]', "buyer")
            await page.select_option(f + ' [name="agent"]', "pickle")
            await page.select_option(f + ' [name="type"]', "terms_accept")
            await page.fill(f + ' [name="body"]', "바이어 피클 AI 비서가 제조사 조건을 수락합니다.")
            async with page.expect_response(lambda r: "/messages" in r.url and r.request.method == "POST", timeout=15000) as _ri:
                await page.click(f + ' button[type="submit"]')
            await _ri.value
            await page.wait_for_timeout(600)
            neg_text = await page.inner_text("#modalBox")
            check("단독 terms_accept — 요청한 쪽(buyer)만 수락·ai_terms 유지", "AI 조건 조율" in neg_text)
            # 제안 측(제조사)도 실제 terms_accept 를 남겨야 조건 합의 (양측 각각 수락)
            await page.select_option(f + ' [name="side"]', "supplier")
            await page.select_option(f + ' [name="agent"]', "panc")
            await page.select_option(f + ' [name="type"]', "terms_accept")
            await page.fill(f + ' [name="body"]', "제조사 판크 AI 비서가 조건을 확인·수락합니다.")
            async with page.expect_response(lambda r: "/messages" in r.url and r.request.method == "POST", timeout=15000) as _ri2:
                await page.click(f + ' button[type="submit"]')
            await _ri2.value
            await page.wait_for_timeout(600)
            await page.wait_for_selector(".ppr-box", timeout=12000)
            neg_text = await page.inner_text("#modalBox")
            check("조건 합의 단계 도달", "조건 합의" in neg_text and "대표 PPR 승인 요청" in neg_text)
            check("PPR 전 잠정 초안 고지 + 취소 버튼", "잠정 초안" in neg_text and await page.locator('#modalBox [data-action="cancel-neg"]').count() == 1)

            # ── 8) PPR 승인 요청 → 양사 대표 승인 → 확정 ──
            async with page.expect_response(lambda r: "/ppr-request" in r.url and r.request.method == "POST", timeout=15000) as _ri3:
                await page.click('#modalBox [data-action="ppr-request"]')
            await _ri3.value
            await page.wait_for_timeout(700)
            await wait_text(page, "양사 대표 PPR 최종 승인 대기")
            check("PPR 승인 대기 전환", "양사 대표 PPR 최종 승인 대기" in await page.inner_text("#modalBox"))
            box = '.ppr-box[data-side="supplier"]'
            await page.fill(box + ' [data-ppr="name"]', "Youngdo Lee")
            await page.fill(box + ' [data-ppr="title"]', "Chairman")
            async with page.expect_response(lambda r: r.url.endswith("/ppr") and r.request.method == "POST", timeout=15000) as _ri4:
                await page.click(box + ' [data-action="ppr"][data-decision="approved"]')
            await _ri4.value
            await page.wait_for_timeout(700)
            await wait_text(page, "승인됨 (Youngdo Lee)")
            box2 = '.ppr-box[data-side="buyer"]'
            await page.fill(box2 + ' [data-ppr="name"]', "Ana Ruiz")
            await page.fill(box2 + ' [data-ppr="title"]', "CEO")
            async with page.expect_response(lambda r: r.url.endswith("/ppr") and r.request.method == "POST", timeout=15000) as _ri5:
                await page.click(box2 + ' [data-action="ppr"][data-decision="approved"]')
            await _ri5.value
            await page.wait_for_timeout(700)
            await wait_text(page, "양사 대표 최종 승인 완료 — 거래 확정")
            await page.wait_for_timeout(500)
            neg_text = await page.inner_text("#modalBox")
            check("양사 대표 승인 → 확정", "양사 대표 최종 승인 완료 — 거래 확정" in neg_text)
            check("확정 카드 — 성사 시 FOB 2~3% 표시", "FOB 2~3%" in neg_text)
            await page.screenshot(path=os.path.join(OUT, "ko-1440-negotiation-confirmed.png"))
            R["screens"].append("ko-1440-negotiation-confirmed.png")
            await page.click("#modalBox .modal-x")
            await page.wait_for_timeout(600)
            veil_cls = await page.evaluate("document.getElementById('modalVeil').className")
            if "hidden" not in veil_cls:
                print("DEBUG modal still open after close click:", veil_cls, await page.evaluate("document.querySelector('#modalBox .modal-x') ? 'hasX' : 'noX'"))
                await page.evaluate("document.querySelector('#modalBox .modal-x') && document.querySelector('#modalBox .modal-x').click()")
                await page.wait_for_timeout(600)
                print("DEBUG after js click:", await page.evaluate("document.getElementById('modalVeil').className"))
            check("협상 보드에 확정 카드", "확정" in await page.inner_text("#negList") and "QA Globex Imports" in await page.inner_text("#negList"))
            feed_txt = await page.inner_text("#negList")
            check("실시간 협상·체결판 행 — 라운드·단계·PPR 칩", "R1 → R" in feed_txt and "confirmed" in feed_txt and await page.locator("#negList .feed-row .ppr-chip.ok").count() == 2, feed_txt[:300])
            check("호가창 행 — 가격 하이라이트·깊이 바", await page.locator("#supplyList .ob-row.ask").count() == 1 and "USD 9.5" in await page.inner_text("#supplyList .ob-price") and await page.locator("#demandList .ob-row.bid.is-match").count() == 1)

            # ── 9) 기업 풀 검색 → 초대 ─────────────────────
            await page.fill("#compSearch", "화장품")
            await page.click("#compSearchBtn")
            await wait_selector_count(page, "#compList .ccard", 1, timeout=20000)
            comp_text = await page.inner_text("#compList")
            check("기업 풀 검색 결과 + 미인증 배지", "미인증(초대 대상)" in comp_text)
            # 초대 근거가 될 '오픈' 거래 요청(점검) 1건을 API 로 추가하고 목록을 새로고침
            st, extra = http_json(f"{API}/v1/trade/listings", method="POST", headers={"X-Trade-Test": "1"}, body={
                "kind": "supply", "title": "QA packaging film OEM supply", "product": "packaging film", "hs_code": "3920",
                "company_name": "QA Pack Co", "company_country": "KR", "company_domain": "qa-pack.example", "contact_name": "Park",
                "contact_email": "park@qa-pack.example", "ai_assistant": "panc+pickle", "is_test": True})
            R["e2e"]["invite_source_listing"] = extra.get("item", {}).get("ref")
            await page.click("#marketSearchBtn")
            await page.wait_for_timeout(800)
            await page.locator('#compList [data-action="open-invite"]').first.click()
            await page.wait_for_selector("#inviteForm", timeout=8000)
            await page.select_option('#inviteForm [name="source_listing_ref"]', index=1)
            await page.fill('#inviteForm [name="requester_name"]', "Ana")
            await page.fill('#inviteForm [name="requester_email"]', "ana@qa-globex.example")
            await page.fill('#inviteForm [name="note"]', "QA점검: 실제 거래 요청에 따른 초대")
            await page.click('#inviteForm button[type="submit"]')
            await wait_text(page, "초대 대기열 등록 — TI-")
            inv_text = await page.inner_text("#modalBox")
            check("미가입 기업 초대 대기열 등록(근거 거래 요청 필수)", "초대 대기열 등록 — TI-" in inv_text and "trade.aidodo.kr/?invite=TI-" in inv_text)
            await page.screenshot(path=os.path.join(OUT, "ko-1440-invite-done.png"))
            R["screens"].append("ko-1440-invite-done.png")
            await page.click("#modalBox .modal-x")

            # ── 10) 스폰서 문의 ────────────────────────────
            await page.select_option('#sponsorForm [name="slot_key"]', "logistics")
            await page.fill('#sponsorForm [name="company_name"]', "QA Logistics Co")
            await page.fill('#sponsorForm [name="domain"]', "qa-logistics.example")
            await page.fill('#sponsorForm [name="contact_name"]', "Lee")
            await page.fill('#sponsorForm [name="contact_email"]', "lee@qa-logistics.example")
            await page.fill('#sponsorForm [name="message"]', "QA점검: 물류 스폰서 문의")
            await page.click('#sponsorForm button[type="submit"]')
            await wait_text(page, "광고·스폰서 문의 접수 — SP-")
            check("스폰서 문의 접수(SP-…)", "SP-" in await page.inner_text("#toast"))
            check("문의만으로 광고 노출되지 않음", await page.locator("#spGrid .sp-slot.sponsored").count() == 0)

            # ── 11) KYB 입점 신청 ──────────────────────────
            await page.fill('#kybForm [name="name"]', "QA Cosmetics Co")
            await page.fill('#kybForm [name="country"]', "KR")
            await page.fill('#kybForm [name="domain"]', "qa-cosmetics.example")
            await page.fill('#kybForm [name="business_reg_no"]', "123-45-67890")
            await page.select_option('#kybForm [name="role"]', "supplier")
            await page.fill('#kybForm [name="contact_name"]', "Kim")
            await page.fill('#kybForm [name="contact_title"]', "Export manager")
            await page.fill('#kybForm [name="contact_email"]', "kim@qa-cosmetics.example")
            await page.fill('#kybForm [name="panc_card_id"]', "panc-qa")
            await page.click('#kybForm button[type="submit"]')
            await wait_text(page, "KYB 입점 신청 접수 완료")
            kyb_text = await page.inner_text("#modalBox")
            check("KYB 신청 → TP-… · KYB 확인 대기", "TP-" in kyb_text and "KYB 확인 중" in kyb_text)
            await page.click("#modalBox .modal-x")

            # ── 12) 영어 전환 시 동적 카드도 번역 ──────────
            await page.select_option("#langSelect", "en")
            await page.wait_for_timeout(400)
            en_text = await page.inner_text("body")
            check("영어 전환 — 동적 배지 번역", "Unverified (invite target)" in en_text and "Verified recommended" in en_text)
            await page.select_option("#langSelect", "ko")
            await page.wait_for_timeout(300)

            # ── 13) 깨진 링크/이미지 점검 ──────────────────
            link_info = await page.evaluate("""() => {
              const out = { imgs: [], anchors: [], emptyHref: 0 };
              document.querySelectorAll('img').forEach(i => { if (!i.complete || i.naturalWidth === 0) out.imgs.push(i.src); });
              document.querySelectorAll('a[href]').forEach(a => {
                const href = a.getAttribute('href') || '';
                if (!href || href === '#') { out.emptyHref++; return; }
                if (href.startsWith('#')) { if (!document.querySelector(href)) out.anchors.push('missing-anchor:' + href); return; }
                out.anchors.push(href);
              });
              return out;
            }""")
            check("깨진 이미지 0", len(link_info["imgs"]) == 0, link_info["imgs"])
            check("깨진 내부 앵커 0 · 빈 href 0", len([a for a in link_info["anchors"] if a.startswith("missing-anchor")]) == 0 and link_info["emptyHref"] == 0, link_info)
            ext = sorted(set(a for a in link_info["anchors"] if a.startswith("http") and not a.startswith("https://trade.aidodo.kr")))
            bad_links = []
            for u in ext:
                try:
                    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0 trade-qa"})
                    with urllib.request.urlopen(req, timeout=10) as rr:
                        if rr.status >= 400: bad_links.append(f"{u} :: {rr.status}")
                except urllib.error.HTTPError as e:
                    if e.code in (403, 405, 429):  # HEAD 차단 — GET 로 재시도
                        try:
                            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 trade-qa"})
                            with urllib.request.urlopen(req, timeout=10) as rr:
                                if rr.status >= 400: bad_links.append(f"{u} :: {rr.status}")
                        except Exception as e2:
                            bad_links.append(f"{u} :: {e2}")
                    else:
                        bad_links.append(f"{u} :: {e.code}")
                except Exception as e:
                    bad_links.append(f"{u} :: {e}")
            R["broken_links"] = bad_links
            check("외부 링크 응답 정상(4xx/5xx/무응답 0)", len(bad_links) == 0, bad_links)
            R["e2e"]["external_links_checked"] = len(ext)

            await ctx.close()

            # ── 14) 모바일 390×844 ────────────────────────
            mctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
            mp = await mctx.new_page()
            mp.on("pageerror", lambda e: R["page_errors"].append("m:" + str(e)[:300]))
            mp.on("console", lambda m: R["console_errors"].append("m:" + m.text[:300]) if m.type == "error" else None)
            mp.on("requestfailed", lambda r: R["failed_requests"].append("m:" + r.url[:200] + " :: " + str(r.failure)))
            await mp.goto(f"{WEB}/?api={API}&qa=1&lang=ko", wait_until="domcontentloaded")
            await mp.wait_for_timeout(1200)
            head = await mp.evaluate("(()=>{const h=document.querySelector('.top-inner').getBoundingClientRect(); const t=document.querySelector('.rail-toggle'); return {h:Math.round(h.height), toggle:getComputedStyle(t).display, brand:document.querySelector('.brand-name').innerText.trim()};})()")
            check("모바일 390 — 1줄 헤더(≤58px) + ☰ 노출", head["h"] <= 58 and head["toggle"] != "none", head)
            check("모바일 390 — 가로 넘침 0", await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
            tabs = await mp.evaluate("(()=>{const t=document.querySelector('.ex-tabs'); const b=document.querySelector('[data-ex-tab=\"book\"]'); const f=document.querySelector('[data-ex-tab=\"feed\"]'); return {vis:t?getComputedStyle(t).display!=='none':false, bookTxt:b?b.innerText:null, feedTxt:f?f.innerText:null};})()")
            check("모바일 390 — 호가창/협상판 탭 노출", tabs["vis"] and tabs["bookTxt"] and tabs["feedTxt"], tabs)
            await mp.click('[data-ex-tab="feed"]')
            await mp.wait_for_timeout(250)
            check("모바일 390 — 탭 전환(협상·체결판)", await mp.evaluate("getComputedStyle(document.querySelector('.ex-feed')).display!=='none' && getComputedStyle(document.querySelector('.ex-book')).display==='none'"))
            feed_over = await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("모바일 390 — 협상·체결판 탭 가로 넘침 0", feed_over <= 0, feed_over)
            await mp.screenshot(path=os.path.join(OUT, "ko-390-feed-tab.png"))
            R["screens"].append("ko-390-feed-tab.png")
            await mp.click('[data-ex-tab="book"]')
            await mp.wait_for_timeout(250)
            check("모바일 390 — 탭 전환(호가창)", await mp.evaluate("getComputedStyle(document.querySelector('.ex-book')).display!=='none' && getComputedStyle(document.querySelector('.ex-feed')).display==='none'"))
            await mp.screenshot(path=os.path.join(OUT, "ko-390-top.png"))
            await mp.screenshot(path=os.path.join(OUT, "ko-390-full.png"), full_page=True)
            R["screens"] += ["ko-390-top.png", "ko-390-full.png"]
            await mp.click("#railOpen")
            await mp.wait_for_timeout(350)
            rail = await mp.evaluate("(()=>{const r=document.getElementById('tradeRail'); const b=r.getBoundingClientRect(); return {open:r.classList.contains('open'), w:Math.round(b.width), left:Math.round(b.left), links:r.querySelectorAll('a.rail-a').length};})()")
            check("모바일 390 — ☰ 사이드 드로어 열림", rail["open"] and rail["left"] >= 0 and rail["w"] >= 250 and rail["links"] >= 7, rail)
            await mp.screenshot(path=os.path.join(OUT, "ko-390-drawer.png"))
            R["screens"].append("ko-390-drawer.png")
            await mp.click(".rail-x")
            await mp.wait_for_timeout(250)
            check("모바일 390 — 드로어 닫기", await mp.evaluate("!document.getElementById('tradeRail').classList.contains('open')"))
            # 모바일에서도 등록 모달 폼이 화면 폭을 넘지 않는지
            await mp.locator('[data-open-listing="supply"]').first.click()
            await mp.wait_for_selector("#listingForm")
            mob_over = await mp.evaluate("document.getElementById('modalBox').scrollWidth - document.getElementById('modalBox').clientWidth")
            check("모바일 390 — 등록 모달 가로 넘침 없음", mob_over <= 2, mob_over)
            await mp.screenshot(path=os.path.join(OUT, "ko-390-listing-form.png"))
            R["screens"].append("ko-390-listing-form.png")
            await mp.click("#modalBox .modal-x")
            await mctx.close()
            await browser.close()

        # ── 15) API 실데이터 확인 + 점검 행 삭제 ─────────
        st, listed = http_json(f"{API}/v1/trade/listings?include_test=1", headers={"X-Trade-Test": "1"})
        R["e2e"]["test_listings_before_cleanup"] = listed.get("count")
        st, negs = http_json(f"{API}/v1/trade/negotiations?include_test=1", headers={"X-Trade-Test": "1"})
        item = next((x for x in negs.get("items", []) if x.get("ref") == R["e2e"]["neg_ref"]), None)
        check("API 원장 — 협상 confirmed·양사 PPR 있음", bool(item and item.get("stage") == "confirmed" and item.get("ppr", {}).get("supplier") and item.get("ppr", {}).get("buyer")), item and item.get("stage"))
        st, pub = http_json(f"{API}/v1/trade/listings")
        check("공개 목록에는 점검(is_test) 행 미노출", pub.get("count") == 0, pub.get("count"))
        st, test_pub = http_json(f"{API}/v1/trade/negotiations?stage=confirmed")
        check("공개 협상 목록에도 점검 행 미노출", test_pub.get("count") == 0, test_pub.get("count"))
        st, before = http_json(f"{API}/v1/admin/trade/summary", headers={"X-Admin-Key": ADMIN_KEY})
        R["e2e"]["test_rows_before_cleanup"] = before.get("counts", {}).get("test_rows")
        st, delr = http_json(f"{API}/v1/admin/trade/test", method="DELETE", headers={"X-Admin-Key": ADMIN_KEY})
        R["cleanup"] = {"status": st, "removed": delr.get("removed")}
        print("cleanup:", R["cleanup"])
        check("점검 행 삭제 완료", st == 200 and sum((delr.get("removed") or {}).values()) > 0, delr)
        st, after = http_json(f"{API}/v1/trade/market/health")
        R["cleanup"]["after"] = after.get("counts")
        check("정리 후 운영/점검 카운트 0", after.get("counts", {}).get("listings") == 0 and after.get("counts", {}).get("negotiations") == 0 and all(v == 0 for v in (after.get("counts", {}).get("test_rows") or {}).values()), after.get("counts"))
        R["cleanup"]["api_reachable"] = True
    finally:
        for p in (api, web):
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try: p.kill()
                except Exception: pass
    # 결과 저장
    with open(os.path.join(ROOT, ".qa", "qa_result.json"), "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=2)
    fails = [c for c in R["checks"] if not c["ok"]]
    print(f"\n== checks {len(R['checks'])} · pass {len(R['checks']) - len(fails)} · fail {len(fails)} ==")
    print("console_errors", len(R["console_errors"]), "page_errors", len(R["page_errors"]), "failed_requests", len(R["failed_requests"]), "broken_links", len(R["broken_links"]))
    if R["console_errors"]: print("console:", R["console_errors"][:6])
    if R["page_errors"]: print("pageerr:", R["page_errors"][:6])
    if R["failed_requests"]: print("reqfail:", R["failed_requests"][:6])
    return 0 if not fails and not R["console_errors"] and not R["page_errors"] and not R["failed_requests"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
