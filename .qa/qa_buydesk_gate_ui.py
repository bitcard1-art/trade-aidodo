# -*- coding: utf-8 -*-
"""운영(non-test) 회사 UI 게이트 라이브 점검 — 가입 → 잠금 배너/잠금 카드 → 국세청 불일치 → 잠금 유지 → 정리"""
import asyncio, os, json, random, urllib.request
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.libs/ext/usr/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
CHROME = "/workspace/tools/chrome-headless-shell-linux64/chrome-headless-shell"
ADMIN = os.environ["PLATFORM_ADMIN_KEY"]
R = {"checks": [], "fail": [], "evidence": {}}
def check(name, cond, detail=""):
    R["checks"].append({"name": name, "ok": bool(cond), "detail": str(detail)[:500]})
    if not cond: R["fail"].append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(detail)[:400]))

def admin_delete(refs):
    req = urllib.request.Request("https://api.aidodo.kr/v1/admin/trade-bpo/test?refs=" + refs, method="DELETE", headers={"X-Admin-Key": ADMIN})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

SCAN = """() => { const vw = window.innerWidth; const sw = document.documentElement.scrollWidth, bsw = document.body.scrollWidth; return {vw, sw, bsw}; }"""

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", is_mobile=True, has_touch=True)
        page = await ctx.new_page()
        errs = []; page.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await page.goto("https://trade.aidodo.kr/buydesk/?t=" + os.urandom(4).hex(), wait_until="domcontentloaded")
        await page.wait_for_function("() => { const el = document.getElementById('modeChip'); return !!el && el.innerText.indexOf('확인 중') < 0; }", timeout=20000)
        try:
            biz = "5" + "".join(str(random.randint(0, 9)) for _ in range(9))
            await page.click('.bd-tab[data-tab-go="0"]'); await page.wait_for_timeout(400)
            await page.fill("#fName", "게이트 UI 점검(주)"); await page.fill("#fBiz", biz); await page.fill("#fCeo", "점검대표")
            await page.fill("#fOpen", "2020-01-02"); await page.fill("#fContact", "점검담당"); await page.fill("#fEmail", "buydesk-gate-ui@example.com")
            async with page.expect_response(lambda r: r.url.split("?")[0].endswith("/v1/trade-bpo/companies") and r.request.method == "POST", timeout=30000) as ri:
                await page.click("#actSaveSignup")
            sj = await (await ri.value).json()
            co = sj.get("company") or {}
            ref = co.get("company_ref") or ""; R["evidence"]["company_ref"] = ref
            R["evidence"]["verify_gate_signup"] = sj.get("verify_gate")
            await page.wait_for_timeout(900)
            banner = await page.evaluate("() => { const el = document.getElementById('verifyLockBanner'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; }")
            check("UI1 가입 직후(미확인 운영 회사) ① 탭에 국세청 확인 대기 배너", "국세청 사업자등록정보 확인 대기" in banner and "②~⑦" in banner, banner)
            await page.click('.bd-tab[data-tab-go="2"]'); await page.wait_for_timeout(700)
            lock = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
            check("UI2 잠금 상태에서 ③ 탭 → '국세청 사업자등록정보 확인이 필요합니다' + 운영 요청·발주 잠김 안내 + ① 이동 버튼", "국세청 사업자등록정보 확인이 필요합니다" in lock and "운영 요청·발주가 잠겨 있습니다" in lock and "① 가입·사업자 확인으로 이동" in lock and "구매 요청 등록" not in lock, lock[:300])
            sc = await page.evaluate(SCAN); check("UI3 잠금 카드 390px 가로 넘침 0", sc["sw"] <= sc["vw"] and sc["bsw"] <= sc["vw"], sc)
            await page.screenshot(path="/workspace/work/trade-aidodo/.qa/shots/buydesk-gate-locked-390.png")
            await page.click('#wsPanel [data-tab-go="0"]'); await page.wait_for_timeout(700)
            async with page.expect_response(lambda r: "/verify" in r.url and r.request.method == "POST", timeout=40000) as vi:
                await page.click("#actVerify")
            vj = await (await vi.value).json()
            await page.wait_for_timeout(700)
            R["evidence"]["verify"] = {"status": vj.get("verify_status"), "available": vj.get("available"), "gate": vj.get("verify_gate"), "operational_locked": vj.get("operational_locked")}
            check("UI4 국세청 확인(가상 사업자번호) → mismatch · verify_gate.locked true · operational_locked true", vj.get("verify_status") == "mismatch" and (vj.get("verify_gate") or {}).get("locked") is True and vj.get("operational_locked") is True, R["evidence"]["verify"])
            await page.click('.bd-tab[data-tab-go="1"]'); await page.wait_for_timeout(600)
            lock2 = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
            check("UI5 불일치 후 ② 탭 잠금 — 불일치 사유 문구 표시", "일치하지 않습니다" in lock2 and "운영 요청·발주가 잠겨 있습니다" in lock2, lock2[:240])
            # 불일치 상태에서 ① 탭 [가입 저장] 재시도는 이미 연결 상태 안내(연결 후에는 가입 저장 불가) — 새로고침 후에도 잠금 유지
            await page.reload(wait_until="domcontentloaded"); await page.wait_for_timeout(1200)
            await page.click('.bd-tab[data-tab-go="3"]'); await page.wait_for_timeout(600)
            lock3 = await page.evaluate("() => document.getElementById('wsPanel').innerText.replace(/\\s+/g,' ').trim()")
            check("UI6 새로고침 후에도 잠금 유지(저장된 verify_gate 사용)", "국세청 사업자등록정보 확인이 필요합니다" in lock3, lock3[:200])
            check("UI7 pageerror 0", not errs, errs[:3])
            R["evidence"]["cleanup"] = admin_delete(ref)
            check("UI8 점검 회사 정리", R["evidence"]["cleanup"].get("removed", {}).get("companies") == 1, R["evidence"]["cleanup"])
        finally:
            await ctx.close(); await b.close()
    R["ok"] = not R["fail"]
    print("RESULT:", len(R["checks"]) - len(R["fail"]), "/", len(R["checks"]), "PASS", "" if R["ok"] else "FAIL: " + " | ".join(R["fail"]))
    print("EVIDENCE", json.dumps(R["evidence"], ensure_ascii=False))
    json.dump(R, open("/workspace/work/trade-aidodo/.qa/gate_ui_probe_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
asyncio.run(main())
