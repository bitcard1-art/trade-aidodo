# -*- coding: utf-8 -*-
"""trade.aidodo.kr v2 (2026-12-19) — MY · AI 상담 · ☰ 메뉴 · 외국인 본부 · 1억+ · 이용방법 4단계 · PWA 검증.

  python3 .qa/qa_trade_v2.py

· 로컬 정적 서버(127.0.0.1:8139)에서 index.html 을 띄우고 API 응답은 고정(mock).
· 1440×900 · 390×844 · 360×780, 5개국어(KO/EN/JA/VI/ZH), 글자 확대 없음 수준의 기본 넘침 검사(글자 확대는 qa_mobile_overflow.py 담당)
· ☰ PC·모바일 공통 노출 / 드로어 항목 / 첫 화면 단순화(검색·호가창 바로 노출 + 이용방법 4단계) / 절대 접힘 가이드
· 외국인 담당 본부 4명 / 우측 하단 AI 상담 위젯 → cs.aidodo.kr / MY 모달(로그인 전 안내 · 로그인 후 5탭 · PPR)
· PWA(manifest.webmanifest · sw.js · 아이콘 · apple-touch-icon) / 1억+ 표기 통일(원천명은 하단 고지·약관만) / 콘솔·페이지 에러 0
"""
import os, sys, json, re, asyncio, functools, http.server, socketserver, threading

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

ROOT = "/workspace/work/trade-aidodo"
OUT = "/workspace/downloads"
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8139
os.makedirs(OUT, exist_ok=True)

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


MASK = "q****@example.com"
LISTINGS = [
    {"ref": "TL-QA0001", "kind": "supply", "title": "K-뷰티 세럼 30ml OEM 공급", "product": "스킨케어 세럼",
     "fob_unit_price": 4.2, "currency": "USD", "incoterms": "FOB", "moq_qty": 1000, "lead_time_days": 21,
     "status": "in_negotiation", "kyb_verified": True, "panc_verified": True, "contact_masked": MASK,
     "company": {"name": "QA K-Beauty Co.", "country": "KR", "trust": {"key": "ai_negotiable", "ko": "AI 협상 가능", "en": "AI-negotiable"}}},
    {"ref": "TL-QA0002", "kind": "demand", "title": "베트남 바이어 화장품 구매 요청", "product": "화장품",
     "fob_unit_price": 3.0, "currency": "USD", "incoterms": "FOB", "moq_qty": 500, "lead_time_days": 14,
     "status": "open", "kyb_verified": False, "panc_verified": False, "contact_masked": "n****@vietmail.vn",
     "company": {"name": "Viet Beauty Import", "country": "VN", "trust": {"key": "unverified_invite", "ko": "미인증(초대 대상)", "en": "Unverified (invitable)"}}},
]
NEGS = [
    {"ref": "TN-QA0001", "stage": "terms_agreed", "round": 2, "version": 2,
     "terms": {"unit_price": 3.8, "currency": "USD", "incoterms": "FOB", "moq_qty": 1000, "lead_time_days": 21,
               "payment_method": "T/T", "payment_schedule": {"deposit_pct": 30, "mid_pct": 40, "balance_pct": 30},
               "inspection": "SGS pre-shipment"},
     "ppr": {"supplier": None, "buyer": None}, "supply": LISTINGS[0], "demand": LISTINGS[1]},
]
LIQUIDITY = {"ok": True, "active_market": {"registered_listings": 0, "supply_offers": 0, "buy_requests": 0,
                                          "ai_negotiable_listed_companies": 0, "negotiations_open": 0, "deals_confirmed": 0},
             "invitable_pool": {"total": 82444567}}
SPONSORS = {"ok": True, "items": []}
STANDARDS = {"ok": True, "standards": [{"title": "x"}] * 5}


