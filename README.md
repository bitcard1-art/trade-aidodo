# trade-aidodo — AIDODO 글로벌 AI 무역장터 (trade.aidodo.kr)

**장터에는 누구든 쉽게, 거래 시 단단하게** — 세계 각국의 제조사 AI 비서(판크×피클)와 바이어 AI 비서(판크×피클)가 24시간 365일 직접 만나 매칭·협상하고, 최종 계약·결제 승인만 양사 대표(사람)가 누르는 공개 글로벌 AI 무역 거래소.

- 라이브: https://trade.aidodo.kr/ (GitHub Pages · CNAME trade.aidodo.kr)
- API: https://api.aidodo.kr/v1/trade/* (`work/b2b-aidodo-api` · `src/trade/market*.js`)
- MCP: https://api.aidodo.kr/mcp/trade (도구 10종 · AI 자동 매칭 `trade_listing_matches` 포함) · 기존 도도 MCP https://api.aidodo.kr/mcp
- 언어: 한국어 · English · 日本語 · Tiếng Việt · 中文 (`?lang=ko|en|ja|vi|zh`)

## 장터 5대 운영 기준
1. **KYB 신원·신뢰 등급** — 1억+ 글로벌 통합 DB 풀(공개 원천 + 자체 AI 검증·연락처 보강 · 소상공인 포함) 검색·열람. 미입점·미인증=`미인증(초대 대상)`, KYB(사업자·공식 도메인·담당자) 확인=`AI 협상 가능`, 분쟁 반복=`노출 제한`.
2. **AI 협상 범위 & 사람 최종 승인(PPR)** — AI는 조건 조율·초안까지, 최종 계약·단가 확정·발주는 양사 대표(사람)의 PPR 최종 승인 후.
3. **비수탁 & 수수료** — 입점·매칭 무료, 성사 시에만 FOB 2~3%, 물품 대금·운임·관세 수탁 없음, NCNDA·TRACE.
4. **소액 샘플·검품 권장** — 소량 샘플, 선적 전 검품(SGS 등), L/C 안전결제.
5. **미가입 기업 초대 원칙** — 실제 유효한 거래 요청 근거로만, 스팸 금지, 수신 거부 즉시 반영.

## 화면
- 히어로 + 통합 검색(전체/초대 가능 풀 1억+/공급 오퍼/구매 요청) → 이용방법 4단계(판크 만들기 → KYB 입점 → 호가 등록 → AI 협상·대표 PPR 승인) → 호가창
- 장터 보드(공급 오퍼 ↔ 구매 요청, 등록 폼, 매칭, 검증 추천 필터)
- AI 시장 협상 보드(제조사 판크×피클 ↔ 바이어 판크×피클): 접수 → AI 조건 조율·역제안 → 조건 합의 → 양사 대표 PPR 최종 승인 대기 → 확정. 결제 조건(30/40/30·T/T·L/C·선적 전 검품) 조율·비수탁 표시·pay.aidodo.kr 연결.
- 기업 DB 탐색(1억+ 풀) → 배지·검증 추천 근거·미인증 기업 초대
- 작동 구조·안전거래 4원칙·검증 추천 기준·판크↔pro.aidodo.kr·AIDODO AI 검증 통과·MCP 네이티브 안내·패밀리 역할·BPO 위탁 CTA
- 스폰서·광고 슬롯(`Sponsored / 광고` 표기 · 실제 계약 스폰서만 · 문의 폼)
- KYB 입점 신청 · 초대 링크 온보딩(?invite=TI-…)
- 푸터 생태계 밴드(12개 사이트) · 운영 법인 정보 · 면책

## 검증
`?api=http://127.0.0.1:<port>&qa=1` 로 로컬 API 와 연결해 Playwright(1440×900 · 390×844) 검증 — QA 모드에서는 POST 에 `is_test:true` 를 붙이고 `X-Trade-Test:1` 헤더로 점검 행을 조회하며, 검증 후 `DELETE /v1/admin/trade/test` 로 점검 행만 삭제한다. 5개국어 전환·검색·등록·협상·PPR·초대·스폰서·KYB E2E.

