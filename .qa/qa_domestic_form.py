# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 🇰🇷 국내 등록 모달 · /kr 입구 · 글로벌 모달 회귀 (로컬 QA · 2026-12-24)

  · /kr/ → /?mode=domestic 리다이렉트
  · 로그인 모의(SSO 세션 응답만 가로채 authenticated:true) → 국내 등록 모달:
      상품유형 5종(가공식품·축산물·수산물 비활성 + '2호 확장 준비 중') · 통화 KRW 고정 ·
      사업자등록번호 10자리 · 원산지 필수 · HS/인코텀즈 숨김 · 쌀 양곡표시 블록 · 단순처리 체크
  · ack 없이 제출 → 안내 모달 → 확인 저장 → 국내 상품 등록 201 + 호가창에 원·원산지 표시
  · 국외 전환 후 등록 모달은 기존 글로벌 폼 그대로(HS·인코텀즈·통화 선택)
"""
import os, sys, json, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"
R = {"checks": [], "fail": [], "console_errors": [], "page_errors": [], "post": []}

ap = argparse.ArgumentParser()
ap.add_argument("--web", default="http://127.0.0.1:8137/index.html")
ap.add_argument("--api", default="http://127.0.0.1:8799")
args = ap.parse_args()


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:500]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:500]) if detail and not cond else ""))


async def run():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", service_workers="block")
        page = await ctx.new_page()
        page.on("pageerror", lambda e: R["page_errors"].append(str(e)[:200]))
        page.on("console", lambda m: R["console_errors"].append(m.text[:200]) if m.type == "error" else None)

        async def sess_route(route):
            await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "http://127.0.0.1:8137", "Access-Control-Allow-Credentials": "true"},
                                body=json.dumps({"ok": True, "authenticated": True, "user": {"id": "member-qa-1", "email": "seller@example.kr", "name": "테스트판매자"}}))
        await page.route("**/v1/account/session*", sess_route)

        # 1) /kr/ 짧은 입구 → ?mode=domestic
        await page.goto("http://127.0.0.1:8137/kr/?api=" + args.api, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        url = page.url
        vis = await page.evaluate("() => !document.getElementById('domesticNotice').classList.contains('hidden')")
        check("/kr/ → ?mode=domestic 리다이렉트 · 국내 모드로 열림", "mode=domestic" in url and vis, {"url": url, "visible": vis})

        # 2) 국내 등록 모달 (로그인 상태)
        await page.goto(args.web + f"?api={args.api}&mode=domestic&lang=ko", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        logged = await page.evaluate("() => !document.getElementById('myOpenBtn').classList.contains('hidden')")
        check("SSO 세션 모의 → 로그인 상태 UI", logged)
        await page.click('#market [data-open-listing="supply"]')
        await page.wait_for_timeout(400)
        info = await page.evaluate("""() => {
          const box = document.getElementById('modalBox');
          const f = document.getElementById('listingForm');
          const cat = document.getElementById('domItemCategory');
          const cur = f ? f.querySelector('select[name="currency"]') : null;
          const opts = cat ? [...cat.options].filter(o => o.value).map(o => ({v: o.value, d: o.disabled, t: o.textContent.trim()})) : [];
          return {
            open: !document.getElementById('modalVeil').classList.contains('hidden'),
            title: box.querySelector('h3') ? box.querySelector('h3').textContent : '',
            mode: f ? f.getAttribute('data-market-mode') : null,
            cats: opts,
            currencyDisabled: cur ? cur.disabled : null,
            currencyOptions: cur ? [...cur.options].map(o => o.value) : [],
            hasHs: Boolean(f && f.querySelector('[name="hs_code"]')),
            hasIncoterms: Boolean(f && f.querySelector('[name="incoterms"]')),
            hasBiz: Boolean(f && f.querySelector('[name="biz_no"]')),
            hasOriginText: Boolean(f && f.querySelector('[name="origin_text"]')),
            hasAckHidden: Boolean(f && f.querySelector('[name="origin_notice_ack_id"]')),
            hasNotParty: box.innerText.includes('AIDODO는 거래 당사자가 아닙니다'),
            hasFee: box.innerText.includes('세금계산서') && box.innerText.includes('직배송'),
          };
        }""")
        check("국내 등록 모달 — 국내 전용 폼 · HS/인코텀즈 숨김 · 통화 KRW 고정(비활성)", info["open"] and info["mode"] == "domestic" and info["currencyDisabled"] and info["currencyOptions"] == ["KRW"] and (not info["hasHs"]) and (not info["hasIncoterms"]), {k: info[k] for k in ["open", "mode", "currencyDisabled", "currencyOptions", "hasHs", "hasIncoterms"]})
        check("상품유형 5종 — 가공식품·축산물·수산물 비활성 + '2호 확장 준비 중'", len(info["cats"]) == 5 and [c["v"] for c in info["cats"] if c["d"]] == ["가공식품", "축산물", "수산물"] and all("2호 확장 준비 중" in c["t"] for c in info["cats"] if c["d"]), info["cats"])
        check("국내 필수 필드 — 사업자등록번호 10자리·원산지 입력칸 · 당사자 아님 고지 · 세금계산서/직배송 안내", info["hasBiz"] and info["hasOriginText"] and info["hasNotParty"] and info["hasFee"], {k: info[k] for k in ["hasBiz", "hasOriginText", "hasNotParty", "hasFee"]})

        # 쌀 · 단순처리 조건부 블록
        cond = await page.evaluate("""() => {
          const f = document.getElementById('listingForm');
          const prod = f.querySelector('input[name="product"]');
          const cat = document.getElementById('domItemCategory');
          const riceBefore = document.getElementById('domRiceBlock').classList.contains('hidden');
          prod.value = '쌀'; prod.dispatchEvent(new Event('input', {bubbles: true}));
          const riceAfter = document.getElementById('domRiceBlock').classList.contains('hidden');
          prod.value = '깻잎'; prod.dispatchEvent(new Event('input', {bubbles: true}));
          const riceBack = document.getElementById('domRiceBlock').classList.contains('hidden');
          const simpleBefore = document.getElementById('domSimpleField').classList.contains('hidden');
          cat.value = '단순처리 농산물'; cat.dispatchEvent(new Event('change', {bubbles: true}));
          const simpleAfter = document.getElementById('domSimpleField').classList.contains('hidden');
          cat.value = '농산물'; cat.dispatchEvent(new Event('change', {bubbles: true}));
          return {riceBefore, riceAfter, riceBack, simpleBefore, simpleAfter};
        }""")
        check("쌀 입력 시 양곡표시 블록 표시 · 단순처리 선택 시 면제 확인 체크 표시", cond["riceBefore"] and (not cond["riceAfter"]) and cond["riceBack"] and cond["simpleBefore"] and (not cond["simpleAfter"]), cond)

        # ack 없이 제출 → 안내 모달
        await page.fill('#listingForm [name="title"]', '국내산 깻잎 1kg 상')
        await page.fill('#listingForm [name="product"]', '깻잎')
        await page.select_option('#domItemCategory', '농산물')
        await page.fill('#listingForm [name="origin_text"]', '국내산(전남 여수)')
        await page.fill('#listingForm [name="biz_no"]', '123-45-67890')
        await page.fill('#listingForm [name="company_name"]', '여수깻잎영농조합')
        await page.fill('#listingForm [name="contact_name"]', '박농부')
        await page.fill('#listingForm [name="contact_email"]', 'park@yeosu-perilla.kr')
        await page.evaluate("document.getElementById('listingForm').requestSubmit()")
        await page.wait_for_timeout(500)
        need = await page.evaluate("() => ({modal: document.getElementById('modalBox').innerText.slice(0,80), hasOm: Boolean(document.getElementById('omCheckBox')), toast: document.getElementById('toast').textContent})")
        check("ack 없이 제출 → 원산지 고지 안내 모달로 유도(등록 차단)", need["hasOm"] and "원산지" in need["modal"], need)

        # 모달에서 체크 → 확인 저장 → 다시 국내 등록 모달 → 값 입력 후 제출
        await page.check("#omCheckBox")
        await page.click("[data-origin-ack-save]")
        await page.wait_for_timeout(900)
        ack = await page.evaluate("() => JSON.parse(localStorage.getItem('trade_origin_ack') || 'null')")
        check("확인 저장 → ack_id 저장", bool(ack and ack.get("ack_id") is not None), ack)

        await page.click('#market [data-open-listing="supply"]')
        await page.wait_for_timeout(350)
        ack_hidden = await page.input_value('#listingForm [name="origin_notice_ack_id"]')
        check("등록 모달에 ack_id 자동 연결", str(ack.get("ack_id")) == str(ack_hidden), {"ack": ack, "hidden": ack_hidden})

        await page.fill('#listingForm [name="title"]', '국내산 깻잎 1kg 상')
        await page.fill('#listingForm [name="product"]', '깻잎')
        await page.select_option('#domItemCategory', '농산물')
        await page.fill('#listingForm [name="origin_text"]', '국내산(전남 여수)')
        await page.fill('#listingForm [name="unit"]', '1kg 박스')
        await page.fill('#listingForm [name="moq_qty"]', '10')
        await page.fill('#listingForm [name="fob_unit_price"]', '8000')
        await page.fill('#listingForm [name="lead_time_days"]', '1')
        await page.fill('#listingForm [name="dest_region"]', '서울 마포구')
        await page.fill('#listingForm [name="biz_no"]', '123-45-67890')
        await page.fill('#listingForm [name="inspection_standard"]', '신선도·잎 크기·중량')
        await page.fill('#listingForm [name="company_name"]', '여수깻잎영농조합')
        await page.fill('#listingForm [name="contact_name"]', '박농부')
        await page.fill('#listingForm [name="contact_email"]', 'park@yeosu-perilla.kr')

        def on_req(req):
            if req.method == "POST" and req.url.endswith("/v1/trade/listings"):
                try: R["post"].append(json.loads(req.post_data or "{}"))
                except Exception: pass
        page.on("request", on_req)
        await page.evaluate("document.getElementById('listingForm').requestSubmit()")
        await page.wait_for_timeout(2200)

        posted = R["post"][-1] if R["post"] else {}
        check("POST /v1/trade/listings 본문 — market_mode=domestic · currency=KRW · origin_text · biz_no(숫자 10자리) · tax_invoice", posted.get("market_mode") == "domestic" and posted.get("currency") == "KRW" and posted.get("origin_text") == "국내산(전남 여수)" and posted.get("biz_no") == "1234567890" and isinstance(posted.get("tax_invoice"), dict), posted)
        after = await page.evaluate("""() => { const rows = [...document.querySelectorAll('#supplyList .ob-row')]; const r = rows.find(x => x.textContent.includes('국내산 깻잎 1kg 상')); return {count: rows.length, found: Boolean(r), text: r ? r.innerText.replace(/\\n+/g,' | ').slice(0, 260) : '', modalClosed: document.getElementById('modalVeil').classList.contains('hidden'), toast: document.getElementById('toast').textContent}; }""")
        check("국내 등록 201 — 호가창에 표시(원·원산지·상품유형 · FOB/HS 없음)", after["found"] and ("원" in after["text"]) and ("원산지" in after["text"]) and ("국내산(전남 여수)" in after["text"]) and ("FOB" not in after["text"]) and ("HS " not in after["text"]), after)

        # 3) 국외 전환 → 기존 글로벌 등록 모달 회귀 (등록 직후 자동 매칭 모달이 열려 있으므로 닫고 진행)
        await page.evaluate("document.querySelectorAll('[data-modal-close]').forEach(b => b.click())")
        await page.wait_for_timeout(200)
        await page.click("#modeBtnGlobal")
        await page.wait_for_timeout(800)
        await page.click('#market [data-open-listing="supply"]')
        await page.wait_for_timeout(400)
        g = await page.evaluate("""() => { const f = document.getElementById('listingForm'); return {mode: f ? f.getAttribute('data-market-mode') : 'none', hasHs: Boolean(f && f.querySelector('[name=\"hs_code\"]')), hasInc: Boolean(f && f.querySelector('[name=\"incoterms\"]')), curOpts: f ? [...f.querySelector('select[name=\"currency\"]').options].map(o => o.value) : []}; }""")
        check("국외 전환 후 등록 모달 — 기존 글로벌 폼 그대로(HS·인코텀즈·통화 선택)", g["mode"] in (None, "none", "") and g["hasHs"] and g["hasInc"] and "USD" in g["curOpts"] and "KRW" in g["curOpts"], g)

        check("콘솔 오류 0건", not R["console_errors"], R["console_errors"][:5])
        check("페이지 오류 0건", not R["page_errors"], R["page_errors"][:5])
        await browser.close()

    R["ok"] = not R["fail"]
    with open(os.path.join(ROOT, ".qa", "domestic_form_result.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("\n== SUMMARY ==  checks:", len(R["checks"]), "fail:", len(R["fail"]))
    if R["fail"]:
        print("FAILED:", R["fail"])
        sys.exit(1)


asyncio.run(run())
