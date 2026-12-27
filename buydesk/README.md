# BUYDESK 구매 BPO (trade.aidodo.kr/buydesk/) — 1단계 프론트

- 정본 기획: `downloads/buydesk-bpo-plan-20261227.md` · 병원 템플릿: `downloads/buydesk-clinic-plan-20261227.md`
- 한 줄 정의: **기업의 구매담당 직원 1명 역할을 판크 명함 + AI 사전 조율로 대신하는 월 정액 구매 BPO**
- 첫 화면 2입구: `trade.aidodo.kr/` 최상단 `#entry` — `BUYDESK 구매 BPO`(→ `/buydesk/`) / `글로벌 무역장터`(→ `#market`, 기존 화면 그대로 보존).

## 이 파일이 하는 일
- 랜딩·가격: 한 줄 정의 · 3등급(베이직 49만 / 스탠다드 99만 / 프로 199만 원 · VAT 별도 · [협의 예정]) · 파일럿 조건(첫 달 49만 정식 전환 시 차감 · 세팅비 0원 · 자동갱신 없음 · 해지해도 기록은 기업 소유) · `시작하기 →` 버튼(히어로 상단 + 가격표 아래) · 비수탁 고지.
- 워크스페이스 7단계(단일 HTML · localStorage `buydesk_ws_v1`):
  1. 셀프 가입 + 국세청 사업자번호 확인(사업자등록번호·대표자명·개업일자) + 발급 토큰으로 연결
  2. 판크 구매 기준 세팅 — **기준 세팅 마법사**(업종 템플릿: 일반 기업 / 제조·유통 기업 / **병원(피부·성형·모발·동물) 구매담당 템플릿**) · 한도 · 금지 거래처 · PPR 3구간
  3. 구매 요청 등록(BR-…)
  4. 견적 비교표(과거 단가 대비 · 추천 근거 · 금지 거래처 자동 제외 · 견적 등록)
  5. 승인/반려 — **사람 전용**
  6. 발주·납품 확인 — 비수탁 기록(대금은 기업이 공급사에 직접 결제)
  7. TRACE 이력 타임라인(append-only · 서버 해시 체인 검증)

## 백엔드 연동 (/v1/trade-bpo/* — 계약 정본 `work/b2b-aidodo-api/docs/TRADE-BPO.md`)
`GET {API_BASE}/v1/trade-bpo/health` 가 200·`ok`이면 **live**: 상단 배지가 초록 **`서버 연결됨 (Storage)`**(health `store.mode` 값: storage → Storage, supabase → Supabase …)로 바뀝니다. 아니면(404 포함) 노란 **`시연 체험 모드`**(모든 입력은 이 브라우저 localStorage에만 저장).

