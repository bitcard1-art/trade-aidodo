# -*- coding: utf-8 -*-
"""trade.aidodo.kr v2 라이브 검증 — https://trade.aidodo.kr/ (실 API · 로그인 없이 확인 가능한 범위)

  python3 .qa/qa_trade_v2_live.py

· 1440×900 · 390×844 · 360×780 가로 넘침 0
· 첫 화면 순서(hero → howto → market) · 이용방법 4단계 · 외국인 담당 본부 4명 · ☰ PC·모바일 노출·드로어 항목
· 접힘 가이드 · AI 상담 위젯 → cs.aidodo.kr · MY(로그인 전 모달 → 통합 계정 로그인 링크) · 1억+ 표기 · 종합선물세트(#suite) 없음
· PWA(manifest.webmanifest · sw.js · 아이콘 200) · 5개국어 · 콘솔/페이지 에러 0
· 스크린샷 downloads/trade-v2-1440.png · trade-v2-360.png · trade-v2-1440-drawer.png · trade-v2-360-drawer.png
"""
import os, sys, json, asyncio

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

WEB = os.environ.get("TRADE_WEB", "https://trade.aidodo.kr/")
OUT = "/workspace/downloads"
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
os.makedirs(OUT, exist_ok=True)

R = {"web": WEB, "checks": [], "fail": [], "console_errors": [], "page_errors": [], "http_errors": [], "shots": []}


def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    if not cond:
        R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:240]) if detail and not cond else ""))


H1 = {"ko": "AIDODO 글로벌 AI 무역장터", "en": "AIDODO Global AI Trade Market", "ja": "AIDODO グローバルAI貿易マーケット",
      "vi": "AIDODO Chợ thương mại AI toàn cầu", "zh": "AIDODO 全球AI贸易市场"}


