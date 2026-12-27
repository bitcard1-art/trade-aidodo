// BUYDESK 뮤즈 4건 교차검증 보강 — 라이브 API E2E (게이트 · 사전 자동 승인 vs 견적 기준 확정 · quote.selected)
const BASE = "https://api.aidodo.kr";
const ADMIN = process.env.PLATFORM_ADMIN_KEY;
const out = { checks: [], fail: [], evidence: {} };
function check(name, cond, detail) { out.checks.push({ name, ok: !!cond, detail }); if (!cond) out.fail.push(name); console.log((cond ? "PASS " : "FAIL ") + name + (cond ? "" : " :: " + JSON.stringify(detail))); }
async function call(method, path, { body, token, admin } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["X-Trade-BPO-Token"] = token;
  if (admin) headers["X-Admin-Key"] = ADMIN;
  const res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  let data = null; try { data = await res.json(); } catch {}
  return { status: res.status, data };
}
const rnd = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 10)).join("");
const signupBody = (name, biz, isTest) => ({ name, biz_no: biz, ceo_name: "점검대표", open_date: "2020-01-02", contact_name: "점검담당", contact_email: "buydesk-muse4-qa@example.com", owner_name: "점검대표", owner_email: "buydesk-muse4-qa@example.com", plan: "pilot", is_test: isTest });

// ── A. 운영 회사 국세청 확인 게이트 ──
const a = await call("POST", "/v1/trade-bpo/companies", { body: signupBody("게이트 교차검증(주)", "7" + rnd(9), false) });
check("A1 운영 회사 가입 201 · verify_gate.locked true · pending_verify", a.status === 201 && a.data?.verify_gate?.locked === true && a.data?.verify_gate?.state === "pending_verify", { s: a.status, g: a.data?.verify_gate });
const atok = a.data?.member_token, aref = a.data?.company?.company_ref, aid = a.data?.company?.id;
const aReq1 = await call("POST", "/v1/trade-bpo/requests", { token: atok, body: { item_name: "점검 품목", quantity: 1, estimated_amount_krw: 100000 } });
check("A2 미확인 운영 회사 구매 요청 → 403 verify_required", aReq1.status === 403 && aReq1.data?.error === "verify_required", { s: aReq1.status, e: aReq1.data?.error, m: aReq1.data?.message });
const aVer = await call("POST", `/v1/trade-bpo/companies/${aid}/verify`, { token: atok, body: {} });
check("A3 국세청 확인(가상 사업자번호) → available true · mismatch · verify_gate.locked true · operational_locked true", aVer.status === 200 && aVer.data?.available === true && aVer.data?.verify_status === "mismatch" && aVer.data?.verify_gate?.locked === true && aVer.data?.operational_locked === true, { s: aVer.status, vs: aVer.data?.verify_status, g: aVer.data?.verify_gate, ol: aVer.data?.operational_locked });
const aReq2 = await call("POST", "/v1/trade-bpo/requests", { token: atok, body: { item_name: "점검 품목", quantity: 1, estimated_amount_krw: 100000 } });
check("A4 불일치 후에도 구매 요청 403 verify_required", aReq2.status === 403 && aReq2.data?.error === "verify_required", { s: aReq2.status, e: aReq2.data?.error });
const aTr = await call("GET", "/v1/trade-bpo/trace", { token: atok });
const aFailed = (aTr.data?.events || []).filter((e) => e.event_type === "company.verify_failed");
check("A5 TRACE 에 company.verify_failed(reason mismatch) + chain.valid true", aFailed.length === 1 && aFailed[0]?.payload?.reason === "mismatch" && aTr.data?.chain?.valid === true, { failed: aFailed.length, reason: aFailed[0]?.payload?.reason, valid: aTr.data?.chain?.valid, types: (aTr.data?.events || []).map((e) => e.event_type) });
out.evidence.gate = { company_ref: aref, verify_status: aVer.data?.verify_status, gate: aVer.data?.verify_gate, blocked_error: aReq1.data?.error, verify_failed_summary: aFailed[0]?.summary };
// cleanup A (refs — 테스트가 만든 회사만 즉시 정리)
const aClean = await call("DELETE", `/v1/admin/trade-bpo/test?refs=${encodeURIComponent(aref || "")}`, { admin: true });
check("A6 게이트 점검 회사 정리(관리자 refs)", aClean.status === 200 && aClean.data?.removed?.companies === 1, { s: aClean.status, removed: aClean.data?.removed });

