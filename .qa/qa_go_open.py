# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 🚀 로그인 한 번으로 내 회사 AI 무역 쇼룸 무료 오픈(Go!) 라이브 QA (2026-12-20).

  python3 .qa/qa_go_open.py

· 라이브 https://trade.aidodo.kr/ + https://api.aidodo.kr (서울 Lightsail) 실측.
· 비로그인 게이트(헤더·히어로·#go 섹션·로그인 이동) → QA 계정 통합회원 로그인 → ?go=1 복귀
  → 1.16억 DB 내 기업 검색·선택 → 역할 선택 → 0원 즉시 오픈(Go!) → 자동 매칭 결과 노출
  → 1클릭 공급 오퍼 등록(showroom_ref 연결) → MY 내 쇼룸 카드 확인.
· 1440×900 · 390×844: 가로 넘침 0, 콘솔/페이지 에러 0, 스크린샷:
    /workspace/downloads/trade-go-open-1440.png  ·  /workspace/downloads/trade-go-open-390.png
    /workspace/downloads/trade-go-open-gate-1440.png · /workspace/downloads/trade-go-open-gate-390.png
    /workspace/downloads/trade-go-open-panel-1440.png · /workspace/downloads/trade-go-open-panel-390.png
· QA 계정으로 만든 점검(showroom.is_test) 행의 참조(TS-…·TL-…)를 결과 JSON 에 남긴다 → 테스트 후 ?refs= 로 정밀 삭제.
"""
import os, sys, json, re
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
SITE = "https://trade.aidodo.kr"
OUT = "/workspace/downloads"
RESULT = "/workspace/work/trade-aidodo/.qa/go_open_result.json"

# QA 계정 자격증은 저장소 밖(작업 환경)에서만 읽는다 — 공개 저장소에 비밀번호를 남기지 않는다.
CREDS = os.environ.get("QA_CREDS_FILE", "/workspace/work/.scratch/opentest/trade_go_creds.json")
EMAIL = os.environ.get("QA_EMAIL", "")
PASS = os.environ.get("QA_PASS", "")
if (not EMAIL or not PASS) and os.path.exists(CREDS):
    _c = json.load(open(CREDS, encoding="utf-8"))
    EMAIL = EMAIL or _c.get("email", "")
    PASS = PASS or _c.get("pass", "")
if not EMAIL or not PASS:
    raise SystemExit("QA 계정 자격증이 없습니다 — QA_EMAIL/QA_PASS 환경변수 또는 QA_CREDS_FILE 필요")

R = {"checks": [], "fail": [], "console_errors": [], "page_errors": [], "refs": [], "data": {}}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:240]) if detail and not cond else ""))


def overflow(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")


def attach_err(pg, tag):
    pg.on("console", lambda m: R["console_errors"].append(f"{tag}: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: R["page_errors"].append(f"{tag}: PAGEERR {e}"))


def login(pg):
    pg.goto("https://cloud.aidodo.kr/account/?site=trade", wait_until="domcontentloaded", timeout=45000)
    pg.wait_for_timeout(2500)
    pg.fill("#loginEmail", EMAIL)
    pg.fill("#loginPassword", PASS)
    if pg.is_checked("#loginBoot"):
        pg.uncheck("#loginBoot")
    pg.click("#loginSubmit")
    pg.wait_for_timeout(4500)


def modal_text(pg):
    return pg.inner_text("#modalBox").replace("\n", " | ")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    # ── 1) 비로그인 게이트 (1440 · 390) ──────────────────────────────
    for w, h, tag in ((1440, 900, "1440"), (390, 844, "390")):
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page(); attach_err(pg, f"gate-{tag}")
        pg.goto(SITE + "/?lang=ko", wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_timeout(3500)
        r = {
            "overflow": overflow(pg),
            "goTop": pg.is_visible("#goOpenBtn"),
            "heroGo": pg.is_visible("#heroGoBtn"),
            "heroGoText": pg.inner_text("#heroGoBtn") if pg.is_visible("#heroGoBtn") else "",
            "goSec": pg.is_visible("#go") and "내 회사 AI 무역 쇼룸" in pg.inner_text("#go"),
            "loginLink": pg.evaluate("() => { const a = document.getElementById('goLoginLink'); return a ? a.getAttribute('href') : ''; }"),
            "loginBtn": pg.is_visible("#loginBtn"),
        }
        check(f"gate-{tag}: 가로 넘침 0px", r["overflow"] == 0, r["overflow"])
        check(f"gate-{tag}: 히어로 Go! CTA 노출(🚀 로그인 한 번으로 … 무료 오픈(Go!))", r["heroGo"] and "로그인 한 번으로" in r["heroGoText"] and "Go!" in r["heroGoText"], r["heroGoText"])
        check(f"gate-{tag}: #go 섹션 노출(내 회사 AI 무역 쇼룸)", r["goSec"], r["goSec"])
        check(f"gate-{tag}: 비로그인 → #go 로그인 링크가 통합회원 로그인(cloud.aidodo.kr/account/?site=trade&next=…go%3D1)", "cloud.aidodo.kr/account/?site=trade" in r["loginLink"] and "go%3D1" in r["loginLink"], r["loginLink"])
        if tag == "1440":
            check("gate-1440: 상단 헤더 '🚀 무료 오픈' 버튼 노출", r["goTop"], r["goTop"])
        else:
            # 모바일에서는 헤더 버튼을 숨기고(넘침 방지) 히어로·#go·☰ 서랍으로 노출한다.
            check("gate-390: 모바일 헤더 버튼은 숨김(넘침 방지) · 히어로 CTA 노출", (not r["goTop"]) and r["heroGo"], r["goTop"])
            pg.click("#railOpen"); pg.wait_for_timeout(500)
            check("gate-390: ☰ 서랍에 Go! 메뉴 노출", "내 회사 AI 무역 쇼룸" in pg.inner_text("#tradeRail"))
            pg.click(".rail-x"); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{OUT}/trade-go-open-gate-{tag}.png")
        # 비로그인 게이트: 히어로 Go! 클릭 → 통합회원 로그인 화면으로 이동
        pg.click("#heroGoBtn")
        try:
            pg.wait_for_url(re.compile(r"cloud\.aidodo\.kr/account"), timeout=12000)
            redirected = "cloud.aidodo.kr/account" in pg.url
        except Exception:
            redirected = "cloud.aidodo.kr/account" in pg.url
        check(f"gate-{tag}: 비로그인 Go! 클릭 → 통합회원 로그인으로 이동", redirected, pg.url[:160])
        R["data"][f"gate_{tag}"] = r
        ctx.close()

    # ── 2) 로그인 → ?go=1 복귀 → 기업 검색 → 무료 오픈(Go!) → 자동 매칭 ──
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page(); attach_err(pg, "login-1440")
    login(pg)
    pg.goto(SITE + "/?go=1&qa=1&lang=ko", wait_until="domcontentloaded", timeout=45000)
    pg.wait_for_timeout(4000)
    check("login-1440: ?go=1 복귀 시 Go! 모달 자동 오픈", pg.is_visible("#modalVeil"), pg.url)
    mt = modal_text(pg)
    R["data"]["modal_after_go1"] = mt[:400]
    check("login-1440: 모달 제목 '내 회사 AI 무역 쇼룸 무료 오픈(Go!)'", "내 회사 AI 무역 쇼룸 무료 오픈" in mt, mt[:200])
    # 이미 점검 쇼룸이 있으면 회사·역할 바꾸기로 검색 단계로 간다.
    if pg.locator('[data-action="go-reopen"]').count() > 0:
        prev = modal_text(pg)
        mref = re.search(r"TS-\d{8}-[A-Z0-9]{4}", prev)
        if mref:
            R["refs"].append(mref.group(0))
        pg.click('[data-action="go-reopen"]'); pg.wait_for_timeout(500)

    check("login-1440: 내 회사 검색 입력창(#goCompanyQ) 노출", pg.is_visible("#goCompanyQ"))
    check("login-1440: 로그인됨(헤더 로그인 숨김 · 내 MY 노출)", pg.is_visible("#myOpenBtn") and not pg.is_visible("#loginBtn"))
    pg.fill("#goCompanyQ", "화장품")
    pg.click('[data-action="go-search"]')
    pg.wait_for_selector(".go-result", timeout=20000)
    n_res = pg.locator(".go-result").count()
    check("login-1440: 1.16억 DB 내 기업 검색 결과 노출", n_res >= 1, f"count={n_res}")
    first_res = pg.locator(".go-result").first.inner_text().replace("\n", " | ")
    R["data"]["first_result"] = first_res[:300]
    pg.screenshot(path=f"{OUT}/trade-go-open-search-1440.png")

    pg.locator(".go-result").first.click()
    pg.wait_for_selector(".go-roles .go-role", timeout=8000)
    check("login-1440: 기업 선택 → 역할 선택 단계(제조사·수출 / 바이어·수입 / 둘 다)", pg.locator(".go-roles .go-role").count() == 3, pg.locator(".go-roles .go-role").count())
    cname = pg.input_value("#goContactName"); cmail = pg.input_value("#goContactEmail")
    check("login-1440: 담당자명·이메일이 통합회원 정보로 자동 채워짐", cmail.lower() == EMAIL.lower(), f"{cname} / {cmail}")
    pg.click('.go-role[data-role="both"]'); pg.wait_for_timeout(200)
    check("login-1440: 역할 '둘 다' 선택 상태", pg.locator('.go-role[data-role="both"].on').count() == 1)
    pg.screenshot(path=f"{OUT}/trade-go-open-role-1440.png")

    pg.click("#goSubmitBtn")
    # 0원 즉시 오픈 + 자동 매칭(1.16억 DB 검색) — 최대 45초
    pg.wait_for_function("() => document.getElementById('modalBox') && document.getElementById('modalBox').innerText.includes('AI 무역 쇼룸 열림')", timeout=45000)
    pg.wait_for_timeout(1200)
    res_text = modal_text(pg)
    R["data"]["showroom_modal"] = res_text[:1600]
    mref = re.search(r"TS-\d{8}-[A-Z0-9]{4}", res_text)
    sref = mref.group(0) if mref else ""
    check("login-1440: 0원 즉시 오픈 완료 — 쇼룸 번호(TS-…) 발급", bool(sref), res_text[:200])
    if sref:
        R["refs"].append(sref)
    check("login-1440: 쇼룸 '🤖 AI 협상 창구 열림' · '0원 무료 오픈' 배지", "AI 협상 창구 열림" in res_text and "0원 무료 오픈" in res_text, res_text[:300])
    check("login-1440: KYB 위조 없음 — 'KYB 확인 전' 안내 노출", "KYB 확인 전" in res_text)
    check("login-1440: 역할 '둘 다' → 양방향 자동 매칭(공급측·수요측) 노출", pg.locator('#modalBox .go-am-side[data-side="supply"]').count() >= 1 and pg.locator('#modalBox .go-am-side[data-side="demand"]').count() >= 1, f"supply={pg.locator('#modalBox .go-am-side[data-side=\"supply\"]').count()} demand={pg.locator('#modalBox .go-am-side[data-side=\"demand\"]').count()}")
    n_pool_cards = pg.locator("#modalBox .go-am-side .sr-card").count()
    check("login-1440: 자동 매칭 결과 카드 노출(장터 호가 또는 1억+ DB 후보)", n_pool_cards >= 1, f"cards={n_pool_cards}")
    n_mkt = pg.locator(".go-am-side > h5.am-h ~ .lcard").count()
    R["data"]["auto_match_cards"] = n_pool_cards
    check("login-1440: 모달 가로 넘침 0", pg.evaluate("() => { const m = document.getElementById('modalBox'); return m.scrollWidth - m.clientWidth; }") <= 1)
    pg.screenshot(path=f"{OUT}/trade-go-open-1440.png")
    pg.screenshot(path=f"{OUT}/trade-go-open-1440-full.png", full_page=True)

    # 모달 닫기 → #go 패널에 내 쇼룸 요약 노출
    pg.click("#modalBox [data-modal-close]"); pg.wait_for_timeout(600)
    check("login-1440: #go 패널에 내 쇼룸 요약 노출", pg.is_visible("#goShowroomBox") and (sref in pg.inner_text("#goShowroomBox")), "")
    check("login-1440: 문서 가로 넘침 0px", overflow(pg) == 0, overflow(pg))
    pg.screenshot(path=f"{OUT}/trade-go-open-panel-1440.png", full_page=False)

    # MY 모달 ① 입점·KYB·판크 탭에 내 쇼룸 카드
    pg.click("#myOpenBtn"); pg.wait_for_timeout(2500)
    mytxt = modal_text(pg)
    check("login-1440: MY ① 입점·KYB·판크 탭에 '내 AI 무역 쇼룸' 카드 노출", "내 AI 무역 쇼룸" in mytxt and (sref in mytxt or "자동 매칭" in mytxt), mytxt[:250])
    pg.click("#modalBox [data-modal-close]"); pg.wait_for_timeout(400)

    # 1클릭 공급 오퍼 등록(showroom_ref 연결) → 자동 매칭 모달
    pg.click('#goShowroomBox [data-action="go-offer"][data-kind="supply"]'); pg.wait_for_timeout(800)
    form_ok = pg.locator("#listingForm").count() == 1
    pref = {"company": pg.input_value('#listingForm [name="company_name"]') if form_ok else "", "email": pg.input_value('#listingForm [name="contact_email"]') if form_ok else "", "product": pg.input_value('#listingForm [name="product"]') if form_ok else "", "title": pg.input_value('#listingForm [name="title"]') if form_ok else ""}
    R["data"]["prefill"] = pref
    check("1click-1440: 쇼룸에서 공급 오퍼 1클릭 등록 → 회사 정보 자동 채움", form_ok and pref["email"].lower() == EMAIL.lower() and bool(pref["company"]) and bool(pref["product"]), pref)
    if form_ok:
        pg.click('#listingForm button[type="submit"]')
        try:
            pg.wait_for_function("() => document.getElementById('modalBox') && (document.getElementById('modalBox').innerText.includes('AI 자동 매칭') || document.getElementById('modalBox').innerText.includes('AI 자동 매칭 후보'))", timeout=30000)
        except Exception:
            pass
        pg.wait_for_timeout(1500)
        mt2 = modal_text(pg)
        tl = re.search(r"TL-\d{8}-[A-Z0-9]{4}", mt2)
        if tl:
            R["refs"].append(tl.group(0))
        R["data"]["listing_modal"] = mt2[:800]
        check("1click-1440: 공급 오퍼 등록 완료(TL-…) + AI 자동 매칭 후보 모달", bool(tl), mt2[:300])
        pg.screenshot(path=f"{OUT}/trade-go-open-listing-1440.png")
        # my-showroom 에 listing_refs 연결 확인(페이지 컨텍스트 fetch · 쿠키 포함)
        ms = pg.evaluate("""async () => {
            try { const r = await fetch('https://api.aidodo.kr/v1/trade/my-showroom', { credentials: 'include', headers: { 'Accept': 'application/json', 'X-Trade-Test': '1' } });
              return await r.json(); } catch (e) { return { error: String(e) }; } }""")
        lrefs = ((ms.get("showroom") or {}).get("listing_refs") or []) if isinstance(ms, dict) else []
        check("1click-1440: my-showroom listing_refs 에 등록 호가 연결", bool(tl) and tl.group(0) in lrefs, lrefs[:5])
        R["data"]["my_showroom_listing_refs"] = lrefs[:5]
        try:
            pg.click("#modalBox [data-modal-close]"); pg.wait_for_timeout(400)
        except Exception:
            pass
    R["data"]["console_errors_1440"] = R["console_errors"][:5]
    R["data"]["page_errors_1440"] = R["page_errors"][:5]
    check("login-1440: 콘솔/페이지 에러 0", len(R["console_errors"]) == 0 and len(R["page_errors"]) == 0, f"{R['console_errors'][:2]} {R['page_errors'][:2]}")
    ctx.close()

    # ── 3) 모바일 390: 로그인 → ?go=1 → 내 쇼룸 결과 모달 ─────────────
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); attach_err(pg, "login-390")
    login(pg)
    pg.goto(SITE + "/?go=1&qa=1&lang=ko", wait_until="domcontentloaded", timeout=45000)
    pg.wait_for_timeout(4500)
    mt390 = modal_text(pg)
    R["data"]["modal_390"] = mt390[:800]
    check("login-390: ?go=1 → 내 쇼룸 결과 모달(또는 검색 단계) 노출", pg.is_visible("#modalVeil"), pg.url)
    check("login-390: 내 AI 무역 쇼룸 결과(🎉 AI 무역 쇼룸 열림 + 쇼룸 번호 TS-…) 노출", "AI 무역 쇼룸 열림" in mt390 and bool(re.search(r"TS-\d{8}-[A-Z0-9]{4}", mt390)), mt390[:250])
    mw = pg.evaluate("() => { const m = document.getElementById('modalBox'); const r = m.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), m.scrollWidth - m.clientWidth]; }")
    check("login-390: 모달 폭 ≤ 390 · 내부 넘침 0", mw[0] >= 0 and mw[1] <= 390 and mw[3] <= 1, mw)
    check("login-390: 모달 결과 내 자동 매칭 카드 노출", pg.locator(".go-am-side .sr-card").count() >= 1, pg.locator(".go-am-side .sr-card").count())
    pg.screenshot(path=f"{OUT}/trade-go-open-390.png")
    pg.evaluate("() => { const m = document.getElementById('modalBox'); if (m) m.scrollTop = 0; }")
    pg.screenshot(path=f"{OUT}/trade-go-open-390-top.png")
    pg.click("#modalBox [data-modal-close]"); pg.wait_for_timeout(600)
    check("login-390: 문서 가로 넘침 0px", overflow(pg) == 0, overflow(pg))
    pg.screenshot(path=f"{OUT}/trade-go-open-panel-390.png")
    # 390에서 1클릭 오퍼 등록 버튼 (쇼룸 열린 상태)
    if pg.locator('#goShowroomBox [data-action="go-offer"]').count() > 0:
        pg.click('#goShowroomBox [data-action="go-offer"][data-kind="demand"]'); pg.wait_for_timeout(800)
        check("login-390: 1클릭 구매 요청 등록 모달 열림 · 가로 넘침 0", pg.locator("#listingForm").count() == 1 and overflow(pg) == 0, overflow(pg))
        pg.screenshot(path=f"{OUT}/trade-go-open-offer-390.png")
        pg.click("#modalBox [data-modal-close]"); pg.wait_for_timeout(300)
    check("login-390: 콘솔/페이지 에러 0", len(R["console_errors"]) == 0 and len(R["page_errors"]) == 0, f"{R['console_errors'][:2]} {R['page_errors'][:2]}")
    ctx.close()

    # ── 4) 5개국어 스모크(비로그인): 신규 Go! 문자열 번역 + 넘침 0 ──────
    expect = {"en": "Open your company's AI trade showroom", "ja": "自社のAI貿易ショールーム", "vi": "showroom thương mại AI", "zh": "本公司AI贸易展厅"}
    for lang, needle in expect.items():
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        pg = ctx.new_page()
        pg.goto(SITE + f"/?lang={lang}", wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_timeout(2500)
        hero = pg.inner_text("#heroGoBtn") if pg.is_visible("#heroGoBtn") else ""
        sect = pg.inner_text("#go") if pg.is_visible("#go") else ""
        check(f"lang-{lang}: Go! CTA·#go 섹션 번역 노출", needle.lower() in (hero + " " + sect).lower(), hero[:120])
        check(f"lang-{lang}: 390 가로 넘침 0px", overflow(pg) == 0, overflow(pg))
        ctx.close()

    b.close()

R["ok"] = len(R["fail"]) == 0
os.makedirs(os.path.dirname(RESULT), exist_ok=True)
with open(RESULT, "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
print("\n=== SUMMARY ===")
print("checks:", len(R["checks"]), "fail:", len(R["fail"]), "refs:", R["refs"])
print("RESULT:", RESULT)
sys.exit(0 if R["ok"] else 1)