def wire(page, tag):
    page.on("console", lambda m: R["console_errors"].append(tag + ":" + m.text[:200]) if m.type == "error" else None)
    page.on("pageerror", lambda e: R["page_errors"].append(tag + ":" + str(e)[:200]))
    page.on("response", lambda r: R["http_errors"].append(tag + ":" + str(r.status) + " " + r.url[:160]) if r.status >= 400 else None)


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
        page = await ctx.new_page()
        wire(page, "pc")
        resp = await page.goto(WEB, wait_until="domcontentloaded")
        check("라이브 첫 응답 200", bool(resp and resp.status == 200), resp.status if resp else None)
        await page.wait_for_timeout(2500)

        info = await page.evaluate("""() => ({
          iw: innerWidth, sw: document.documentElement.scrollWidth,
          order: Array.from(document.querySelectorAll('main > section')).map(s => s.id || (s.classList.contains('hero') ? 'hero' : s.className)),
          howto: document.querySelectorAll('#howto .howto-step').length,
          team: Array.from(document.querySelectorAll('#team .team-card h3')).map(x => x.textContent.trim()),
          toggle: getComputedStyle(document.querySelector('.rail-toggle')).display,
          guideOpen: document.getElementById('guideFold').open,
          tickPool: document.getElementById('tickPool').textContent, statPool: document.getElementById('statPool').textContent,
          h1: document.querySelector('h1').textContent.trim(),
          fab: getComputedStyle(document.getElementById('aiFab')).position,
          suite: !!document.getElementById('suite'),
          install: document.getElementById('install') ? document.querySelectorAll('#install .my-install a, #install .my-install button').length : 0
        })""")
        check("1440 넘침 0", info["sw"] <= info["iw"], info["sw"])
        check("순서 hero → howto → market", info["order"][:3] == ["hero", "howto", "market"], info["order"])
        check("이용방법 4단계 · 외국인 본부 4명", info["howto"] == 4 and info["team"] == ["Marcus Vance", "Elena Rostova", "Kenji Takahashi", "Minh Nguyen"], info["team"])
        check("PC ☰ 노출 · 가이드 접힘 · 종합선물세트 없음", info["toggle"] != "none" and info["guideOpen"] is False and info["suite"] is False, info)
        check("DB 1억+ 티커·KPI", info["tickPool"] == "1억+" and info["statPool"] == "1억+", [info["tickPool"], info["statPool"]])
        check("AI 상담 우하단 fixed · #install 존재", info["fab"] == "fixed" and info["install"] >= 1, info)
        check("h1", info["h1"] == H1["ko"], info["h1"])
        await page.screenshot(path=os.path.join(OUT, "trade-v2-1440.png"))
        R["shots"].append(os.path.join(OUT, "trade-v2-1440.png"))

        await page.click("#railOpen")
        await page.wait_for_timeout(350)
        rt = await page.evaluate("""() => { const t = document.getElementById('tradeRail').innerText;
          return { open: document.getElementById('tradeRail').classList.contains('open'),
            has: ['장터 호가창','AI 협상·체결판','이용방법 4단계','내 판크 만들기','마이페이지 (MY)','담당 본부 (외국인)','AI 상담','AIDODO 패밀리','앱 설치 (PWA / Android APK)'].filter(k => t.includes(k)),
            panc: !!document.querySelector('#tradeRail a[href="https://panc.krsys.net/"]') }; }""")
        check("PC ☰ 드로어 항목", rt["open"] and len(rt["has"]) == 9 and rt["panc"], rt)
        await page.screenshot(path=os.path.join(OUT, "trade-v2-1440-drawer.png"))
        R["shots"].append(os.path.join(OUT, "trade-v2-1440-drawer.png"))
        await page.click("#tradeRail .rail-x")
        await page.wait_for_timeout(250)

        await page.click("#aiFab")
        await page.wait_for_timeout(250)
        ai = await page.evaluate("""() => ({ open: !document.getElementById('aiPanel').classList.contains('hidden'), href: document.getElementById('consultCsLink').href })""")
        check("AI 상담 → cs.aidodo.kr", ai["open"] and "cs.aidodo.kr" in ai["href"], ai)
        await page.click("#aiPanelX")

        await page.click("#railOpen"); await page.wait_for_timeout(250)
        await page.click("#railMy"); await page.wait_for_timeout(500)
        my = await page.evaluate("""() => ({ open: !document.getElementById('modalVeil').classList.contains('hidden'), link: (document.querySelector('#modalBox a.btn.primary') || {}).href || '', txt: document.getElementById('modalBox').innerText.slice(0,160) })""")
        check("MY(로그인 전) — 로그인 안내 + site=trade&next 링크", my["open"] and "cloud.aidodo.kr/account/?site=trade" in my["link"], my)
        await page.keyboard.press("Escape")

        # 5개국어
        for lg in ["en", "ja", "vi", "zh", "ko"]:
            await page.select_option("#langSelect", lg)
            await page.wait_for_timeout(350)
            d = await page.evaluate("""() => ({ h1: document.querySelector('h1').textContent.trim(), sw: document.documentElement.scrollWidth, iw: innerWidth, howto: document.querySelectorAll('#howto .howto-step').length, pool: document.getElementById('tickPool').textContent })""")
            check(f"5개국어 {lg}", d["h1"] == H1[lg] and d["sw"] <= d["iw"] and d["howto"] == 4, d)

        # PWA
        await page.wait_for_timeout(500)
        pwa = await page.evaluate("""async () => {
          const man = document.querySelector('link[rel="manifest"]');
          const r = man ? await fetch(man.href) : null; const m = r && r.ok ? await r.json() : null;
          const sw = await fetch('/sw.js'); const i1 = await fetch('/assets/icon-192.png'); const i2 = await fetch('/assets/icon-512.png'); const ap = await fetch('/assets/apple-touch-icon.png');
          const reg = 'serviceWorker' in navigator ? await navigator.serviceWorker.getRegistration() : null;
          return { ok: !!(r && r.ok), name: m && m.name, display: m && m.display, icons: m && (m.icons || []).length, sw: sw.status, i1: i1.status, i2: i2.status, ap: ap.status, reg: !!reg };
        }""")
        check("PWA — manifest·sw·아이콘·SW 등록", pwa["ok"] and pwa["name"] == "AIDODO Trade" and pwa["display"] == "standalone" and pwa["sw"] == 200 and pwa["i1"] == 200 and pwa["i2"] == 200 and pwa["ap"] == 200, pwa)
        await ctx.close()

        # 모바일 360 · 390
        for w, h in [(360, 780), (390, 844)]:
            mctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
            mp = await mctx.new_page()
            wire(mp, f"m{w}")
            await mp.goto(WEB, wait_until="domcontentloaded")
            await mp.wait_for_timeout(2200)
            m = await mp.evaluate("""() => ({ iw: innerWidth, sw: document.documentElement.scrollWidth, bsw: document.body.scrollWidth,
               toggle: getComputedStyle(document.querySelector('.rail-toggle')).display,
               fab: (() => { const r = document.getElementById('aiFab').getBoundingClientRect(); return {l: Math.round(r.left), r: Math.round(r.right), b: Math.round(r.bottom)}; })(), vw: innerWidth, vh: innerHeight })""")
            check(f"모바일 {w} — 넘침 0 · ☰ · AI 상담 화면 안", m["sw"] <= m["iw"] and m["bsw"] <= m["iw"] and m["toggle"] != "none" and m["fab"]["r"] <= m["vw"] and m["fab"]["b"] <= m["vh"] and m["fab"]["l"] >= 0, m)
            await mp.screenshot(path=os.path.join(OUT, f"trade-v2-{w}.png"))
            R["shots"].append(os.path.join(OUT, f"trade-v2-{w}.png"))
            await mp.click("#railOpen"); await mp.wait_for_timeout(300)
            rt2 = await mp.locator("#tradeRail").inner_text()
            check(f"모바일 {w} — ☰ 드로어 항목", all(k in rt2 for k in ["장터 호가창", "이용방법 4단계", "내 판크 만들기", "마이페이지 (MY)", "담당 본부 (외국인)", "AI 상담"]))
            if w == 360:
                await mp.screenshot(path=os.path.join(OUT, "trade-v2-360-drawer.png"))
                R["shots"].append(os.path.join(OUT, "trade-v2-360-drawer.png"))
            await mctx.close()

        await b.close()

    check("콘솔 에러 0", len(R["console_errors"]) == 0, R["console_errors"][:3])
    check("페이지 에러 0", len(R["page_errors"]) == 0, R["page_errors"][:3])
    check("HTTP 에러 0", len(R["http_errors"]) == 0, R["http_errors"][:3])
    R["ok"] = len(R["fail"]) == 0
    out = os.path.join("/workspace/work/trade-aidodo/.qa", "trade_v2_live_result.json")
    json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(("ALL_OK" if R["ok"] else "HAS_FAIL") + f" · {len(R['checks'])} checks · {out}")


asyncio.run(main())
