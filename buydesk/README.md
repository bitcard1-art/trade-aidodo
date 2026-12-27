# BUYDESK 구매 BPO (trade.aidodo.kr/buydesk/) — 1단계 프론트

- 정본 기획: `downloads/buydesk-bpo-plan-20261227.md` · 병원 템플릿: `downloads/buydesk-clinic-plan-20261227.md`
- 한 줄 정의: **기업의 구매담당 직원 1명 역할을 판크 명함 + AI 사전 조율로 대신하는 월 정액 구매 BPO**
- 첫 화면 2입구: `trade.aidodo.kr/` 최상단 `#entry` — `BUYDESK 구매 BPO`(→ `/buydesk/`) / `글로벌 무역장터`(→ `#market`, 기존 화면 그대로 보존).

## 이 파일이 하는 일
- 랜딩·가격: 한 줄 정의 · 3등급(베이직 49만 / 스탠다드 99만 / 프로 199만 원 · VAT 별도 · [협의 예정]) · 파일럿 조건(첫 달 49만 정식 전환 시 차감 · 세팅비 0원 · 자동갱신 없음 · 해지해도 기록은 기업 소유) · `시작하기 →` 버튼(히어로 상단 + 가격표 아래) · 비수탁 고지.
- 워크스페이스 7단계(단일 HTML · localStorage `buydesk_ws_v1`):
  1. 셀프 가입 + 국세청 사업자번호 확인(사업자등록번호·대표자명·개업일자)
  2. 판크 구매 기준 세팅 — **기준 세팅 마법사**(업종 템플릿: 일반 기업 / 제조·유통 기업 / **병원(피부·성형·모발·동물) 구매담당 템플릿**) · 한도 · 금지 거래처 · PPR 3구간
  3. 구매 요청 등록(BD-…)
  4. 견적 비교표(과거 단가 대비 · 추천 근거 · 금지 거래처 자동 제외)
  5. 승인/반려 — **사람 전용**
  6. 발주·납품 확인 — 비수탁 기록(대금은 기업이 공급사에 직접 결제)
  7. TRACE 이력 타임라인(append-only)

## 백엔드 연동 (/v1/trade-bpo/*)
`GET {API_BASE}/v1/trade-bpo/health` 가 200·`ok`이면 `live`, 아니면(404 포함) **`시연 체험 모드`**(화면 상단·워크스페이스에 표시, 모든 입력은 이 브라우저 localStorage에만 저장).

백엔드 1단계 핸드오프(`handoffs/⚙️-buydesk-구매-bpo-1단계-백엔드-mcp-mcp-trade`)의 경로에 맞춰 호출합니다.
- `POST /v1/trade-bpo/companies` — 셀프 가입
- `POST /v1/trade-bpo/companies/:id/verify` — 국세청 진위확인 (미배포 시 기존 공용 `POST /v1/kamf/biz/verify` 로 실제 국세청 확인을 시도하고 그 경로를 화면에 표시)
- `GET/PUT /v1/trade-bpo/companies/:id/policy` — 판크 구매 기준
- `POST/GET /v1/trade-bpo/requests` · `GET/POST /v1/trade-bpo/requests/:id/quotes`
- `POST /v1/trade-bpo/requests/:id/approve` — 승인/반려(사람)
- `POST /v1/trade-bpo/requests/:id/order` · `POST /v1/trade-bpo/requests/:id/delivery`
- `GET /v1/trade-bpo/trace?request_id=`

`live` 모드에서 호출이 실패하면 화면을 막지 않고 해당 동작을 시연 체험(로컬)으로 이어서 기록합니다.
MCP 도구(접수·조회만, 승인·발주·기준 변경 없음): `trade_bpo_submit_request` · `trade_bpo_check_status` · `trade_bpo_list_requests` · `trade_bpo_get_policy`.

## 검증
`python3 .qa/qa_buydesk.py --base http://127.0.0.1:8199` (로컬) / `--base https://trade.aidodo.kr` (라이브)
- 360×800 · 390×844 · 412×915 · 1440×900 — `scrollWidth <= innerWidth`(0px) · 잘린 요소 0건 · CLS < 0.05 · pageerror 0 · 금지 정보 0건.
- 스크린샷: `downloads/buydesk-home-390.png` · `buydesk-landing-390.png` · `buydesk-workspace-390.png`