- **인증 헤더**: 가입 응답의 `member_token`(또는 `company_key`)을 localStorage(`buydesk_ws_v1` → `company.token`)에 저장하고 모든 요청에 `X-Trade-BPO-Token` 으로 보냅니다. 토큰이 없으면(가입 전) 워크스페이스는 이 브라우저 시연으로 동작합니다.
- **① 셀프 가입** `POST /companies` — body `{ name, biz_no, ceo_name, open_date, contact_name, contact_email, owner_name, owner_email, plan }` → 201 `{ company, member(owner), member_token, company_key, panc_card, subscription, policy, policy_version }`. 409 `company_exists`/400 `fields` 는 화면에 그대로 표시. 이미 발급된 토큰은 `GET /companies/me` 로 연결.
- **① 국세청 확인** `POST /companies/:id/verify` → `{ available, verified, verify_status: verified|mismatch|manual_review, business, notice }` (미가동 시 `available:false, verify_status:'manual_review'`).
- **② 기준** `GET/PUT /companies/:id/policy` — `auto_max_krw` ↔ ① 바로 처리, `coordinate_max_krw` ↔ ② 조율해서 처리, `forbidden_vendors[{name,biz_no?,reason?}]` ↔ 금지 거래처. PUT 응답 `changed/unchanged · policy_version · previous_version · panc_card` 반영, `read_only` 면 조회 전용. 업종 템플릿은 폼에만 채우고 [4) 기준 저장]이 서버 PUT.
- **③ 요청** `POST /requests` — body `{ item_name, quantity, unit, title, estimated_amount_krw(=예산), spec(=요구사항), needed_by(=희망 납기), source:'web', idempotency_key }` → `{ item(request_ref BR-…, ppr_zone…), approval, latest_approval, ppr_zone, ppr_zone_label }`. 목록은 `GET /requests?limit=100`(최신순 → 화면은 오래된 순으로 뒤집어 저장).
- **④ 견적** `GET /requests/:id/quotes` → `{ request, status, ppr_zone, comparison{ quotes[]{quote_ref, supplier_name, unit_price_krw, quantity, amount_krw, lead_time_days, recommended, rank, reasons[]}, excluded[], summary, past_purchases[] }, latest_approval, order }` 를 비교표 카드·제외 목록·PPR 구간으로 매핑. `POST /requests/:id/quotes` body `{ supplier_name, unit_price_krw, quantity, lead_time_days, notes, source:'manual' }` → 201 `{ item, excluded, excluded_reason, warning, request, comparison }`, 409 `duplicate_quote`. 금지 거래처는 저장하되 `excluded:true` → 제외 목록 표시.
- **⑤ 승인/반려** `POST /requests/:id/approve` body `{ decision:'approved'|'rejected', quote_id(quote_ref), note }`. 승인자는 토큰의 멤버(대표)로 서버가 확인 → 403 `forbidden_role` / `owner_required`, 409 `quote_required` / `quote_excluded` / `approval_not_required` / `not_approvable` 메시지를 그대로 표시. auto 구간은 접수 즉시 `auto_approved` → "✓ 자동 승인(바로 처리)".
- **⑥ 발주·납품** `POST /requests/:id/order` body `{ quote_id, purchase_order_no }` → 201 `{ order(order_ref BO-…), request, non_custodial:true, custody:'none', notice }` · `POST /requests/:id/delivery` body `{}` → `{ order, request, delivery_status: delivered|issue }`. 정산 기록 API 는 없음(비수탁 — 대금은 기업이 공급사에 직접 결제) → 서버 연결 상태에서는 정산 버튼을 표시하지 않음.
- **⑦ TRACE** `GET /trace?limit=300` → `{ events[], count, chain{ valid, checked_events, head_seq, head_hash, broken_at }, append_only:true }` — 이벤트 유형·요약·행위자와 해시 체인 검증 배지 표시.
- 서버가 오류를 돌려주면(4xx/5xx) 그 메시지를 화면에 표시하고 **가짜로 성공 기록하지 않습니다**. 서버 연결 전(live + 토큰 없음)이나 시연 체험 모드에서는 이전과 같은 로컬 시연 흐름이 동작합니다.
- MCP 도구(접수·조회만, 승인·발주·기준 변경 없음): `trade_bpo_submit_request` · `trade_bpo_check_status` · `trade_bpo_list_requests` · `trade_bpo_get_policy`.

## 검증
- 레이아웃·시연 흐름: `python3 .qa/qa_buydesk.py --base http://127.0.0.1:8199` (로컬) / `--base https://trade.aidodo.kr` (라이브) — 360×800 · 390×844 · 412×915 · 1440×900 — 가로 넘침 0px · 잘린 요소 0건 · CLS < 0.05 · pageerror 0 · 금지 정보 0건.
- 실서버 연결 E2E: `python3 .qa/qa_buydesk_live.py --base https://trade.aidodo.kr` — `서버 연결됨 (Storage)` 배지 → 셀프 가입(요청 body 에 `is_test:true` 를 붙여 **점검 행으로만** 생성) → 국세청 확인 → 기준 저장(금지 거래처) → 요청 → 견적 3건(금지 거래처 자동 제외·중복 409) → 승인 → 발주 → 납품 → TRACE 해시 체인 → 자동 승인(auto) 요청 → requester 승인 403 → 360/390/412/1440 넘침 0. 스크린샷 `downloads/buydesk-connected-390.png` 등.
- 점검 회사(`is_test:true`)는 공개 카운트에서 빠지며 관리자가 `DELETE /v1/admin/trade-bpo/test?refs=BC-…` 로 정리합니다.
- 스크린샷: `downloads/buydesk-home-390.png` · `buydesk-landing-390.png` · `buydesk-workspace-390.png` · `buydesk-connected-390.png`
