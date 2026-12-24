# -*- coding: utf-8 -*-
"""trade.aidodo.kr — 🇰🇷 국내/🌐 국외 스위치 · 원산지 고지 최소 구현 로컬 QA (2026-12-24)

  로컬 정적 서버(work/trade-aidodo) + 로컬 API(NODE_ENV=test)로만 검증한다(운영·배포 0).
  · 1440×900 · 390×844 두 뷰포트에서 국내 모드 첫 화면 가로 넘침 0px · 콘솔 오류 0건
  · 상단 토글 🇰🇷 국내 거래 | 🌐 해외 거래 왕복(국내↔국외) · ?mode= · localStorage 동기
  · 원산지 고지 배너 상시 · 전문 모달 · 「확인했습니다」 체크 → POST ack → localStorage 저장
  · 금지어(24시간·최저가·비수탁·1.93억·1위·100%·보장) 국내 신규 카피 0건
  · 스크린샷: downloads/trade-domestic-toggle-390.png · trade-domestic-toggle-1440.png
"""
import os, sys, json, argparse, asyncio
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ROOT = "/workspace/work/trade-aidodo"
OUT = "/workspace/downloads"

ap = argparse.ArgumentParser()
ap.add_argument("--web", default="http://127.0.0.1:8137/index.html")
ap.add_argument("--api", default="http://127.0.0.1:8799")
ap.add_argument("--out", default=OUT)
args = ap.parse_args()

BANNED = ["24시간", "최저가", "비수탁", "1.93억", "1위", "100%", "보장"]
R = {"web": args.web, "api": args.api, "checks": [], "fail": [], "shots": [], "console_errors": [], "page_errors": [], "requests": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:400]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:400]) if detail and not cond else ""))


OVERFLOW_JS = """() => {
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
}"""