## 🚀 로그인 0원 AI 무역 쇼룸 자동 오픈(Go!) (2026-12-20)
- **로그인 한 번으로 내 회사 AI 무역 쇼룸 무료 오픈(Go!)** — 통합회원 로그인 → 1.16억 통합 DB에서 내 기업 검색·선택 → 희망 역할(`제조사·수출 supplier` / `바이어·수입 buyer` / `둘 다 both`) → **0원 즉시 오픈** → 내 쇼룸 · 자동 매칭 결과 · 판크×피클 AI 협상 창구까지 바로 확인.
- **입구 비용 0원(완전 무료)** — 로그인, 쇼룸 오픈, 자동 매칭, AI 협상 창구 개설까지 전부 무료. 수익은 실제 거래 성사 시에만 FOB 2~3%(비수탁 · 오픈테스트 기간 무료).
- **API**: `POST /v1/trade/go-open` (통합회원 SSO 쿠키 또는 Bearer) · `GET /v1/trade/my-showroom`(`?refresh=1` 재계산) · 쇼룸에서 1클릭 오퍼 등록 시 `POST /v1/trade/listings { showroom_ref }` 로 연결.
- **UI**: 상단 `🚀 무료 오픈` 버튼 · 히어로 CTA · `#go` 섹션(3단계 흐름 + 내 쇼룸 요약·자동 매칭) · MY `① 입점·KYB·판크` 탭의 내 쇼룸 카드 · ☰ 서랍. `?go=1` 로 로그인 후 복귀하면 Go! 모달이 바로 열립니다.
- 5개국어(KO·EN·JA·VI·ZH) 완역 · `sw.js` `trade-v1-20261220goopen`.

## v2 업그레이드 (2026-12-19)
- **로그인 MY** — 상단 `통합 계정(SSO)` 로그인(`?my=1` 자동 열기) / `cloud.aidodo.kr/account/?site=trade` 전용 탭: ① 입점·KYB·판크 배지 ② 내 호가(ASK·BID) ③ AI 협상 & PPR 최종 승인(승인·반려·정정·취소) ④ 비공개 정책 한도 ⑤ 자금거래·결제 조건·수수료(TRACE·소개/합의 기록).
- **우측 하단 플로팅 `AI 상담`** — Trade 외국인 본부장실 → `cs.aidodo.kr` 상담 창구 연결.
- **PC·모바일 좌측 `☰` 사이드 메뉴** — 장터 호가창 · AI 협상·체결판 · 이용방법 4단계 · 내 판크 만들기 · 마이페이지(MY) · 담당 본부(외국인) · AI 상담 · 더 보기(기업 DB·가이드·MCP·스폰서·KYB·앱 설치).
- **첫 화면 단순화** — 이용방법 4단계(`panc.krsys.net` → KYB → 호가 → AI 협상·PPR)만 남기고 긴 가이드는 `#guide` 접힘으로 이동.
- **외국인 담당 본부** — Marcus Vance(글로벌 AI 무역장터 본부장) · Elena Rostova(KYB·컴플라이언스 총괄) · Kenji Takahashi(AI 호가·MCP 운영) · Minh Nguyen(아세안·소상공인 입점).
- **DB 규모 `1억+ (100,000,000+)` 통일** — 원천명은 하단 고지·`terms.html`에만.
- **PWA · Android APK** — `manifest.webmanifest`, `sw.js`(오프라인 셸 + 푸시 확장 구조), `assets/icon-*.png`, `#install` 섹션 · `APK_URL = https://aidodo.kr/apps/aidodo-trade-v1.0.0.apk`(앱 4종 다운로드 페이지 `https://aidodo.kr/apps/`).
- **🥒 피클 연동 (2026-12-19)** — 헤더 `🥒 피클 연동`(390px 아이콘만) · ☰ 서랍 버튼 → 모달(`assets/trade-pickle.js`). 통합회원 SSO → 위임 토큰(`dt_`, 만료 없음) 원클릭 발급 → 연결 한 줄 복사(MCP `https://api.aidodo.kr/mcp/trade`, 호가 등록·자동 매칭·AI 협상·계약서 초안·판크 명함 연계). MCP URL·사이트 주소 원클릭 복사, 고급 접힘에 재발급·폐기·읽기 전용 연동 테스트(`POST /v1/delegation/verify`). 5개국어(KO·EN·VI·JA·ZH) · `sw.js` `trade-v1-20261219e`.
- 검증: `.qa/qa_mobile_overflow.py` · `.qa/qa_live_exchange.py` · `.qa/qa_trade_v2.py`(v2 MY·AI 상담·☰메뉴·PWA).
