import json, os, urllib.request, urllib.error

ADMIN = os.environ["PLATFORM_ADMIN_KEY"]

body = {
    "employee_id": "d10:오태훈",
    "key": "trade:mobile-lock-video-b49da16",
    "title": "트레이드 모바일 화면 고정(확대·좌우 밀림 차단) + 메인 BUYDESK 영상 제거(/buydesk/ 전용) — 삼성 인터넷 제보 #148978",
    "kind": "dev",
    "status": "done",
    "how": (
        "2026-12-28 사용자 제보: 안드로이드 삼성 인터넷에서 trade.aidodo.kr 이 좌우로 잘리고 확대됨 — ☰ 왼쪽 반 잘림·'안내문 전문 보기'·LIVE 바 좌우 밀림(캡처 attachments/2026-12-28/15964-7cde720aa93d434ab0dad301e3a851f6.jpg). "
        "같은 날 추가 지시 #148978 \"BUYDESK(바이데스크) 쪽만, 그 페이지만 영상이 올라가야 하는데 두 군데가 다 올라가 있잖아.\" "
        "DODO HADES 규칙대로 04_DEPENDENCY_MAP.md 영향도 확인(프런트 work/trade-aidodo 단독 — kamf·dodotalk·b2b-aidodo-api 무변경). "
        "먼저 Playwright 360/390/412 실측: 레이아웃 넘침은 0(documentElement.scrollWidth==innerWidth, /·/?mode=domestic·/buydesk/)이고 LIVE 통계 바 .ticker-track 만 내부 가로 스크롤(scrollWidth 507 > clientWidth 261@360) — "
        "삼성 인터넷 확대(핀치·더블탭·입력창 포커스 자동 확대·사이트별 확대 배율 기억)로 화면이 잘린 상태로 판정. "
        "work/trade-aidodo/index.html · buydesk/index.html · 404/privacy/terms/safety/kr/ai-trade-guide 서브페이지: "
        "(1) viewport meta width=device-width, initial-scale=1, minimum-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover 로 잠금, "
        "(2) html/body width·max-width 100%, overflow-x:hidden→clip, overscroll-behavior-x:none, touch-action:pan-y, 내부 가로 스크롤(.code·.my-tabs·.pk-card·.om-body·.modal-box·.ticker-track)만 pan-x pan-y 유지, "
        "(3) 헤더·모드 스위치·원산지 안내 바·LIVE 통계 바 min-width:0/max-width:100% + LIVE 통계 바는 ≤760px 에서 가로 스크롤 대신 줄바꿈(.ticker-track flex-wrap:wrap, .ticker-inner height:auto)으로 5개 항목을 전부 화면 안에(내부 넘침 0px), "
        "(4) 모바일 입력창 input/select/textarea font-size:16px, "
        "(5) 스크립트 gesturestart/gesturechange·두 손가락 touchmove·dblclick preventDefault + pageshow/visibilitychange 때 viewport 메타 재적용(기억된 확대 배율 1로 복귀), "
        "(6) sw.js VERSION trade-v1-20261228mobilelock1 + register updateViaCache:'none' + controllerchange 시 1회 새로고침(기존 폰 캐시 즉시 갱신), "
        "(7) 메인 index.html 에서 BUYDESK 소개 영상 섹션(#buydesk-video, <video id=bdvVideo>, bdvid CSS) 제거 — 영상은 /buydesk/ #video 전용 유지, ☰ 서랍 'BUYDESK 소개 영상' 링크는 /buydesk/#video 로 변경. "
        "커밋 b49da16 → origin/main 푸시 → GitHub Pages 라이브 반영(서빙 HTML 에 user-scalable=no·sw.js mobilelock1·메인 <video> 0 확인)."
    ),
    "result": (
        "라이브 실측(2026-12-28 21:0x KST · https://trade.aidodo.kr/ Playwright is_mobile) .qa/qa_mobile_lock.py **110/110 PASS**: "
        "360/390/412 × (/ 글로벌 · /?mode=domestic · /buydesk/) documentElement.scrollWidth==body.scrollWidth==innerWidth, 잘린 요소 0, "
        "헤더·모드 스위치·원산지 안내 바·LIVE 통계 바 내부/외부 가로 넘침 0px(모바일에서 .ticker-track scrollWidth==clientWidth), "
        "viewport 확대 잠금 meta·overflow-x clip·touch-action pan-y·overscroll-behavior-x none·입력창 16px·두 손가락 touchmove/dblclick 기본동작 취소 True, 콘솔 에러 0·pageerror 0. "
        "영상: 메인 / 에 <video> 0 · #buydesk-video 0 · .bdvid 0 · buydesk-sales mp4 참조 0, ☰ 서랍 'BUYDESK 소개 영상' href=/buydesk/#video(실제 클릭 → /buydesk/#video 이동·영상 섹션 화면 안 PASS), "
        "/buydesk/ #video 에 video#bdVideo 정상 표시(source 2·poster·controls·폭 390 화면 안). 서브페이지 404/privacy/terms/ai-trade-guide 360/390 넘침 0·viewport 잠금 PASS. "
        "회귀: 기존 .qa/qa_mobile_overflow.py 46/46 PASS(스테일 셀렉터 .brand-mark → .aidodo-brand-img 보정, 서랍 닫기는 .rail-x/#railVeil 클릭으로 보정). "
        "캡처 downloads/trade-mobile-lock-390-top-live.png · trade-mobile-lock-390-domestic-live.png · trade-mobile-lock-buydesk-video-390-live.png · 결과 JSON work/trade-aidodo/.qa/qa_mobile_lock_live_result.json."
    ),
    "visibility": "internal",
    "is_test": False,
    "collab_divisions": ["d10"],
    "share": {
        "knowhow": (
            "모바일 브라우저에서 페이지가 좌우로 잘려 보일 때: 먼저 Playwright 로 scrollWidth vs innerWidth 를 재서 레이아웃 넘침인지 확인한다. "
            "넘침이 0이고 내부 스크롤러 하나(.ticker-track)만 넘치면 CSS 폭 버그가 아니라 사용자 확대(핀치·더블탭·입력창 포커스·사이트별 배율 기억)다. "
            "해결: viewport meta maximum-scale=1·minimum-scale=1·user-scalable=no + html/body overflow-x:clip·overscroll-behavior-x:none·touch-action:pan-y(내부 가로 스크롤러만 pan-x pan-y) + gesturestart/두 손가락 touchmove preventDefault + 입력창 16px + mobile 줄바꿈으로 내부 가로 넘침 0. "
            "배포 후 sw.js VERSION 을 올리고 controllerchange에서 1회 reload. 한 페이지에만 있어야 할 섹션(영상)은 메인의 섹션·CSS·앵커 링크를 함께 지우고 서랍 링크는 대상 페이지 앵커(/buydesk/#video)로 바꾼다 — "
            "같은 [data-rail-close] 일괄 클릭 QA 는 외부 링크로 이동하니 닫기 버튼만 클릭하게 고쳐야 한다."
        ),
        "caution": (
            "touch-action:pan-y + maximum-scale=1 은 접근성상 확대를 막는다 — 사용자 제보가 '화면고정' 요청이라 적용했지만 접근성 화면 생기면 별도 판단. "
            "select 를 16px 로 올리면 헤더 언어 선택(KO) 폭이 커지니 360px 헤더 줄바꿈을 반드시 재검증. "
            "메인 index.html 의 bdv* i18n 키는 미사용으로 남아 있음(정리 시 I18N JSON 손상 주의)."
        ),
        "follow_up": "실기기(안드로이드 삼성 인터넷)에서 trade.aidodo.kr 새로고침 후 화면 고정·확대 안 됨 확인, /buydesk/ 영상 재생·☰ 서랍 'BUYDESK 소개 영상' 이동 확인 권장.",
    },
}

req = urllib.request.Request(
    "https://api.aidodo.kr/v1/dodo/worklog",
    data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
    method="POST",
    headers={"content-type": "application/json", "X-Admin-Key": ADMIN, "Origin": "https://aidodo.kr"},
)
try:
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.loads(r.read().decode())
        print("HTTP", r.status, "ok:", d.get("ok"), "trace_log_id:", d.get("trace_log_id"), "trace_ref:", d.get("trace_ref"), "dup:", d.get("duplicate"))
        json.dump(d, open("/workspace/work/trade-aidodo/.qa/trace_mobile_lock_created.json", "w"), ensure_ascii=False, indent=1)
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode()[:1200])
