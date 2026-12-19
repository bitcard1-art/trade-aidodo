# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 뮤즈 최종 검수 P0·P1·P2 + 추가 지적 회귀 QA (로컬 API 파일 저장소).

  python3 .qa/qa_p0_fix.py
  (사전: 로컬 API 10091 + http.server 8123 구동 — 스크립트가 없으면 직접 띄운다)

검증:
 · P0-1 loginBtn 5개국어 정상 번역(KO/EN/JA/VI/ZH)
 · P0-2 외국인 본부 4명 카드 AI 페르소나 배지·고지·판크 명함 링크
 · P1-4 AI 상담 입력창 + 전송 + 즉답, 플로팅 버튼 하단 여백
 · P1-5 푸터·title 번역, JA 気配/Sponsored 잔존 제거
 · P2 티커 우측 잘림, 앵커 scroll-margin, 체크박스 정렬, VI 배지 줄바꿈, Sponsored 표기 통일
 · 추가: 호가 등록 직후 통계 즉시 갱신, 로딩 스피너/disabled, 무조건 보장 경고 배지
"""
import os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
import asyncio, json, re, subprocess, sys, time, urllib.request
from playwright.async_api import async_playwright

ROOT = "/workspace/work/trade-aidodo"
API_DIR = "/workspace/work/b2b-aidodo-api"
WEB = os.environ.get("QA_WEB", "http://127.0.0.1:8123")
API = os.environ.get("QA_API", "http://127.0.0.1:10091")
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
NODE = "/workspace/node22/bin/node"
OUT = os.path.join(ROOT, ".qa", "shots")
os.makedirs(OUT, exist_ok=True)

R = {"checks": [], "console_errors": [], "page_errors": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not cond else ""))


def wait_http(url, tries=60):
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


procs = []
if not wait_http(f"{API}/health", tries=1):
    env = dict(os.environ)
    env.update({
        "PORT": "10091", "NODE_ENV": "test", "LOG_LEVEL": "warn",
        "SUPABASE_URL": "", "SUPABASE_SERVICE_ROLE_KEY": "",
        "TRADE_MARKET_STORE_FILE": "/tmp/trade-market-qa.json",
        "ALLOWED_ORIGINS": f"{WEB},http://localhost:8123",
        "PLATFORM_ADMIN_KEY": "qa-admin",
        "TRADE_MARKET_WRITE_RATE_LIMIT_PER_HOUR": "0",
        "TRADE_MARKET_SEARCH_RATE_LIMIT_PER_HOUR": "0",
        "TRADE_MARKET_INVITE_RATE_LIMIT_PER_HOUR": "0",
    })
    try:
        os.remove("/tmp/trade-market-qa.json")
    except OSError:
        pass
    procs.append(subprocess.Popen([NODE, "src/server.js"], cwd=API_DIR, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    wait_http(f"{API}/health")
if not wait_http(f"{WEB}/index.html", tries=1):
    procs.append(subprocess.Popen([sys.executable, "-m", "http.server", "8123", "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    wait_http(f"{WEB}/index.html")

URL = f"{WEB}/index.html?api={API}"


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        page.on("console", lambda m: R["console_errors"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: R["page_errors"].append(str(e)))
        page.on("response", lambda r: R.setdefault("listing_responses", []).append({"url": r.url, "status": r.status}) if "/v1/trade/listings" in r.url else None)

        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(400)

        # P0-1 loginBtn 5개국어
        expect = {"ko": "로그인", "en": "Sign in", "ja": "ログイン", "vi": "Đăng nhập", "zh": "登录"}
        for ln, txt in expect.items():
            await page.select_option("#langSelect", ln)
            await page.wait_for_timeout(120)
            got = (await page.locator("#loginBtn").inner_text()).strip()
            check(f"P0-1 loginBtn [{ln}] = {txt}", got == txt, got)
            check(f"P0-1 loginBtn [{ln}] no raw key", "loginBtn" not in got, got)

        # P0-2 페르소나 배지·고지·판크 링크
        await page.select_option("#langSelect", "ko")
        await page.wait_for_timeout(120)
        badges = await page.locator("#team .team-card .persona-badge").count()
        check("P0-2 페르소나 배지 4장", badges == 4, badges)
        badge_txt = (await page.locator("#team .team-card .persona-badge").first.inner_text()).strip()
        check("P0-2 배지 문구 'AI 페르소나 · PANC AI 명함'", "AI 페르소나" in badge_txt and "PANC" in badge_txt, badge_txt)
        note = (await page.locator("#team .persona-note").inner_text()).strip()
        check("P0-2 고지 문구(실존 임원 오인 방지)", "AI 페르소나" in note and "실존 임원" in note and "이영도" in note, note[:60])
        links = await page.locator("#team .team-card a.team-panc").evaluate_all("els => els.map(e => e.href)")
        check("P0-2 판크 명함 링크 4개", len(links) == 4 and all("panc.krsys.net/c/" in h for h in links), links)
        exp_ids = ["cmxtj7t2h01eliuvecjv0b7vi", "cmxtjinam01ftiuvex7hzcw8z", "cmxtjjknp01g7iuve8jwudr1a", "cmxtjjogp01gliuvegvih3i14"]
        check("P0-2 판크 ID 4명 일치", all(any(i in h for h in links) for i in exp_ids), links)
        for ln in ["en", "ja", "vi", "zh"]:
            await page.select_option("#langSelect", ln)
            await page.wait_for_timeout(100)
            nt = (await page.locator("#team .persona-note").inner_text()).strip()
            bt = (await page.locator("#team .team-card .persona-badge").first.inner_text()).strip()
            check(f"P0-2 페르소나 고지 [{ln}] 번역", ("AI" in nt) and ("이 4명" not in nt) and ("AI 페르소나" not in nt) and ("PANC" in bt), nt[:50])

        # P1-4 AI 상담 입력창 + 즉답
        await page.select_option("#langSelect", "ko")
        await page.click("#aiFab")
        check("P1-4 AI 상담 패널 열림", await page.locator("#aiPanel").is_visible())
        check("P1-4 질문 입력창 존재", await page.locator("#consultInput").is_visible())
        await page.fill("#consultInput", "수수료는 얼마인가요?")
        await page.click("#consultSend")
        await page.wait_for_timeout(420)
        msgs = await page.locator("#consultLog .ai-msg.bot").all_inner_texts()
        check("P1-4 상담 즉답(수수료)", any("FOB 2~3%" in m for m in msgs[1:]), msgs[-2:])
        await page.click("#consultQuick [data-consult-q='caKyb']")
        await page.wait_for_timeout(420)
        msgs = await page.locator("#consultLog .ai-msg.bot").all_inner_texts()
        check("P1-4 빠른질문 즉답(KYB)", any("KYB" in m and "무료" in m for m in msgs[1:]), msgs[-1][:60])
        # 플로팅 버튼이 푸터 하단 링크/카드를 가리지 않도록 하단 여백
        pad = await page.evaluate("getComputedStyle(document.querySelector('footer')).paddingBottom")
        check("P1-4 플로팅 버튼 대비 하단 여백", int(pad.replace('px', '')) >= 90, pad)
        await page.click("#aiPanelX")

        # P1-5 title·footer 번역, JA 잔존 제거
        await page.select_option("#langSelect", "en")
        await page.wait_for_timeout(120)
        check("P1-5 title EN", "Global AI Trade Marketplace" in await page.title(), await page.title())
        fpr = (await page.locator("footer a[data-i18n='footPrivacy']").inner_text()).strip()
        check("P1-5 footer privacy EN", fpr == "Privacy notice", fpr)
        check("P1-5 footer api EN no 한국어", "한국어" not in (await page.locator("[data-i18n='footApi']").inner_text()))
        await page.select_option("#langSelect", "ja")
        await page.wait_for_timeout(150)
        check("P1-5 title JA", "貿易" in await page.title(), await page.title())
        body = await page.locator("body").inner_text()
        check("P1-5 JA 気配 잔존 0", "気配" not in body)
        check("P1-5 JA Sponsored 잔존 0", "Sponsored" not in body)
        spsub = (await page.locator("[data-i18n='spSub']").inner_text()).strip()
        check("P1-5 JA spSub 자연어", "スポンサー" in spsub and "Sponsored" not in spsub and "광고" not in spsub, spsub[:70])
        for ln in ["vi", "zh"]:
            await page.select_option("#langSelect", ln)
            await page.wait_for_timeout(150)
            nodes = await page.locator("[data-i18n]").evaluate_all("els => els.filter(e => /[가-힣]/.test(e.textContent)).map(e => (e.getAttribute('data-i18n')||'') + ':' + e.textContent.slice(0,40))")
            allow = {"footOrg"}
            bad = [x for x in nodes if x.split(':')[0] not in allow]
            check(f"P1-5 [{ln}] 한글 잔존 0", len(bad) == 0, bad[:4])

        # P2 티커 우측 잘림 — 마지막 틱 오른쪽 끝이 스크롤 끝에서 잘리지 않음
        await page.select_option("#langSelect", "ko")
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.wait_for_timeout(150)
        t = await page.evaluate("""() => { const tr=document.querySelector('.ticker-track'); const last=tr.querySelector('.tick:last-child'); tr.scrollLeft=tr.scrollWidth; const rr=last.getBoundingClientRect(); const trr=tr.getBoundingClientRect(); return {sw:tr.scrollWidth, cw:tr.clientWidth, lastRight:Math.round(rr.right), trackRight:Math.round(trr.right), padRight:getComputedStyle(tr).paddingRight}; }""")
        check("P2 티커 마지막 틱 잘림 없음(1440)", t["lastRight"] <= t["trackRight"] + 1, t)

        # P2 앵커 scroll-margin-top — #team 이동 후 제목이 헤더에 가리지 않음
        await page.evaluate("document.getElementById('team').scrollIntoView({behavior:'instant', block:'start'})")
        await page.wait_for_timeout(150)
        sm = await page.evaluate("""() => { const h=document.querySelector('.site-header').getBoundingClientRect(); const s=document.getElementById('team').getBoundingClientRect(); return {headerBottom:Math.round(h.bottom), sectionTop:Math.round(s.top), sm:getComputedStyle(document.getElementById('team')).scrollMarginTop}; }""")
        check("P2 앵커 scroll-margin-top 적용", int(sm["sm"].replace("px", "")) >= 60 and sm["sectionTop"] >= sm["headerBottom"] - 2, sm)

        # P2 체크박스 정렬
        ck = await page.evaluate("""() => { const l=document.querySelector('.chk'); const i=l.querySelector('input'); const s=l.querySelector('span'); const ir=i.getBoundingClientRect(), sr=s.getBoundingClientRect(); return {dy: Math.round(Math.abs((ir.top+ir.height/2)-(sr.top+sr.height/2))), ih: Math.round(ir.height), overflow: Math.round(Math.abs(ir.top - l.getBoundingClientRect().top))}; }""")
        check("P2 체크박스 수직 정렬", ck["dy"] <= 2 and ck["ih"] >= 14, ck)

        # P2 Sponsored 표기 통일
        await page.select_option("#langSelect", "ko")
        await page.wait_for_timeout(120)
        check("P2 광고 표기 통일(ko 배지 키)", "Sponsored · 광고" in (await page.locator("[data-i18n='spSub']").inner_text()))

        # 추가: 호가 등록 → 통계 즉시 갱신 + 로딩 스피너 + AI 자동 매칭 모달
        before = int((await page.locator("#tickListings").inner_text()).strip())
        await page.click("[data-open-listing='supply']")
        await page.wait_for_selector("#listingForm")
        await page.fill("#listingForm input[name='title']", "QA 코스메틱 크림 OEM")
        await page.fill("#listingForm input[name='product']", "cosmetics cream")
        await page.fill("#listingForm input[name='company_name']", "QA Beauty Co")
        await page.fill("#listingForm input[name='contact_name']", "QA Kim")
        await page.fill("#listingForm input[name='contact_email']", "qa@example.com")
        # 응답 350ms 지연(페이지 내 fetch 래퍼)으로 busy 상태 확인
        await page.evaluate("""() => { if (window.__qaSlow) return; window.__qaSlow = true; const of = window.fetch; window.fetch = function(u, o){ if (String(u).indexOf('/v1/trade/listings') >= 0 && o && o.method === 'POST') return new Promise(function(res){ setTimeout(function(){ res(of.call(window, u, o)); }, 350); }); return of.call(window, u, o); }; }""")
        await page.click("#listingForm button[type='submit']")
        await page.wait_for_timeout(80)
        busy = await page.evaluate("""() => { const b=document.querySelector('#listingForm button[type=submit]'); return b ? {disabled:b.disabled, cls:b.className, spin:!!b.querySelector('.spin')} : null; }""")
        check("추가 로딩 스피너/disabled 표시", busy and busy["disabled"] and "busy" in busy["cls"] and busy["spin"], busy)
        try:
            await page.wait_for_function("() => { const h=document.querySelector('#modalBox h3'); return h && h.textContent.indexOf('AI 자동 매칭') >= 0; }", timeout=12000)
        except Exception:
            pass
        modal_txt = await page.locator("#modalBox").inner_text()
        check("추가 등록 직후 AI 자동 매칭 모달", "AI 자동 매칭" in modal_txt, modal_txt[:60])
        await page.click("#modalBox [data-modal-close]")
        await page.wait_for_timeout(300)
        after = int((await page.locator("#tickListings").inner_text()).strip())
        check("추가 등록 직후 티커 통계 즉시 갱신", after == before + 1, f"{before} -> {after}")
        stat = int((await page.locator("#statListings").inner_text()).strip())
        check("추가 등록 직후 히어로 통계 즉시 갱신", stat == before + 1, f"stat={stat} before={before}")

        # 추가: 무조건 보장 문구 → 경고 배지
        await page.click("[data-open-listing='demand']")
        await page.wait_for_selector("#listingForm")
        await page.fill("#listingForm input[name='title']", "가격·납기·인증 무조건 보장 구매")
        await page.fill("#listingForm input[name='product']", "packaging box")
        await page.fill("#listingForm input[name='company_name']", "QA Buyer Co")
        await page.fill("#listingForm input[name='contact_name']", "QA Lee")
        await page.fill("#listingForm input[name='contact_email']", "buyer@example.com")
        await page.click("#listingForm button[type='submit']")
        try:
            await page.wait_for_function("() => { const h=document.querySelector('#modalBox h3'); return h && h.textContent.indexOf('AI 자동 매칭') >= 0; }", timeout=12000)
        except Exception:
            pass
        await page.click("#modalBox [data-modal-close]")
        await page.wait_for_timeout(300)
        badge = await page.locator("#demandList .warn-guarantee").count()
        check("추가 무조건 보장 경고 배지 표시", badge >= 1, badge)
        btxt = (await page.locator("#demandList .warn-guarantee").first.inner_text()).strip() if badge else ""
        check("추가 무조건 보장 경고 문구", "무조건 보장 불가" in btxt and "PPR" in btxt, btxt)

        # 모바일 390 검증 (VI 포함)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.select_option("#langSelect", "vi")
        await page.wait_for_timeout(200)
        m = await page.evaluate("""() => ({sw:document.documentElement.scrollWidth, iw:window.innerWidth, pillWS:getComputedStyle(document.querySelector('.pill')).whiteSpace})""")
        check("P2 VI 390px 가로 넘침 없음", m["sw"] <= m["iw"] + 1, m)
        check("P2 VI 배지 줄바꿈 허용", m["pillWS"] == "normal", m)
        # 로그인 버튼 VI
        got_vi = (await page.locator("#loginBtn").inner_text()).strip()
        check("P0-1 loginBtn [vi·390] = Đăng nhập", got_vi == "Đăng nhập", got_vi)

        await page.screenshot(path=os.path.join(OUT, "qa_p0_fix_local_390_vi.png"), full_page=False)
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.select_option("#langSelect", "ko")
        await page.wait_for_timeout(150)
        await page.screenshot(path=os.path.join(OUT, "qa_p0_fix_local_1440_ko.png"), full_page=False)

        R["console_errors"] = [e for e in R["console_errors"] if "favicon" not in e]
        R["page_errors"] = [e for e in R["page_errors"]]
        check("콘솔 오류 0", len(R["console_errors"]) == 0, R["console_errors"][:3])
        check("페이지 오류 0", len(R["page_errors"]) == 0, R["page_errors"][:3])

        await browser.close()

    ok = sum(1 for c in R["checks"] if c["ok"])
    R["passed"] = ok
    R["total"] = len(R["checks"])
    with open(os.path.join(ROOT, ".qa", "p0_fix_result.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print(f"\n== {ok}/{len(R['checks'])} PASS ==")
    for p in procs:
        p.terminate()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass
    sys.exit(0 if all(c["ok"] for c in R["checks"]) else 1)
