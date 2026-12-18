# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 거래소형 호가창 UI 라이브 검증.

  python3 .qa/qa_live_exchange.py                     # https://trade.aidodo.kr/ 라이브
  python3 .qa/qa_live_exchange.py --web http://127.0.0.1:8099 --api http://127.0.0.1:10090 --api-param

· PC 1440×900 · 모바일 390×844 · 5개국어(KO/EN/JA/VI/ZH) 전환 · 가로 넘침 0 · 콘솔/페이지/HTTP 에러 0
· 라이브 기본 상태(0건) 스크린샷 downloads/trade-exchange-1440.png · trade-exchange-390.png
· ?qa=1 (X-Trade-Test:1, is_test:true)로 공급 2 + 구매 2 + AI 협상 1 생성 → 채워진 호가창·체결판
  스크린샷 downloads/trade-exchange-orderbook-qa.png → DELETE /v1/admin/trade/test 로 전부 삭제 → 0건 원복 확인
"""
import os, sys, json, time, argparse, urllib.request, urllib.error

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"

ap = argparse.ArgumentParser()
ap.add_argument("--web", default="https://trade.aidodo.kr")
ap.add_argument("--api", default="https://api.aidodo.kr")
ap.add_argument("--api-param", action="store_true", help="?api=<api> 쿼리로 API 주소 지정(로컬 검증용)")
ap.add_argument("--admin-key", default=os.environ.get("PLATFORM_ADMIN_KEY", ""))
ap.add_argument("--out", default="/workspace/downloads")
args = ap.parse_args()

WEB = args.web.rstrip("/")
API = args.api.rstrip("/")
OUT = args.out
os.makedirs(OUT, exist_ok=True)

R = {"web": WEB, "api": API, "checks": [], "console_errors": [], "page_errors": [], "http_errors": [],
     "failed_requests": [], "shots": [], "e2e": {}, "cleanup": {}, "baseline": {}}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:300]) if detail and not cond else ""))


def http_json(url, method="GET", body=None, headers=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def page_url(qa=False, lang="ko"):
    q = []
    if args.api_param:
        q.append("api=" + API)
    if qa:
        q.append("qa=1")
    q.append("lang=" + lang)
    return WEB + "/?" + "&".join(q)


async def section_shot(page, selector, path):
    """요소 스크린샷 — sticky 헤더가 섹션 상단을 가리지 않도록 캡처 동안만 static 처리."""
    h = await page.add_style_tag(content=".site-header{position:static !important}")
    await page.locator(selector).screenshot(path=path)
    await h.evaluate("e => e.remove()")


def wire(page, tag):
    page.on("pageerror", lambda e: R["page_errors"].append(tag + ":" + str(e)[:300]))
    page.on("console", lambda m: R["console_errors"].append(tag + ":" + m.text[:300]) if m.type == "error" else None)
    page.on("requestfailed", lambda r: R["failed_requests"].append(tag + ":" + r.url[:200] + " :: " + str(r.failure)))
    page.on("response", lambda r: R["http_errors"].append(tag + ":" + str(r.status) + " " + r.url[:200]) if r.status >= 400 else None)


H1 = {"ko": "AIDODO 글로벌 AI 무역장터", "en": "AIDODO Global AI Trade Market", "ja": "AIDODO グローバルAI貿易マーケット",
      "vi": "AIDODO Chợ thương mại AI toàn cầu", "zh": "AIDODO 全球AI贸易市场"}
TICK_CONFIRMED = {"ko": "확정 성사", "en": "Deals confirmed", "ja": "成約確定", "vi": "Đã chốt thành công", "zh": "确认成交"}
TICK_FEE = {"ko": "성사 시 FOB 2~3% · 비수탁", "en": "FOB 2–3% on closing · non-custodial", "ja": "成約時FOB 2〜3% · 非預託",
            "vi": "FOB 2–3% khi chốt · không giữ tiền", "zh": "成交时FOB 2~3% · 非托管"}
EMPTY_ASK = {"ko": "등록된 공급 오퍼(ASK)가 없습니다", "en": "No supply offers (ASK) yet"}


async def run():
    # ── 0) baseline (live) ───────────────────────────────────────
    st, health = http_json(API + "/v1/trade/market/health")
    base_counts = (health.get("counts") or {})
    R["baseline"]["counts"] = base_counts
    st, liq0 = http_json(API + "/v1/trade/liquidity")
    am0 = (liq0.get("active_market") or {})
    R["baseline"]["active_market"] = am0
    R["baseline"]["invitable_pool"] = (liq0.get("invitable_pool") or {}).get("total")
    print("baseline active_market:", am0, "pool:", R["baseline"]["invitable_pool"])

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

        # ── 1) PC 1440×900 기본(라이브) 상태 ─────────────────────
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
        page = await ctx.new_page()
        wire(page, "pc")
        resp = await page.goto(page_url(False, "ko"), wait_until="domcontentloaded")
        check("라이브 첫 응답 200", bool(resp and resp.status == 200), resp.status if resp else None)
        await page.wait_for_selector("#mktTicker", timeout=20000)
        await page.wait_for_function("(n) => document.getElementById('tickListings') && document.getElementById('tickListings').textContent === String(n)", arg=int(am0.get("registered_listings") or 0), timeout=20000)
        await page.wait_for_timeout(800)

        tk = await page.evaluate("""(() => {
          const ids = ['tickListings','tickNegotiations','tickConfirmed','tickVerified','tickPool'];
          const o = {}; ids.forEach(i => { const e = document.getElementById(i); o[i] = e ? e.textContent : null; });
          const t = document.getElementById('mktTicker');
          o.visible = !!t && t.getBoundingClientRect().height > 0;
          o.ticks = document.querySelectorAll('#mktTicker .tick').length;
          o.text = t ? t.innerText : '';
          return o;
        })()""")
        fmt = lambda v: format(int(v or 0), ",")
        check("상단 마켓 티커 스트립 — 실측 6항목",
              tk["visible"] and tk["ticks"] == 6 and tk["tickPool"] == fmt(R["baseline"]["invitable_pool"] or 0)
              and tk["tickListings"] == fmt(am0.get("registered_listings")) and tk["tickNegotiations"] == fmt(am0.get("negotiations_open"))
              and tk["tickConfirmed"] == fmt(am0.get("deals_confirmed")) and tk["tickVerified"] == fmt(am0.get("ai_negotiable_listed_companies"))
              and ("FOB 2~3%" in tk["text"]) and ("비수탁" in tk["text"]), tk)
        hero_cols = await page.evaluate("getComputedStyle(document.querySelector('.hero-stats')).gridTemplateColumns.split(' ').length")
        check("히어로 KPI 5열 균일 그리드 (1440)", hero_cols == 5, hero_cols)
        # 기본 라이브 0건 → 가짜 호가 없이 빈 상태 + 등록 CTA
        check("라이브 0건 — 가짜 호가 0행", await page.locator("#supplyList .ob-row").count() == 0 and await page.locator("#demandList .ob-row").count() == 0)
        check("라이브 0건 — ASK 빈 상태 + [공급 오퍼(ASK) 등록] CTA",
              await page.locator("#supplyList .ex-empty").count() == 1 and await page.locator('#supplyList [data-open-listing="supply"]').count() == 1
              and "공급 오퍼(ASK) 등록" in await page.inner_text("#supplyList"))
        check("라이브 0건 — BID 빈 상태 + [구매 요청(BID) 등록] CTA",
              await page.locator("#demandList .ex-empty").count() == 1 and await page.locator('#demandList [data-open-listing="demand"]').count() == 1
              and "구매 요청(BID) 등록" in await page.inner_text("#demandList"))
        check("협상·체결판 빈 상태(가짜 체결 0건)", await page.locator("#negList .ex-empty").count() == 1 and await page.locator("#negList .feed-row").count() == 0)
        check("호가창 ASK·BID 대칭 컬럼", await page.locator("#market .ex-book .ob-col").count() == 2 and await page.locator(".ob-ask .ob-side.ask").count() == 1 and await page.locator(".ob-bid .ob-side.bid").count() == 1)
        check("데스크톱 1440 가로 넘침 0", await page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)

        # 5개국어 전환
        langs = {}
        for lang in ["ko", "en", "ja", "vi", "zh"]:
            await page.select_option("#langSelect", lang)
            await page.wait_for_timeout(350)
            h1 = (await page.inner_text("h1")).strip()
            hl = await page.evaluate("document.documentElement.lang")
            label_conf = await page.evaluate("document.querySelector('em[data-i18n=\"tickConfirmed\"]') ? document.querySelector('em[data-i18n=\"tickConfirmed\"]').textContent : ''")
            label_fee = await page.evaluate("document.querySelector('[data-i18n=\"tickFee\"]') ? document.querySelector('[data-i18n=\"tickFee\"]').textContent : ''")
            over = await page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            langs[lang] = {"h1": h1, "html_lang": hl, "tickConfirmed": label_conf, "overflow": over}
            check("5개국어 전환 " + lang + " — h1·html lang·티커 라벨·넘침 0",
                  h1 == H1[lang] and hl == lang and label_conf == TICK_CONFIRMED[lang] and label_fee == TICK_FEE[lang] and over <= 0,
                  langs[lang])
        R["e2e"]["langs"] = langs
        await page.select_option("#langSelect", "ko")
        await page.wait_for_timeout(300)

        # 기본 상태 스크린샷 (라이브)
        p1440 = os.path.join(OUT, "trade-exchange-1440.png")
        await page.screenshot(path=p1440, full_page=True)
        p1440m = os.path.join(OUT, "trade-exchange-1440-market.png")
        await section_shot(page, "#market", p1440m)
        R["shots"] += [p1440, p1440m]
        await ctx.close()

        # ── 2) 모바일 390×844 기본(라이브) 상태 ──────────────────
        mctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        mp = await mctx.new_page()
        wire(mp, "m")
        await mp.goto(page_url(False, "ko"), wait_until="domcontentloaded")
        await mp.wait_for_function("(n) => document.getElementById('tickListings') && document.getElementById('tickListings').textContent === String(n)", arg=int(am0.get("registered_listings") or 0), timeout=20000)
        await mp.wait_for_timeout(800)
        head = await mp.evaluate("(()=>{const h=document.querySelector('.top-inner').getBoundingClientRect(); const t=document.querySelector('.rail-toggle'); return {h:Math.round(h.height), toggle:getComputedStyle(t).display};})()")
        check("모바일 390 — 1줄 헤더(≤58px) + ☰", head["h"] <= 58 and head["toggle"] != "none", head)
        check("모바일 390 — 가로 넘침 0", await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
        tabs = await mp.evaluate("""(() => {
          const t = document.querySelector('.ex-tabs');
          const b = document.querySelector('[data-ex-tab="book"]'), f = document.querySelector('[data-ex-tab="feed"]');
          const book = document.querySelector('.ex-book'), feed = document.querySelector('.ex-feed');
          return { vis: t ? getComputedStyle(t).display !== 'none' : false, bookTxt: b ? b.innerText : '', feedTxt: f ? f.innerText : '',
                   bookVis: book ? getComputedStyle(book).display !== 'none' : false, feedVis: feed ? getComputedStyle(feed).display !== 'none' : false };
        })()""")
        check("모바일 390 — 탭 '매도·매수 호가창 | AI 협상·체결판' + 기본 호가창 탭",
              tabs["vis"] and "매도·매수 호가창" in tabs["bookTxt"] and "AI 협상·체결판" in tabs["feedTxt"] and tabs["bookVis"] and not tabs["feedVis"], tabs)
        await mp.click('[data-ex-tab="feed"]')
        await mp.wait_for_timeout(250)
        check("모바일 390 — 탭 전환(협상·체결판) · 넘침 0",
              await mp.evaluate("getComputedStyle(document.querySelector('.ex-feed')).display !== 'none' && getComputedStyle(document.querySelector('.ex-book')).display === 'none'")
              and await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
        await section_shot(mp, "#market", os.path.join(OUT, "trade-exchange-390-feed.png"))
        R["shots"].append(os.path.join(OUT, "trade-exchange-390-feed.png"))
        await mp.click('[data-ex-tab="book"]')
        await mp.wait_for_timeout(250)
        await mp.select_option("#langSelect", "en")
        await mp.wait_for_timeout(300)
        mob_en_h1 = (await mp.inner_text("h1")).strip(); mob_en_over = await mp.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check("모바일 390 — 영어 전환·넘침 0", mob_en_h1 == H1["en"] and mob_en_over <= 0, {"h1": mob_en_h1, "overflow": mob_en_over})
        await mp.select_option("#langSelect", "ko")
        await mp.wait_for_timeout(300)
        p390 = os.path.join(OUT, "trade-exchange-390.png")
        await mp.screenshot(path=p390, full_page=True)
        p390m = os.path.join(OUT, "trade-exchange-390-market.png")
        await section_shot(mp, "#market", p390m)
        R["shots"] += [p390, p390m]
        await mctx.close()

        # ── 3) ?qa=1 점검 데이터로 채워진 호가창·체결판 검증 ──────
        QH = {"X-Trade-Test": "1"}
        made = {}
        ok_create = True
        def mk(body):
            body = dict(body); body["is_test"] = True
            st, r = http_json(API + "/v1/trade/listings", method="POST", headers=QH, body=body)
            if st not in (200, 201) or not r.get("ok"):
                print("create failed", st, str(r)[:400]); return None
            return r["item"]["ref"]
        made["supply1"] = mk({"kind": "supply", "title": "QA K-beauty hydration cream OEM", "product": "cosmetics cream moisturizer",
                              "hs_code": "3304", "spec": "50ml jar, private label OEM · QA점검용", "certifications": "ISO 22716, CPNP",
                              "unit": "pcs", "moq_qty": 500, "fob_unit_price": 9.5, "currency": "USD", "incoterms": "FOB",
                              "lead_time_days": 30, "origin_country": "KR", "company_name": "QA Cosmetics Co", "company_country": "KR",
                              "company_domain": "qa-cosmetics.example", "contact_name": "Kim", "contact_title": "Export manager",
                              "contact_email": "kim@qa-cosmetics.example", "ai_assistant": "panc+pickle", "panc_card_id": "panc-qa"})
        made["supply2"] = mk({"kind": "supply", "title": "QA eco packaging film supply", "product": "packaging film",
                              "hs_code": "3920", "spec": "POF shrink film 15mic · QA점검용", "certifications": "FDA",
                              "unit": "roll", "moq_qty": 2000, "fob_unit_price": 1.2, "currency": "USD", "incoterms": "FOB",
                              "lead_time_days": 20, "origin_country": "KR", "company_name": "QA Pack Co", "company_country": "KR",
                              "company_domain": "qa-pack.example", "contact_name": "Park", "contact_title": "Sales",
                              "contact_email": "park@qa-pack.example", "ai_assistant": "panc+pickle"})
        made["demand1"] = mk({"kind": "demand", "title": "QA buying cosmetics cream moisturizer 600 pcs", "product": "cosmetics cream moisturizer",
                              "hs_code": "3304", "spec": "private label OEM cream · QA점검용", "certifications": "CPNP",
                              "unit": "pcs", "moq_qty": 600, "fob_unit_price": 10, "currency": "USD", "incoterms": "FOB",
                              "lead_time_days": 40, "destination_country": "US", "company_name": "QA Globex Imports", "company_country": "US",
                              "company_domain": "qa-globex.example", "contact_name": "Ana", "contact_title": "Buyer",
                              "contact_email": "ana@qa-globex.example", "ai_assistant": "pickle"})
        made["demand2"] = mk({"kind": "demand", "title": "QA buying packaging film 3000 rolls", "product": "packaging film",
                              "hs_code": "3920", "spec": "shrink film for retail packs · QA점검용",
                              "unit": "roll", "moq_qty": 3000, "fob_unit_price": 1.1, "currency": "USD", "incoterms": "CIF",
                              "lead_time_days": 25, "destination_country": "SE", "company_name": "QA Nordic Retail", "company_country": "SE",
                              "company_domain": "qa-nordic.example", "contact_name": "Erik", "contact_title": "Sourcing",
                              "contact_email": "erik@qa-nordic.example", "ai_assistant": "panc+pickle"})
        ok_create = all(made.values())
        check("QA 점검 데이터 생성 — 공급 2 · 구매 2 (is_test)", ok_create, made)
        neg_ref = None
        if ok_create:
            st, nr = http_json(API + "/v1/trade/negotiations", method="POST", headers=QH, body={
                "listing_ref": made["supply1"], "counterpart_listing_ref": made["demand1"],
                "initiator_agent": "ai_pair", "message": "제조사 AI 비서(판크×피클)가 공급 조건 초안을 제시합니다.", "is_test": True})
            neg_ref = (nr.get("item") or {}).get("ref")
            check("QA AI 협상 개시 (R1)", st in (200, 201) and bool(neg_ref), str(nr)[:300])
            if neg_ref:
                st, mr = http_json(API + "/v1/trade/negotiations/" + neg_ref + "/messages", method="POST", headers=QH, body={
                    "side": "buyer", "agent": "pickle", "type": "counter_offer",
                    "body": "바이어 피클 AI가 FOB 9.8, T/T 30/40/30, SGS 선적 전 검품으로 역제안합니다.",
                    "proposed_terms": {"unit_price": 9.8, "currency": "USD", "incoterms": "FOB", "moq_qty": 600, "lead_time_days": 32,
                                       "payment_method": "TT", "payment_schedule": "30/40/30", "inspection": "SGS 선적 전 검품", "certifications": "CPNP"},
                    "is_test": True})
                mi = mr.get("item") or {}
                check("QA 역제안 → R2 · ai_terms", st == 200 and mi.get("round") == 2 and mi.get("stage") == "ai_terms", {"stage": mi.get("stage"), "round": mi.get("round")})
        made["neg"] = neg_ref
        R["e2e"]["qa_made"] = made

        if ok_create and neg_ref:
            # PC 1440 — 채워진 호가창·체결판
            qctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
            qp = await qctx.new_page()
            wire(qp, "qa")
            await qp.goto(page_url(True, "ko"), wait_until="domcontentloaded")
            await qp.wait_for_function("() => document.querySelectorAll('#supplyList .ob-row').length === 2 && document.querySelectorAll('#demandList .ob-row').length === 2 && document.querySelectorAll('#negList .feed-row').length === 1", timeout=20000)
            await qp.wait_for_timeout(600)
            ask_txt = await qp.inner_text("#supplyList")
            bid_txt = await qp.inner_text("#demandList")
            feed_txt = await qp.inner_text("#negList")
            check("QA — 호가창 ASK 2행 · BID 2행", await qp.locator("#supplyList .ob-row.ask").count() == 2 and await qp.locator("#demandList .ob-row.bid").count() == 2)
            check("QA — ASK 단가(FOB)·MOQ·납기·인코텀즈 표시", "USD 1.2" in ask_txt and "USD 9.5" in ask_txt and "MOQ" in ask_txt and "30 일" in ask_txt and "FOB" in ask_txt, ask_txt[:300])
            check("QA — 매도 호가 가격 오름차순(거래소형)", ask_txt.find("USD 1.2") < ask_txt.find("USD 9.5"))
            check("QA — 미인증(초대 대상) 신뢰 배지", "미인증(초대 대상)" in ask_txt and "미인증(초대 대상)" in bid_txt)
            check("QA — BID 희망 단가·수량 + 매칭 보기·AI 협상 시작 버튼", "USD 10" in bid_txt and "USD 1.1" in bid_txt and await qp.locator('#demandList .ob-row [data-action="match"]').count() == 4 and "매칭 보기" in bid_txt and "AI 협상 시작" in bid_txt)
            depth = await qp.evaluate("Array.from(document.querySelectorAll('#supplyList .ob-row')).map(e => e.style.getPropertyValue('--depth'))")
            check("QA — 호가창 깊이 바(실수량 기반)", all(d.endswith("%") and d != "0%" for d in depth), depth)
            check("QA — 매칭 가능 조건 하이라이트(is-match)", await qp.locator("#supplyList .ob-row.is-match").count() >= 1 and await qp.locator("#demandList .ob-row.is-match").count() >= 1)
            check("QA — AI 협상·체결판 피드 1행 (R1 → R2 · ai_terms · PPR 미승인)",
                  "R1 → R2" in feed_txt and "ai_terms" in feed_txt and "QA Cosmetics Co" in feed_txt and "QA Globex Imports" in feed_txt
                  and "USD 9.8" in feed_txt and await qp.locator("#negList .feed-row .ppr-chip.wait").count() == 2, feed_txt[:400])
            check("QA — 티커 실측 반영(등록 오퍼·RFQ 4 · 협상 중 딜 1)", (await qp.inner_text("#tickListings")).strip() == "4" and (await qp.inner_text("#tickNegotiations")).strip() == "1")
            check("QA — 1440 가로 넘침 0", await qp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
            # 체결판 행 클릭 → 협상 모달 즉시 오픈
            await qp.locator("#negList .feed-row").first.click()
            await qp.wait_for_selector("#modalBox #negMsgForm", timeout=12000)
            mh = await qp.inner_text("#modalBox h3")
            check("QA — 체결판 행 클릭 → 협상 모달 즉시 오픈", neg_ref in mh, mh)
            await qp.click("#modalBox .modal-x")
            await qp.wait_for_timeout(400)
            if "hidden" not in (await qp.evaluate("document.getElementById('modalVeil').className")):
                await qp.evaluate("document.querySelector('#modalBox .modal-x') && document.querySelector('#modalBox .modal-x').click()")
                await qp.wait_for_timeout(300)
            # BID 행 [매칭 보기] → 매칭 결과 모달
            await qp.locator('#demandList .ob-row [data-action="match"]').first.click()
            await qp.wait_for_selector('#modalBox [data-action="confirm-neg"]', timeout=12000)
            check("QA — BID 행 [매칭 보기] → 매칭 결과 모달", "일치도" in await qp.inner_text("#modalBox"))
            await qp.click("#modalBox .modal-x")
            await qp.wait_for_timeout(400)
            if "hidden" not in (await qp.evaluate("document.getElementById('modalVeil').className")):
                await qp.evaluate("document.querySelector('#modalBox .modal-x') && document.querySelector('#modalBox .modal-x').click()")
                await qp.wait_for_timeout(300)
            # 채워진 호가창·체결판 스크린샷
            pqa = os.path.join(OUT, "trade-exchange-orderbook-qa.png")
            await section_shot(qp, "#market", pqa)
            R["shots"].append(pqa)
            await qctx.close()

            # 모바일 390 — 채워진 상태(호가창 탭 / 협상·체결판 탭)
            qmctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
            qmp = await qmctx.new_page()
            wire(qmp, "qam")
            await qmp.goto(page_url(True, "ko"), wait_until="domcontentloaded")
            await qmp.wait_for_function("() => document.querySelectorAll('#supplyList .ob-row').length === 2 && document.querySelectorAll('#negList .feed-row').length === 1", timeout=20000)
            await qmp.wait_for_timeout(500)
            check("QA 모바일 390 — 호가창 탭 가로 넘침 0", await qmp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
            await section_shot(qmp, "#market", os.path.join(OUT, "trade-exchange-orderbook-qa-390-book.png"))
            R["shots"].append(os.path.join(OUT, "trade-exchange-orderbook-qa-390-book.png"))
            await qmp.click('[data-ex-tab="feed"]')
            await qmp.wait_for_timeout(300)
            check("QA 모바일 390 — 협상·체결판 탭 가로 넘침 0", await qmp.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0)
            await section_shot(qmp, "#market", os.path.join(OUT, "trade-exchange-orderbook-qa-390-feed.png"))
            R["shots"].append(os.path.join(OUT, "trade-exchange-orderbook-qa-390-feed.png"))
            await qmctx.close()

        await browser.close()

    # ── 4) 점검 데이터 전부 삭제 → 라이브 0건 원복 확인 ─────────
    if args.admin_key:
        st, before = http_json(API + "/v1/admin/trade/summary", headers={"X-Admin-Key": args.admin_key})
        R["cleanup"]["test_rows_before"] = (before.get("counts") or {}).get("test_rows")
        st, delr = http_json(API + "/v1/admin/trade/test", method="DELETE", headers={"X-Admin-Key": args.admin_key})
        R["cleanup"]["delete_status"] = st
        R["cleanup"]["removed"] = delr.get("removed")
        print("cleanup:", R["cleanup"])
        check("DELETE /v1/admin/trade/test — 점검 행 삭제 완료", st == 200 and (sum((delr.get("removed") or {}).values()) > 0 if ok_create else True), delr)
    else:
        check("관리자 키 없음 — 점검 데이터 삭제 불가", False, "PLATFORM_ADMIN_KEY 미설정")
    st, health2 = http_json(API + "/v1/trade/market/health")
    R["cleanup"]["after_counts"] = health2.get("counts")
    c2 = health2.get("counts") or {}
    check("삭제 후 라이브 원복 — 운영·점검 카운트 baseline 복귀",
          c2.get("listings") == base_counts.get("listings") and c2.get("negotiations") == base_counts.get("negotiations")
          and all(v == 0 for v in (c2.get("test_rows") or {}).values()) and (c2.get("listings") or 0) == 0 and (c2.get("negotiations") or 0) == 0,
          {"before": base_counts, "after": c2})
    st, liq2 = http_json(API + "/v1/trade/liquidity")
    am2 = liq2.get("active_market") or {}
    R["cleanup"]["active_market_after"] = am2
    check("삭제 후 유동성 지표 0건 원복", am2 == am0 and am2.get("registered_listings") == 0 and am2.get("negotiations_open") == 0 and am2.get("deals_confirmed") == 0, am2)

    # 삭제 후 라이브(비 QA) 페이지가 0건 빈 상태로 돌아왔는지 확인
    async with async_playwright() as pw:
        b2 = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        c3 = await b2.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
        p3 = await c3.new_page()
        wire(p3, "after")
        await p3.goto(page_url(False, "ko"), wait_until="domcontentloaded")
        await p3.wait_for_selector("#supplyList .ex-empty", timeout=20000)
        await p3.wait_for_timeout(600)
        check("삭제 후 라이브 페이지 — 호가 0행 · 빈 상태 · 티커 0",
              await p3.locator("#supplyList .ob-row").count() == 0 and await p3.locator("#demandList .ob-row").count() == 0
              and (await p3.inner_text("#tickListings")).strip() == "0" and (await p3.inner_text("#tickConfirmed")).strip() == "0"
              and await p3.locator("#negList .feed-row").count() == 0)
        await b2.close()

    # ── 결과 저장 ─────────────────────────────────────────────
    R["errors"] = {"console": len(R["console_errors"]), "page": len(R["page_errors"]), "http": len(R["http_errors"]), "failed_requests": len(R["failed_requests"])}
    check("콘솔 에러 0", len(R["console_errors"]) == 0, R["console_errors"][:5])
    check("페이지 에러 0", len(R["page_errors"]) == 0, R["page_errors"][:5])
    check("HTTP 에러 0", len(R["http_errors"]) == 0, R["http_errors"][:5])
    check("실패 요청 0", len(R["failed_requests"]) == 0, R["failed_requests"][:5])
    with open(os.path.join(ROOT, ".qa", "live_result.json"), "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=2)
    fails = [c for c in R["checks"] if not c["ok"]]
    print("\n== checks %d · pass %d · fail %d ==" % (len(R["checks"]), len(R["checks"]) - len(fails), len(fails)))
    for f in fails:
        print("FAILED:", f["name"], "::", str(f["detail"])[:300])
    print("errors:", R["errors"])
    print("shots:", R["shots"])
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(asyncio_run := __import__("asyncio").run(run()))