def make_routes(state):
    """API 응답 고정 — 로컬 파일 서버에서 실행하므로 라우트 가로채기로 응답한다."""
    pages = {}

    async def handler(route):
        url = route.request.url
        req = route.request
        origin_hdr = {"Access-Control-Allow-Origin": req.headers.get("origin", "*"),
                      "Access-Control-Allow-Credentials": "true", "Content-Type": "application/json"}

        def fulfill(body, status=200):
            return route.fulfill(status=status, headers=origin_hdr, body=json.dumps(body))

        if "/v1/account/session" in url:
            if state.get("logged"):
                return await fulfill({"authenticated": True, "user": {"name": "김대표", "email": "qa-trade@example.com", "role": "supplier", "roles": ["supplier"]}})
            return await fulfill({"authenticated": False})
        if "/v1/trade/listings" in url and "/v1/trade/listings/" not in url:
            if req.method == "POST":
                return await fulfill({"ok": True, "item": {"ref": "TL-QA0003", "kind": "supply", "title": "QA 새 오퍼", "product": "마스크", "status": "open", "contact_masked": MASK,
                                                           "company": {"name": "QA", "trust": {"key": "unverified_invite", "ko": "미인증(초대 대상)", "en": "Unverified"}}},
                                      "policy_token": "qa-policy-token-123"}, 201)
            return await fulfill({"ok": True, "count": len(LISTINGS), "total": len(LISTINGS), "items": LISTINGS,
                                  "pool": {"total": 82444567}})
        if "/v1/trade/negotiations" in url and req.method == "GET":
            return await fulfill({"ok": True, "count": len(NEGS), "total": len(NEGS), "items": NEGS})
        if "/v1/trade/negotiations/" in url and url.endswith("/ppr"):
            return await fulfill({"ok": True, "item": {"ref": "TN-QA0001", "stage": "pending_ppr"}})
        if "/v1/trade/negotiations/" in url and url.endswith("/correct"):
            return await fulfill({"ok": True})
        if "/v1/trade/negotiations/" in url and url.endswith("/cancel"):
            return await fulfill({"ok": True})
        if "/v1/trade/negotiations/" in url and url.endswith("/trace"):
            return await fulfill({"ok": True, "ref": "TN-QA0001", "introduction_record": {"ref": "IR-QA1"}, "agreement_log": None,
                                  "fee_claim_basis": "소개 기록 + 합의 기록", "trace": [{"event": "ppr_recorded"}]})
        if "/v1/trade/liquidity" in url:
            return await fulfill(LIQUIDITY)
        if "/v1/trade/sponsors" in url:
            return await fulfill(SPONSORS)
        if "/v1/trade/standards" in url:
            return await fulfill(STANDARDS)
        if "/v1/trade/companies" in url:
            return await fulfill({"ok": True, "count": 0, "items": []})
        if "/v1/trade/market/health" in url:
            return await fulfill({"ok": True, "counts": {"listings": 0, "negotiations": 0}})
        if "/v1/edu/status" in url:
            return await fulfill({"ok": True})
        return await route.continue_()

    return handler