// ── B. is_test 점검 회사: 사전 자동 승인(예산 기준) vs 견적 기준 확정 + quote.selected ──
const b = await call("POST", "/v1/trade-bpo/companies", { body: signupBody("자동승인 교차검증(주)", "6" + rnd(9), true) });
check("B1 is_test 점검 회사 가입 201 · verify_gate.locked false", b.status === 201 && b.data?.verify_gate?.locked === false, { s: b.status, g: b.data?.verify_gate });
const btok = b.data?.member_token, bref = b.data?.company?.company_ref, bid = b.data?.company?.id;
const bReq = await call("POST", "/v1/trade-bpo/requests", { token: btok, body: { item_name: "복사용지", quantity: 10, estimated_amount_krw: 200000 } });
const bItem = bReq.data?.item || {}, bAp = bReq.data?.approval || {};
check("B2 auto 요청 201 — status approved · approved_amount_krw null · approval '사전 자동 승인(예산 기준)' · amount_basis estimated_amount · amount 200,000", bReq.status === 201 && bItem.ppr_zone === "auto" && bItem.status === "approved" && bItem.approved_amount_krw === null && bAp.decision === "auto_approved" && bAp.decision_label === "사전 자동 승인(예산 기준)" && bAp.amount_basis === "estimated_amount" && bAp.amount_krw === 200000, { s: bReq.status, item: { zone: bItem.ppr_zone, status: bItem.status, amt: bItem.approved_amount_krw }, ap: bAp });
const bQuote = await call("POST", `/v1/trade-bpo/requests/${bItem.id}/quotes`, { token: btok, body: { supplier_name: "가나오피스", unit_price_krw: 19000, quantity: 10, lead_time_days: 3 } });
check("B3 견적 등록 201 (190,000원) — 승인 금액은 아직 null", bQuote.status === 201 && bQuote.data?.item?.amount_krw === 190000 && bQuote.data?.request?.approved_amount_krw === null, { s: bQuote.status, amt: bQuote.data?.item?.amount_krw, reqAmt: bQuote.data?.request?.approved_amount_krw });
const bSel = await call("POST", `/v1/trade-bpo/requests/${bItem.id}/select-quote`, { token: btok, body: { quote_id: bQuote.data?.item?.quote_ref } });
check("B4 견적 선택 200 — approved_amount_krw 190,000(견적 금액) · basis quote · selected_quote_ref", bSel.status === 200 && bSel.data?.changed === true && bSel.data?.approved_amount_krw === 190000 && bSel.data?.item?.approved_amount_krw === 190000 && bSel.data?.item?.approved_amount_basis === "quote" && bSel.data?.selected_quote_ref === bQuote.data?.item?.quote_ref, { s: bSel.status, amt: bSel.data?.approved_amount_krw, basis: bSel.data?.item?.approved_amount_basis });
const bTr1 = await call("GET", `/v1/trade-bpo/trace?request_id=${encodeURIComponent(bItem.request_ref)}`, { token: btok });
const bTypes1 = (bTr1.data?.events || []).map((e) => e.event_type);
const bAutoEv = (bTr1.data?.events || []).find((e) => e.event_type === "approval.auto") || {};
const bSelEv = (bTr1.data?.events || []).find((e) => e.event_type === "quote.selected") || {};
check("B5 TRACE — approval.auto '사전 자동 승인(예산 기준)' · quote.selected(견적 기준 승인 금액 확정, amount 190,000) · chain.valid", /사전 자동 승인\(예산 기준\)/.test(bAutoEv.summary || "") && bAutoEv.payload?.amount_basis === "estimated_amount" && /견적 기준 승인 금액 확정/.test(bSelEv.summary || "") && bSelEv.payload?.amount_krw === 190000 && bTr1.data?.chain?.valid === true, { types: bTypes1, auto: bAutoEv.summary, sel: bSelEv.summary, valid: bTr1.data?.chain?.valid });
const bOrd = await call("POST", `/v1/trade-bpo/requests/${bItem.id}/order`, { token: btok, body: { purchase_order_no: "PO-MUSE4-QA" } });
check("B6 발주 201 — 선택 견적 190,000 · approved_amount_krw 190,000 · 비수탁", bOrd.status === 201 && bOrd.data?.order?.amount_krw === 190000 && bOrd.data?.request?.approved_amount_krw === 190000 && bOrd.data?.non_custodial === true, { s: bOrd.status, amt: bOrd.data?.order?.amount_krw, reqAmt: bOrd.data?.request?.approved_amount_krw });
const bTr2 = await call("GET", `/v1/trade-bpo/trace?request_id=${encodeURIComponent(bItem.request_ref)}`, { token: btok });
const bSelCount = (bTr2.data?.events || []).filter((e) => e.event_type === "quote.selected").length;
check("B7 발주 후에도 quote.selected 는 1건(중복 없음) · 체인 유효", bSelCount === 1 && bTr2.data?.chain?.valid === true, { selCount: bSelCount, valid: bTr2.data?.chain?.valid, types: (bTr2.data?.events || []).map((e) => e.event_type) });
out.evidence.autoSelect = { company_ref: bref, request_ref: bItem.request_ref, quote_ref: bQuote.data?.item?.quote_ref, selected: bSel.data?.selected_quote_ref, approved_amount_krw: bSel.data?.approved_amount_krw, trace_types: bTypes1 };
const bClean = await call("DELETE", `/v1/admin/trade-bpo/test?refs=${encodeURIComponent(bref || "")}`, { admin: true });
check("B8 점검 회사 정리(관리자 refs)", bClean.status === 200 && bClean.data?.removed?.companies === 1, { s: bClean.status, removed: bClean.data?.removed });

// ── C. 헬스 공개 문구 ──
const h = await call("GET", "/v1/trade-bpo/health");
check("C1 /health store.note 일반 문구('서버 저장소에 보관 중') · 내부 용어 0", h.status === 200 && h.data?.store?.note === "서버 저장소에 보관 중" && !/Storage|Supabase|trade_bpo_|schema/.test(JSON.stringify(h.data?.store?.note || "")), { note: h.data?.store?.note });
console.log("\nRESULT: " + (out.checks.length - out.fail.length) + "/" + out.checks.length + " PASS" + (out.fail.length ? " FAIL: " + out.fail.join(" | ") : ""));
console.log("EVIDENCE " + JSON.stringify(out.evidence));
process.exit(out.fail.length ? 1 : 0);