async def run():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        url = f"{args.web}?api={args.api}&mode=domestic&lang=ko"

        for w, h in [(1440, 900), (390, 844)]:
            tag = f"{w}"
            ctx = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=(w < 600), has_touch=(w < 600), locale="ko-KR", service_workers="block")
            page = await ctx.new_page()
            page.on("pageerror", lambda e, tg=tag: R["page_errors"].append(tg + ":" + str(e)[:200]))
            page.on("console", lambda m, tg=tag: R["console_errors"].append(tg + ":" + m.text[:200]) if m.type == "error" else None)
            page.on("request", lambda req, tg=tag: R["requests"].append(tg + ":" + req.url) if "/v1/trade/" in req.url else None)
            page.on("response", lambda res, tg=tag: R.setdefault("responses_bad", []).append(f"{tg}:{res.status}:{res.url[:160]}") if res.status >= 400 else None)

            resp = await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(1800)
            check(f"{w}×{h} 첫 응답 200", bool(resp and resp.status == 200), resp.status if resp else None)

            state = await page.evaluate("""() => ({
              noticeVisible: !document.getElementById('domesticNotice').classList.contains('hidden'),
              panelVisible: !document.getElementById('domesticPanel').classList.contains('hidden'),
              hintVisible: !document.getElementById('domesticMarketHint').classList.contains('hidden'),
              notPartyVisible: !document.getElementById('notPartyBar').classList.contains('hidden'),
              domPressed: document.getElementById('modeBtnDomestic').getAttribute('aria-pressed'),
              glbPressed: document.getElementById('modeBtnGlobal').getAttribute('aria-pressed'),
              domText: document.getElementById('modeBtnDomestic').textContent.trim(),
              glbText: document.getElementById('modeBtnGlobal').textContent.trim(),
              banner: document.getElementById('domesticNotice').innerText,
              panel: document.getElementById('domesticPanel').innerText,
              notParty: document.getElementById('notPartyBar').innerText,
              hint: document.getElementById('domesticMarketHint').innerText,
              url: location.href,
              lsMode: localStorage.getItem('trade_mode'),
              docMode: document.documentElement.getAttribute('data-trade-mode')
            })""")
            check(f"{w} 국내 모드 진입 — 배너·국내 패널·1차 품목 안내·당사자 아님 고지 표시", state["noticeVisible"] and state["panelVisible"] and state["hintVisible"] and state["notPartyVisible"], state)
            check(f"{w} 상단 토글 — 🇰🇷 국내 거래 aria-pressed=true · 🌐 해외 거래 false", state["domPressed"] == "true" and state["glbPressed"] == "false" and "국내 거래" in state["domText"] and "해외 거래" in state["glbText"], state)
            check(f"{w} 원산지 고지 배너 문안 (상시 게시)", "원산지 표시 안내" in state["banner"] and "원산지 표시 의무" in state["banner"] and "제6조⑥" in state["banner"], state["banner"][:160])
            check(f"{w} 국내 패널 — KRW 고정 · 사업자등록번호 10자리 · 세금계산서 · 직배송 · 양파·깻잎·쌀", all(x in state["panel"] for x in ["KRW", "사업자등록번호 10자리", "세금계산서", "직배송", "양파", "깻잎", "쌀"]), state["panel"][:200])
            check(f"{w} 'AIDODO는 거래 당사자가 아닙니다' 고지 + 전자상거래법 제20조①", "AIDODO는 거래 당사자가 아닙니다" in state["notParty"] and "제20조①" in state["notParty"], state["notParty"][:160])
            check(f"{w} 1차 오픈 품목 안내 — 가공식품·축산물·수산물은 2호 확장 준비 중", "2호 확장 준비 중" in state["hint"], state["hint"])

            ov = await page.evaluate(OVERFLOW_JS)
            check(f"{w}×{h} 가로 넘침 0px (scrollWidth == innerWidth)", ov["sw"] <= ov["vw"] and ov["bsw"] <= ov["vw"], ov)
            check(f"{w}×{h} 화면 밖 넘침 요소 0건", not ov["bad"], ov["bad"])

            # 상단 토글 위치 — 모바일은 헤더 둘째 줄
            pos = await page.evaluate("""() => { const m = document.querySelector('.mode-toggle').getBoundingClientRect(); const b = document.querySelector('.brand').getBoundingClientRect(); const hd = document.querySelector('.site-header').getBoundingClientRect(); return {modeTop: Math.round(m.top), modeRight: Math.round(m.right), brandTop: Math.round(b.top), brandBottom: Math.round(b.bottom), hdrBottom: Math.round(hd.bottom), vw: innerWidth}; }""")
            check(f"{w} 토글 헤더 안(오른쪽 경계 ≤ viewport)", pos["modeRight"] <= pos["vw"] + 0.5 and pos["modeTop"] < pos["hdrBottom"] + 1, pos)
            if w < 600:
                check(f"{w} 모바일 토글은 헤더 둘째 줄 (brand 아래)", pos["modeTop"] >= pos["brandBottom"] - 2, pos)

            # 금지어 0건 — 국내 신규 카피
            copy = state["banner"] + " " + state["panel"] + " " + state["notParty"] + " " + state["hint"] + " " + state["domText"] + " " + state["glbText"]
            hits = [wd for wd in BANNED if wd in copy]
            check(f"{w} 국내 신규 카피 금지어 0건", not hits, hits)

            # 스크린샷 (요청 파일명)
            shot = f"{args.out}/trade-domestic-toggle-{w}.png"
            await page.screenshot(path=shot)
            R["shots"].append(shot)
            check(f"{w} 스크린샷 저장 {shot}", os.path.exists(shot))

            # 5개국어 i18n 깨짐 0건 (국내 요소·토글 중심)
            miss_summary = {}
            for lg in ["ko", "en", "ja", "vi", "zh"]:
                await page.select_option("#langSelect", lg)
                await page.wait_for_timeout(220)
                miss = await page.evaluate("""() => {
                  const ids = ['domesticNotice','domesticPanel','domesticMarketHint','notPartyBar'];
                  const els = [];
                  for (const id of ids) { const root = document.getElementById(id); if (root) els.push(...root.querySelectorAll('[data-i18n]')); }
                  els.push(...document.querySelectorAll('.mode-toggle [data-i18n]'));
                  const out = [];
                  for (const e of els) { const k = e.getAttribute('data-i18n'); const v = (e.textContent || '').trim(); if (!v || v === k) out.push(k); }
                  return out;
                }""")
                if miss:
                    miss_summary[lg] = miss
                if lg == "en":
                    en_txt = await page.evaluate("() => document.querySelector('.mode-toggle').innerText + ' | ' + document.getElementById('domesticPanel').innerText.slice(0, 120)")
            check(f"{w} 5개국어 i18n 키 깨짐 0건 (국내 요소)", not miss_summary, miss_summary)
            check(f"{w} en 자연스러운 현지화 (Domestic/Global)", "Domestic" in en_txt and "Global" in en_txt, en_txt[:120])
            await page.select_option("#langSelect", "ko")
            await page.wait_for_timeout(200)

            # 원산지 고지 전문 모달 + 「확인했습니다」 체크 → ack 저장
            await page.evaluate("document.documentElement.style.scrollBehavior='auto'; window.scrollTo(0,0)")
            await page.click("#domesticNotice [data-origin-notice-open]")
            await page.wait_for_timeout(300)
            modal_txt = await page.inner_text("#modalBox")
            check(f"{w} 전문 모달 — 제6조⑥ 고지 전문 + 판매자 준수 문구", ("제6조⑥" in modal_txt) and ("판매자는 원산지 표시제도를 준수해야 합니다" in modal_txt) and ("확인했습니다" in modal_txt), modal_txt[:160])
            # 체크 없이 저장 → 안내 토스트(저장 안 됨)
            await page.click("[data-origin-ack-save]")
            await page.wait_for_timeout(150)
            no_ack = await page.evaluate("() => localStorage.getItem('trade_origin_ack')")
            check(f"{w} 체크 없이 저장 시 ack 저장 안 됨", no_ack is None, no_ack)
            await page.check("#omCheckBox")
            await page.click("[data-origin-ack-save]")
            await page.wait_for_timeout(900)
            ack = await page.evaluate("() => JSON.parse(localStorage.getItem('trade_origin_ack') || 'null')")
            check(f"{w} 확인 저장 → ack_id 발급·localStorage 보관", bool(ack and ack.get("ack_id") is not None and ack.get("version") == "origin-notice-2026-10-22-v1"), ack)
            ack_ui = await page.evaluate("""() => ({checked: document.getElementById('originAckBox').checked, done: document.getElementById('originAckDone').textContent.trim(), doneHidden: document.getElementById('originAckDone').classList.contains('hidden'), modalOpen: !document.getElementById('modalVeil').classList.contains('hidden')})""")
            check(f"{w} 저장 후 배너 체크·확인 완료 표시 · 모달 닫힘", ack_ui["checked"] and (not ack_ui["doneHidden"]) and "확인 완료" in ack_ui["done"] and (not ack_ui["modalOpen"]), ack_ui)

            # 토글 왕복 — 국내 → 국외 → 국내
            reqs_before = len([x for x in R["requests"] if x.startswith(tag + ":")])
            await page.click("#modeBtnGlobal")
            await page.wait_for_timeout(900)
            g = await page.evaluate("""() => ({n: document.getElementById('domesticNotice').classList.contains('hidden'), p: document.getElementById('domesticPanel').classList.contains('hidden'), k: document.getElementById('notPartyBar').classList.contains('hidden'), dp: document.getElementById('modeBtnDomestic').getAttribute('aria-pressed'), gp: document.getElementById('modeBtnGlobal').getAttribute('aria-pressed'), url: location.href, ls: localStorage.getItem('trade_mode'), mode: document.documentElement.getAttribute('data-trade-mode')})""")
            check(f"{w} 국외 전환 — 국내 전용 UI 숨김 · 🌐 해외 거래 눌림 · URL ?mode=global", g["n"] and g["p"] and g["k"] and g["dp"] == "false" and g["gp"] == "true" and "mode=global" in g["url"] and g["ls"] == "global" and g["mode"] == "global", g)
            reqs_global = [x for x in R["requests"][reqs_before:] if x.startswith(tag + ":")]
            check(f"{w} 국외 전환 시 목록 조회 market_mode=global", any("market_mode=global" in x for x in reqs_global), reqs_global)

            await page.click("#modeBtnDomestic")
            await page.wait_for_timeout(900)
            d2 = await page.evaluate("""() => ({n: !document.getElementById('domesticNotice').classList.contains('hidden'), p: !document.getElementById('domesticPanel').classList.contains('hidden'), k: !document.getElementById('notPartyBar').classList.contains('hidden'), dp: document.getElementById('modeBtnDomestic').getAttribute('aria-pressed'), gp: document.getElementById('modeBtnGlobal').getAttribute('aria-pressed'), url: location.href, ls: localStorage.getItem('trade_mode'), mode: document.documentElement.getAttribute('data-trade-mode'), ackChecked: document.getElementById('originAckBox').checked})""")
            check(f"{w} 국내 복귀 — 국내 UI 재표시 · URL ?mode=domestic · ack 체크 유지", d2["n"] and d2["p"] and d2["k"] and d2["dp"] == "true" and d2["gp"] == "false" and "mode=domestic" in d2["url"] and d2["ls"] == "domestic" and d2["mode"] == "domestic" and d2["ackChecked"], d2)
            reqs_dom = [x for x in R["requests"][reqs_before:] if x.startswith(tag + ":")]
            check(f"{w} 국내 복귀 시 목록 조회 market_mode=domestic", any("market_mode=domestic" in x for x in reqs_dom), reqs_dom)

            # 등록 버튼 → 로그인 게이트 모달(비로그인): 국내 UI에서도 정상 열림
            await page.click('#market [data-open-listing="supply"]')
            await page.wait_for_timeout(300)
            gate_open = await page.evaluate("() => !document.getElementById('modalVeil').classList.contains('hidden') && document.getElementById('modalBox').innerText.length > 20")
            check(f"{w} 국내 모드 등록 버튼 — 게이트 모달 정상(비로그인)", gate_open)
            await page.evaluate("document.querySelectorAll('[data-modal-close]').forEach(b => b.click())")

            ov2 = await page.evaluate(OVERFLOW_JS)
            check(f"{w} 토글 왕복 후 가로 넘침 0px", ov2["sw"] <= ov2["vw"] and ov2["bsw"] <= ov2["vw"], ov2)
            await ctx.close()

        # 콘솔 오류 0건 (전체)
        check("콘솔 오류 0건", not R["console_errors"], R["console_errors"][:5])
        check("페이지 오류 0건", not R["page_errors"], R["page_errors"][:5])
        await browser.close()

    R["ok"] = not R["fail"]
    with open(os.path.join(ROOT, ".qa", "domestic_mode_result.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("\n== SUMMARY ==  checks:", len(R["checks"]), "fail:", len(R["fail"]), "shots:", R["shots"])
    if R["fail"]:
        print("FAILED:", R["fail"])
        sys.exit(1)


asyncio.run(run())