async def main():
    httpd = serve()
    state = {"logged": False}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True,
                                           args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
        page = await ctx.new_page()
        page.on("console", lambda m: R["console_errors"].append(m.text[:200]) if m.type == "error" else None)
        page.on("pageerror", lambda e: R["page_errors"].append(str(e)[:200]))
        await page.route("https://api.aidodo.kr/**", make_routes(state))
        # 서비스 워커가 이전 캐시를 물고 오지 않도록 (로컬 검증)
        await ctx.add_init_script("try { localStorage.clear(); } catch(e) {}")
        await page.goto(f"http://127.0.0.1:{PORT}/index.html?api=https://api.aidodo.kr", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        # ── 1) 1440 첫 화면·구조 ─────────────────────────────
        info = await page.evaluate("""() => ({
          iw: innerWidth, sw: document.documentElement.scrollWidth,
          order: Array.from(document.querySelectorAll('main > section')).map(s => s.id || (s.classList.contains('hero') ? 'hero' : s.className)),
          howto: document.querySelectorAll('#howto .howto-step').length,
          team: Array.from(document.querySelectorAll('#team .team-card h3')).map(x => x.textContent.trim()),
          toggle: getComputedStyle(document.querySelector('.rail-toggle')).display,
          guideOpen: document.getElementById('guideFold').open,
          tickPool: document.getElementById('tickPool').textContent,
          statPool: document.getElementById('statPool').textContent,
          tabComp: document.querySelector('[data-search-tab="companies"]').textContent,
          h1: document.querySelector('h1').textContent.trim(),
          fab: getComputedStyle(document.getElementById('aiFab')).position,
          fabText: document.getElementById('aiFab').innerText.trim(),
          suite: !!document.getElementById('suite'),
          ledger: document.querySelectorAll('main a.linkcard').length
        })""")
        check("1440 가로 넘침 0", info["sw"] <= info["iw"], info["sw"])
        check("첫 화면 — 히어로 검색 → 이용방법 4단계 → 호가창(시장) 순서", info["order"][:3] == ["hero", "howto", "market"], info["order"])
        check("이용방법 4단계 카드", info["howto"] == 4, info["howto"])
        check("외국인 담당 본부 4명", info["team"] == ["Marcus Vance", "Elena Rostova", "Kenji Takahashi", "Minh Nguyen"], info["team"])
        check("PC ☰ 버튼 표시", info["toggle"] != "none", info["toggle"])
        check("긴 가이드(#guide)는 기본 접힘", info["guideOpen"] is False)
        check("DB 1억+ 표기(티커·KPI·검색탭)", info["tickPool"] == "1억+" and info["statPool"] == "1억+" and "1억+" in info["tabComp"],
              [info["tickPool"], info["statPool"], info["tabComp"]])
        check("종합선물세트(#suite) 보류 반영", info["suite"] is False)
        check("우측 하단 플로팅 AI 상담 버튼(fixed)", info["fab"] == "fixed" and "AI 상담" in info["fabText"], info)
        await page.screenshot(path=os.path.join(OUT, "trade-v2-1440-top.png"))

        # 축소 첫 화면에서 호가창이 첫 스크린 안에 들어오는지
        hero_box = await page.evaluate("""() => { const m = document.getElementById('market').getBoundingClientRect(); return {top: Math.round(m.top + window.scrollY), vh: innerHeight}; }""")
        check("첫 스크린 — 호가창(#market) 시작 위치 ≤ 1200px", hero_box["top"] <= 1200, hero_box)

        # ── 2) ☰ 드로어 (PC) ────────────────────────────────
        await page.click("#railOpen")
        await page.wait_for_timeout(350)
        rail = await page.evaluate("""() => {
          const r = document.getElementById('tradeRail');
          const txt = r.innerText;
          return { open: r.classList.contains('open'),
            has: ['장터 호가창','AI 협상·체결판','이용방법 4단계','내 판크 만들기','마이페이지 (MY)','담당 본부 (외국인)','AI 상담','AIDODO 패밀리'].filter(k => txt.includes(k)),
            panc: !!r.querySelector('a[href="https://panc.krsys.net/"]'),
            my: !!r.querySelector('#railMy[data-my-open]'),
            suite: txt.includes('종합선물세트') };
        }""")
        check("PC ☰ 드로어 열림·항목 8종 정리", rail["open"] and len(rail["has"]) == 8 and rail["panc"] and rail["my"] and not rail["suite"], rail)
        await page.screenshot(path=os.path.join(OUT, "trade-v2-1440-drawer.png"))
        await page.click(".rail-x")
        await page.wait_for_timeout(250)

        # ── 3) 접힘 가이드 펼치기 ────────────────────────────
        await page.evaluate("document.getElementById('guideFold').open = true")
        gd = await page.evaluate("""() => ({ onboard: document.getElementById('onboard').innerText.length, std: document.getElementById('standards').innerText.length })""")
        check("가이드 펼치면 온보딩·5대 기준 표시", gd["onboard"] > 100 and gd["std"] > 200, gd)
        await page.evaluate("document.getElementById('guideFold').open = false")

        # ── 4) AI 상담 위젯 ─────────────────────────────────
        await page.click("#aiFab")
        await page.wait_for_timeout(250)
        ai = await page.evaluate("""() => { const p = document.getElementById('aiPanel'); const a = document.getElementById('consultCsLink');
          return { open: !p.classList.contains('hidden'), href: a.href, txt: p.innerText.slice(0, 600) }; }""")
        check("AI 상담 패널 열림 → cs.aidodo.kr 연결", ai["open"] and "cs.aidodo.kr" in ai["href"] and "연결" in ai["txt"], ai)
        await page.screenshot(path=os.path.join(OUT, "trade-v2-1440-consult.png"))
        await page.click("#aiPanelX")

        # ── 5) MY — 로그인 전: 비로그인 시 통합 계정(SSO) 로그인으로 바로 이동 ──
        async def _sso_stub(route):
            await route.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html><body>SSO login stub</body></html>")
        await page.route("https://cloud.aidodo.kr/**", _sso_stub)
        await page.click("#railOpen")
        await page.wait_for_timeout(250)
        await page.click("#railMy")
        await page.wait_for_timeout(800)
        cur = page.url
        check("MY(로그인 전) — 통합 계정 로그인으로 바로 이동(site=trade&next=my=1)", "cloud.aidodo.kr/account/?site=trade" in cur and "next=" in cur, cur)
        await page.unroute("https://cloud.aidodo.kr/**")
        await page.goto(f"http://127.0.0.1:{PORT}/index.html?api=https://api.aidodo.kr", wait_until="domcontentloaded")
        await page.wait_for_timeout(900)

        # ── 6) MY — 로그인 후 ───────────────────────────────
        state["logged"] = True
        await page.goto(f"http://127.0.0.1:{PORT}/index.html?api=https://api.aidodo.kr&my=1", wait_until="domcontentloaded")
        await page.wait_for_timeout(1600)
        await page.evaluate("document.getElementById('myOpenBtn').classList.remove('hidden')")
        my1 = await page.evaluate("""() => { const b = document.getElementById('modalBox'); return { open: !document.getElementById('modalVeil').classList.contains('hidden'), txt: b.innerText.slice(0, 400), tabs: b.querySelectorAll('[data-mytab]').length }; }""")
        check("MY(로그인 후, ?my=1) — 5탭 모달 열림", my1["open"] and my1["tabs"] == 5, my1)
        check("MY — 입점·KYB·판크 배지", "KYB 인증 완료" in my1["txt"] and "판크" in my1["txt"], my1["txt"][:200])
        await page.locator("[data-mytab='listings']").click()
        await page.wait_for_timeout(300)
        lst = await page.locator("#modalBox").inner_text()
        check("MY — 내 호가 관리(목록 + 등록 버튼)", "TL-QA0001" in lst and "공급 오퍼(ASK) 등록" in lst, lst[:200])
        await page.locator("[data-mytab='neg']").click()
        await page.wait_for_timeout(300)
        neg = await page.locator("#modalBox").inner_text()
        check("MY — AI 협상·PPR 최종 승인함", "TN-QA0001" in neg and "PPR 최종 승인" in neg and "정정" in neg and "협상 취소" in neg, neg[:200])
        await page.locator("#modalBox [data-myact='ppr-approve']").first.click() if await page.locator("#modalBox [data-myact='ppr-approve']").count() else None
        await page.wait_for_timeout(200)
        await page.locator("[data-mytab='policy']").click()
        await page.wait_for_timeout(200)
        pol = await page.locator("#modalBox").inner_text()
        check("MY — 비공개 정책 한도 5필드", all(k in pol for k in ["최소 단가", "최대 예산", "최소 MOQ", "최대 납기", "최대 선금"]), pol[:200])
        await page.locator("[data-mytab='pay']").click()
        await page.wait_for_timeout(200)
        pay = await page.locator("#modalBox").inner_text()
        check("MY — 결제 조건·수수료(비수탁)", "비수탁" in pay and "2~3%" in pay and "T/T" in pay, pay[:200])
        await page.screenshot(path=os.path.join(OUT, "trade-v2-my.png"))
        await page.keyboard.press("Escape")

        # ── 7) 5개국어 ──────────────────────────────────────
        H1 = {"ko": "AIDODO 글로벌 AI 무역장터", "en": "AIDODO Global AI Trade Market", "ja": "AIDODO グローバルAI貿易マーケット",
              "vi": "AIDODO Chợ thương mại AI toàn cầu", "zh": "AIDODO 全球AI贸易市场"}
        for lang in ["ko", "en", "ja", "vi", "zh"]:
            await page.select_option("#langSelect", lang)
            await page.wait_for_timeout(350)
            d = await page.evaluate("""() => ({
              h1: document.querySelector('h1').textContent.trim(), iw: innerWidth, sw: document.documentElement.scrollWidth,
              howto: document.querySelectorAll('#howto .howto-step').length,
              team: document.querySelectorAll('#team .team-card').length,
              pool: document.getElementById('tickPool').textContent,
              cand: document.getElementById('tickPool').closest('.tick').innerText
            })""")
            check(f"5개국어 {lang} — h1·4단계·본부 4명·1억+ 넘침 0",
                  d["h1"] == H1[lang] and d["howto"] == 4 and d["team"] == 4 and d["sw"] <= d["iw"] and (("1억" in d["cand"]) or ("100M" in d["cand"]) or ("1億" in d["cand"]) or ("1亿" in d["cand"]) or ("100 triệu" in d["cand"])),
                  d)
            if lang in ("en", "vi"):
                await page.screenshot(path=os.path.join(OUT, f"trade-v2-1440-{lang}.png"))
        await page.select_option("#langSelect", "ko")
        await page.wait_for_timeout(250)
        await ctx.close()

        # ── 8) 모바일 390·360 ───────────────────────────────
        for w, h, tag in [(390, 844, "390"), (360, 780, "360")]:
            mctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, locale="ko-KR")
            mp = await mctx.new_page()
            mp.on("console", lambda m: R["console_errors"].append(m.text[:200]) if m.type == "error" else None)
            mp.on("pageerror", lambda e: R["page_errors"].append(str(e)[:200]))
            await mp.route("https://api.aidodo.kr/**", make_routes(state))
            await mp.goto(f"http://127.0.0.1:{PORT}/index.html?api=https://api.aidodo.kr", wait_until="domcontentloaded")
            await mp.wait_for_timeout(1400)
            m = await mp.evaluate("""() => ({ iw: innerWidth, sw: document.documentElement.scrollWidth, toggle: getComputedStyle(document.querySelector('.rail-toggle')).display,
                fab: document.getElementById('aiFab').getBoundingClientRect(), vw: innerWidth, vh: innerHeight })""")
            check(f"모바일 {tag} — 가로 넘침 0 · ☰ 표시 · AI 상담 우하단 고정", m["sw"] <= m["iw"] and m["toggle"] != "none" and m["fab"]["right"] <= m["vw"] and m["fab"]["bottom"] <= m["vh"] and m["fab"]["left"] >= 0, m)
            await mp.click("#railOpen")
            await mp.wait_for_timeout(300)
            rt = await mp.locator("#tradeRail").inner_text()
            check(f"모바일 {tag} — ☰ 드로어 항목", all(k in rt for k in ["장터 호가창", "이용방법 4단계", "내 판크 만들기", "마이페이지 (MY)", "담당 본부 (외국인)", "AI 상담"]))
            await mp.screenshot(path=os.path.join(OUT, f"trade-v2-{tag}-drawer.png"))
            await mp.click(".rail-x")
            await mp.wait_for_timeout(200)
            sw2 = await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check(f"모바일 {tag} — 드로어 닫은 뒤 넘침 0", sw2 <= 0, sw2)
            await mp.screenshot(path=os.path.join(OUT, f"trade-v2-{tag}.png"), full_page=False)
            await mctx.close()

        # ── 9) PWA ──────────────────────────────────────────
        ctx2 = await browser.new_context(viewport={"width": 1440, "height": 900})
        p2 = await ctx2.new_page()
        await p2.route("https://api.aidodo.kr/**", make_routes(state))
        await p2.goto(f"http://127.0.0.1:{PORT}/index.html?api=https://api.aidodo.kr", wait_until="domcontentloaded")
        await p2.wait_for_timeout(800)
        pwa = await p2.evaluate("""async () => {
          const man = document.querySelector('link[rel="manifest"]');
          const r = man ? await fetch(man.href) : null;
          const m = r && r.ok ? await r.json() : null;
          const sw = await fetch('/sw.js');
          const ico = await fetch('/assets/icon-192.png');
          const ico5 = await fetch('/assets/icon-512.png');
          const apple = await fetch('/assets/apple-touch-icon.png');
          const reg = 'serviceWorker' in navigator ? await navigator.serviceWorker.getRegistration() : null;
          return { manifest: !!man, ok: !!(r && r.ok), name: m && m.name, display: m && m.display, icons: m && (m.icons || []).length,
            sw: sw.status, ico: ico.status, ico5: ico5.status, apple: apple.status, reg: !!reg,
            meta: !!document.querySelector('meta[name="apple-mobile-web-app-capable"]'), theme: !!document.querySelector('meta[name="theme-color"]') };
        }""")
        check("PWA — manifest 링크·name·standalone·아이콘", pwa["manifest"] and pwa["ok"] and pwa["name"] == "AIDODO Trade" and pwa["display"] == "standalone" and pwa["icons"] >= 3, pwa)
        check("PWA — sw.js·아이콘 응답 200", pwa["sw"] == 200 and pwa["ico"] == 200 and pwa["ico5"] == 200 and pwa["apple"] == 200, pwa)
        await p2.evaluate("() => { const b = document.getElementById('installPwaBtn'); if (b) b.click(); }")
        await p2.wait_for_timeout(300)
        await ctx2.close()
        await browser.close()
    httpd.shutdown()

    check("콘솔 에러 0", len(R["console_errors"]) == 0, R["console_errors"][:3])
    check("페이지 에러 0", len(R["page_errors"]) == 0, R["page_errors"][:3])
    R["ok"] = len(R["fail"]) == 0
    out = os.path.join(ROOT, ".qa", "trade_v2_result.json")
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(("ALL_OK" if R["ok"] else "HAS_FAIL") + f" · {len(R['checks'])} checks · {out}")


if __name__ == "__main__":
    asyncio.run(main())
