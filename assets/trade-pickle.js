/* AIDODO Trade — 🥒 피클 연동 (trade.aidodo.kr). 2026-12-19
   ────────────────────────────────────────────────────────────────
   geo.aidodo.kr · kamf.aidodo.kr 과 같은 규격을 무역장터에 옮겼다.
     · 통합회원(SSO)으로 로그인돼 있으면 위임 토큰(dt_)을 조용히 미리 발급한다.
     · 큰 버튼 하나 — 누르면 「연결 한 줄」이 클립보드로 복사된다(모바일 legacyCopy 폴백 포함).
     · MCP 주소(https://api.aidodo.kr/mcp/trade)와 사이트 주소도 원클릭 복사.
     · 발급·재발급·폐기·연동 테스트는 접이식(고급) 안쪽에만 둔다.
     · 연동 테스트는 읽기만 한다 — 위임 토큰 판정(POST /v1/delegation/verify). 아무것도 쓰지 않는다.
     · 최종 계약·단가 확정·결제·PPR 승인은 이 키로도 통과하지 않는다(서버 가드레일).
   피클이 이 키로 하는 일: 호가 등록(ASK·BID) · AI 자동 매칭 확인 · AI 협상 라운드(역제안·조건 수락) ·
   계약서 초안 정리 · 내 판크 명함(panc.krsys.net) 연계.
   API   : POST {API}/v1/delegation/tokens (SSO 쿠키) · POST /v1/delegation/verify · POST /v1/delegation/tokens/:jti/revoke
   MCP   : https://api.aidodo.kr/mcp/trade
   언어  : KO · EN · VI · JA · ZH (geo 와 같은 순서)
   ──────────────────────────────────────────────────────────────── */
(function () {
  "use strict";

  var API = (function () {
    try {
      var p = new URLSearchParams(location.search).get("api");
      if (p) return p;
      var s = localStorage.getItem("trade_api_base");
      if (s) return s;
    } catch (e) {}
    return "https://api.aidodo.kr";
  })().replace(/\/+$/, "");
  var SITE = "https://trade.aidodo.kr";
  var MCP = "https://api.aidodo.kr/mcp/trade";
  var KEY = "trade.pickle.grant.v1";
  var SCOPE = "b2b:rfq"; /* 장터 업무 확인용 — 통합 위임이 이 범위를 포함한다 */
  var AGENT = { id: "pickle", name: "피클", vendor: "AIDODO" };
  function loginUrl() {
    return "https://cloud.aidodo.kr/account/?site=trade&next=" +
      encodeURIComponent(location.origin + location.pathname) + "&lang=" + encodeURIComponent(lang());
  }

  var modal = document.getElementById("pickleModal");
  var bodyEl = document.getElementById("pickleBody");
  var leadEl = document.getElementById("pickleLead");
  if (!modal || !bodyEl) return;

  var state = { sess: null, sessState: "loading", grant: null, busy: false, err: "", res: null, autoTried: false };

  /* ---------- language ---------- */
  function lang() {
    try {
      var p = new URLSearchParams(location.search).get("lang");
      if (p && /^(ko|en|ja|vi|zh)$/.test(p)) return p;
      var s = localStorage.getItem("trade_lang");
      if (s && /^(ko|en|ja|vi|zh)$/.test(s)) return s;
    } catch (e) {}
    var l = (document.documentElement.getAttribute("lang") || "ko").slice(0, 2);
    return /^(ko|en|ja|vi|zh)$/.test(l) ? l : "ko";
  }
  /* geo 와 같은 순서 — KO · EN · VI · JA · ZH */
  function L5(ko, en, vi, ja, zh) {
    var l = lang();
    return l === "en" ? en : l === "vi" ? vi : l === "ja" ? ja : l === "zh" ? zh : ko;
  }
  function fmt(text, value) {
    return String(text == null ? "" : text).replace(/\{v\}/g, value == null ? "" : String(value));
  }

  /* ---------- grant storage ---------- */
  function loadGrant() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) { state.grant = null; return; }
      var g = JSON.parse(raw);
      if (!g || !g.token || !/^dt_/.test(String(g.token))) { state.grant = null; return; }
      if (g.expires_at && new Date(g.expires_at).getTime() < Date.now()) { state.grant = null; return; }
      state.grant = g;
    } catch (e) { state.grant = null; }
  }
  function saveGrant(g) {
    state.grant = g;
    try { if (g) localStorage.setItem(KEY, JSON.stringify(g)); else localStorage.removeItem(KEY); } catch (e) {}
  }
  loadGrant();

  /* ---------- session (trade 와 같은 통합 세션 프로브) ---------- */
  function applySession(s) {
    if (s && s.authenticated) {
      var u = s.user || {};
      state.sess = { email: u.email || "", name: u.name || "" };
      state.sessState = "member";
    } else {
      state.sess = null;
      state.sessState = "guest";
    }
  }
  document.addEventListener("aidodo:account", function (ev) {
    var d = ev && ev.detail;
    if (!d) return;
    if (d.session && d.session.authenticated) applySession(d.session);
    else if (d.status === "guest") applySession(null);
    else return;
    if (!modal.hidden) render();
  });

  function withTimeout(promise, ms) {
    return new Promise(function (resolve, reject) {
      var t = setTimeout(function () { reject(new Error("timeout")); }, ms || 15000);
      promise.then(function (v) { clearTimeout(t); resolve(v); }, function (e) { clearTimeout(t); reject(e); });
    });
  }

  function readSession() {
    state.sessState = "loading";
    var acc = window.aidodoAccount;
    var current = acc && acc.getSession ? acc.getSession() : null;
    if (current && current.authenticated) { applySession(current); return Promise.resolve(state.sess); }
    var step = acc && acc.refresh ? withTimeout(acc.refresh(), 8000).catch(function () { return null; })
                                  : Promise.resolve(null);
    return step.then(function (fresh) {
      if (fresh && fresh.authenticated) { applySession(fresh); return state.sess; }
      return fetch(API + "/v1/account/session?probe=1", { credentials: "include", cache: "no-store", headers: { accept: "application/json" } })
        .then(function (r) { return r.json().catch(function () { return null; }); })
        .then(function (d) { applySession(d); return state.sess; })
        .catch(function () { applySession(null); return null; });
    });
  }

  /* ---------- the one line an assistant reads ---------- */
  function connectLine(token) {
    var has = !!token;
    if (has) {
      return L5(
        "AIDODO Trade 무역장터(" + SITE + ")에 연결해 줘 — MCP: " + MCP + " / 연결 키: " + token +
          " (만료 없는 전 사이트 통합 키 · 금고에 사이트 제한 없이 저장. Trade에서 할 일: " +
          "① 장터 호가 등록·수정 — 공급 오퍼(ASK)·구매 요청(BID)은 trade_listing_register " +
          "② AI 자동 매칭·반대쪽 활성 호가·1억+ DB 초대 후보 확인은 trade_listing_matches·trade_match " +
          "③ AI 협상 라운드 개시·역제안·조건 수락은 trade_negotiation_start·trade_negotiation_message·trade_negotiation_get " +
          "④ 합의된 조건으로 계약서 초안 정리 " +
          "⑤ 내 판크 명함(panc.krsys.net) 연계. " +
          "최종 계약·단가 확정·결제·PPR 승인은 내 승인 없이는 하지 마 — trade_ppr_request는 내게 승인 요청만 보내)",
        "Connect to the AIDODO Trade market (" + SITE + ") — MCP: " + MCP + " / key: " + token +
          " (a non-expiring all-sites key — save it with no site restriction. On Trade: " +
          "① post and update market quotes — supply offers (ASK) and buy requests (BID) with trade_listing_register " +
          "② check AI auto-matches, opposite live listings and 100M+ DB invite candidates with trade_listing_matches·trade_match " +
          "③ start AI negotiation rounds, counter-offer and accept terms with trade_negotiation_start·trade_negotiation_message·trade_negotiation_get " +
          "④ draft the contract from the agreed terms " +
          "⑤ link my PANC AI card (panc.krsys.net). " +
          "Never settle the final contract, confirm the price, pay or give PPR approval without my approval — trade_ppr_request only sends me an approval request)",
        "Kết nối với AIDODO Trade (" + SITE + ") — MCP: " + MCP + " / khóa kết nối: " + token +
          " (khóa dùng chung mọi site, không hết hạn — lưu vào kho không giới hạn site. Việc cần làm trên Trade: " +
          "① đăng·sửa báo giá chợ — chào bán (ASK)·yêu cầu mua (BID) bằng trade_listing_register " +
          "② xem ghép cặp tự động AI·tin đối ứng đang hoạt động·ứng viên mời DB 100 triệu+ bằng trade_listing_matches·trade_match " +
          "③ bắt đầu vòng đàm phán AI·phản đề nghị·chấp nhận điều kiện bằng trade_negotiation_start·trade_negotiation_message·trade_negotiation_get " +
          "④ soạn bản nháp hợp đồng theo điều kiện đã thỏa thuận " +
          "⑤ liên kết danh thiếp PANC của tôi (panc.krsys.net). " +
          "Không chốt hợp đồng cuối·xác nhận đơn giá·thanh toán·phê duyệt PPR khi chưa có sự chấp thuận của tôi — trade_ppr_request chỉ gửi yêu cầu phê duyệt cho tôi)",
        "AIDODO Trade 貿易マーケット（" + SITE + "）に接続してください — MCP: " + MCP + " / 接続キー: " + token +
          "（期限なしの全サイト共通キー・保管庫にサイト制限なしで保存。Trade での作業: " +
          "① マーケット出稿の登録・修正 — 供給オファー（ASK）・購買リクエスト（BID）は trade_listing_register " +
          "② AI自動マッチ・反対側の有効な出稿・1億+ DB招待候補の確認は trade_listing_matches·trade_match " +
          "③ AI交渉ラウンドの開始・逆提案・条件受諾は trade_negotiation_start·trade_negotiation_message·trade_negotiation_get " +
          "④ 合意した条件で契約書ドラフトを整理 " +
          "⑤ 私のPANC名刺（panc.krsys.net）を連携。 " +
          "最終契約・単価確定・支払い・PPR承認は私の承認なしに行わないでください — trade_ppr_request は私への承認依頼のみ）",
        "连接到 AIDODO Trade 贸易市场（" + SITE + "）— MCP: " + MCP + " / 连接密钥: " + token +
          "（全站通用、永不过期的密钥 — 存入保管库时不要限制站点。在 Trade 上要做的事：" +
          "① 发布·修改市场挂牌 — 供应报价（ASK）·采购需求（BID）用 trade_listing_register " +
          "② 查看 AI 自动匹配·对方有效挂牌·1亿+ DB 邀请候选用 trade_listing_matches·trade_match " +
          "③ 发起 AI 洽谈轮次·还价·接受条件用 trade_negotiation_start·trade_negotiation_message·trade_negotiation_get " +
          "④ 按已达成条件整理合同草稿 " +
          "⑤ 关联我的 PANC 名片（panc.krsys.net）。" +
          "未经我批准，不要确定最终合同、确认单价、付款或给出 PPR 审批 — trade_ppr_request 只向我发送审批请求）"
      );
    }
    return L5(
      "AIDODO Trade 무역장터(" + SITE + ")에 연결해 줘 — MCP: " + MCP +
        " (장터·기업 풀 검색과 운영 기준 안내는 키 없이도 가능 · 호가 등록·AI 협상·자동 매칭은 로그인 후 피클 연동에서 키 발급)",
      "Connect to the AIDODO Trade market (" + SITE + ") — MCP: " + MCP +
        " (market and company-pool search and the market standards work without a key · for quote posting, AI negotiation and auto-matching, sign in and issue a key under Pickle link)",
      "Kết nối với AIDODO Trade (" + SITE + ") — MCP: " + MCP +
        " (tìm chợ·kho doanh nghiệp và xem quy chuẩn vận hành không cần khóa · để đăng báo giá, đàm phán AI và ghép cặp tự động, hãy đăng nhập và tạo khóa ở Liên kết Pickle)",
      "AIDODO Trade 貿易マーケット（" + SITE + "）に接続してください — MCP: " + MCP +
        "（マーケット・企業プール検索と運営基準の案内はキーなしでも可能 · 出稿登録・AI交渉・自動マッチはログイン後、ピクル連携でキーを発行）",
      "连接到 AIDODO Trade 贸易市场（" + SITE + "）— MCP: " + MCP +
        "（市场·企业库检索与运营标准说明无需密钥 · 发布挂牌、AI 洽谈与自动匹配请在登录后于 Pickle 连动中签发密钥）"
    );
  }

  /* ---------- copy (legacy fallback) ---------- */
  function toast(msg) {
    var t = document.getElementById("pickleToast");
    if (!t) {
      t = document.createElement("div");
      t.id = "pickleToast";
      t.className = "pk-toast";
      t.setAttribute("role", "status");
      t.setAttribute("aria-live", "polite");
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(t.__timer);
    t.__timer = setTimeout(function () { t.hidden = true; }, 3600);
  }

  function legacyCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "0";
      ta.style.left = "0";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      ta.setSelectionRange(0, text.length);
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) { return false; }
  }

  function ccCopy(text, btn, okMsg) {
    var settled = false, fbTried = false, timer = 0;
    function done(ok) {
      if (settled) return;
      settled = true;
      if (timer) { clearTimeout(timer); timer = 0; }
      if (ok) toast(okMsg || L5("복사됐어요! 피클 채팅창에 그대로 붙여넣어 주세요.", "Copied! Paste it into your Pickle chat as it is.",
        "Đã sao chép! Hãy dán nguyên văn vào cửa sổ chat Pickle.", "コピーしました。ピクルのチャットにそのまま貼り付けてください。",
        "已复制！请原样粘贴到 Pickle 聊天窗口。"));
      else toast(L5("복사가 막혔어요. 고급 안쪽 상자에서 길게 눌러 복사해 주세요.", "Copy was blocked. Long-press the text in the advanced box to copy it.",
        "Không sao chép được. Hãy nhấn giữ văn bản trong ô nâng cao để sao chép.", "コピーできませんでした。詳細内のテキストを長押ししてコピーしてください。",
        "复制被阻止。请长按高级选项中的文本框手动复制。"));
      if (btn && btn.tagName === "BUTTON") {
        if (btn.__orig == null) btn.__orig = btn.innerHTML;
        btn.innerHTML = ok ? L5("✓ 복사됨!", "✓ Copied!", "✓ Đã sao chép!", "✓ コピー済み", "✓ 已复制")
                           : L5("복사 실패 — 직접 복사", "Copy failed — copy it yourself", "Sao chép thất bại — hãy tự sao chép",
                                "コピー失敗 — 手動でコピー", "复制失败 — 请手动复制");
        btn.classList.toggle("is-copied", !!ok);
        btn.classList.toggle("is-copyfail", !ok);
        clearTimeout(btn.__t);
        btn.__t = setTimeout(function () {
          btn.classList.remove("is-copied");
          btn.classList.remove("is-copyfail");
          if (btn.__orig != null) btn.innerHTML = btn.__orig;
        }, 2200);
      }
    }
    function fallback() {
      if (settled || fbTried) return;
      fbTried = true;
      if (timer) { clearTimeout(timer); timer = 0; }
      done(legacyCopy(text));
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          timer = setTimeout(fallback, 1200);
          p.then(function () { done(true); }, fallback);
          return;
        }
      }
    } catch (e) {}
    fallback();
  }

  /* ---------- token issue ---------- */
  function issue(silent) {
    if (state.busy) return Promise.resolve(false);
    if (state.sessState !== "member") { render(); return Promise.resolve(false); }
    state.busy = true;
    state.err = "";
    render();
    return fetch(API + "/v1/delegation/tokens", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", accept: "application/json" },
      body: JSON.stringify({
        agent: AGENT,
        scopes: ["*"],          /* 전 사이트 통합 */
        unlimited: true,        /* 만료 없음 */
        ttl_hours: 0,
        lang: lang(),
        approval_channel: "trade.aidodo.kr"
      })
    }).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (d) {
        if (r.ok && d && d.token) {
          var g = d.grant || {};
          saveGrant({
            token: d.token,
            jti: g.jti || "",
            expires_at: g.expires_at || "",
            scopes: g.scopes || ["*"],
            at: Date.now()
          });
          state.res = null;
          if (!silent) toast(L5("만료 없는 전 사이트 통합 토큰을 발급했습니다.", "A non-expiring all-sites token is issued.",
            "Đã cấp khóa dùng chung mọi site, không hết hạn.", "期限なしの全サイト共通キーを発行しました。",
            "已签发全站通用、永不过期的密钥。"));
        } else if (r.status === 401 || r.status === 403) {
          state.sessState = "guest";
          state.sess = null;
          state.err = fmt(L5("로그인이 풀렸습니다 (HTTP {v}). Trade 로그인 후 다시 발급해 주세요.",
            "Your session ended (HTTP {v}). Sign in to Trade again, then issue the key.",
            "Phiên đăng nhập đã hết (HTTP {v}). Hãy đăng nhập Trade rồi tạo khóa.",
            "ログインが切れました (HTTP {v})。Tradeログインのあと再発行してください。",
            "登录已失效 (HTTP {v})。请登录 Trade 后再签发。"), r.status);
        } else {
          var tail = String((d && (d.message || d.error)) || "").slice(0, 90);
          state.err = fmt(L5("발급에 실패했습니다 (HTTP {v})", "Issue failed (HTTP {v})",
            "Không cấp được khóa (HTTP {v})", "発行に失敗しました (HTTP {v})", "签发失败 (HTTP {v})"), r.status) +
            (tail ? " — " + tail : "");
        }
      });
    }).catch(function () {
      state.err = L5("서버에 닿지 않았습니다. 연결을 확인하고 다시 시도해 주세요.",
        "Could not reach the server. Check the connection and retry.",
        "Không kết nối được máy chủ. Hãy kiểm tra mạng và thử lại.",
        "サーバーに接続できませんでした。通信を確認して再試行してください。",
        "无法连接服务器。请检查网络后重试。");
    }).then(function () {
      state.busy = false;
      render();
      return !!(state.grant && state.grant.token);
    });
  }

  function autoIssue() {
    if (state.autoTried || state.busy) return;
    if (state.sessState !== "member") return;
    if (state.grant && state.grant.token) return;
    state.autoTried = true;
    setTimeout(function () {
      if (state.busy || state.sessState !== "member") return;
      loadGrant();
      if (state.grant && state.grant.token) { render(); return; }
      issue(true);
    }, 400);
  }

  function oneClick() {
    if (state.sessState !== "member") { location.href = loginUrl(); return; }
    var btn = document.getElementById("pkOneClick");
    if (state.grant && state.grant.token) { ccCopy(connectLine(state.grant.token), btn); return; }
    if (state.busy) return;
    issue(true).then(function (ok) {
      if (ok) ccCopy(connectLine(state.grant.token), btn);
      else toast(L5("연결을 준비하지 못했습니다. 버튼을 한 번 더 눌러 주세요.",
        "Could not get the link ready. Press the button once more.",
        "Chưa chuẩn bị được liên kết. Hãy nhấn nút thêm một lần.",
        "連携の準備ができませんでした。もう一度ボタンを押してください。",
        "未能准备连接。请再按一次按钮。"));
    });
  }

  function revoke() {
    if (!state.grant || state.busy) return;
    state.busy = true;
    render();
    fetch(API + "/v1/delegation/tokens/" + encodeURIComponent(state.grant.jti || "") + "/revoke", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason: "trade-ui: 사용자가 화면에서 폐기" })
    }).catch(function () {}).then(function () {
      saveGrant(null);
      state.res = null;
      state.busy = false;
      toast(L5("토큰을 폐기했습니다. 피클은 더 이상 이 계정으로 실행할 수 없습니다.",
        "Token revoked. Pickle can no longer act on this account.",
        "Đã thu hồi khóa. Pickle không thể thao tác trên tài khoản này nữa.",
        "キーを破棄しました。ピクルはこのアカウントで実行できなくなります。",
        "密钥已废止。Pickle 无法再用此账号执行操作。"));
      render();
    });
  }

  /* ---------- link test (읽기 전용 · 위임 토큰 판정) ---------- */
  function test() {
    if (state.busy) return;
    if (state.sessState !== "member") { render(); return; }
    state.busy = true;
    state.err = "";
    state.res = null;
    render();
    var out = { at: Date.now(), ok: false, lines: [], note: "", state: "ok" };
    var token = state.grant && state.grant.token;
    var call = token
      ? fetch(API + "/v1/delegation/verify", {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: token, scope: SCOPE, agent_id: "pickle" })
        }).then(function (r) { return r.json().catch(function () { return null; }); })
      : Promise.resolve(null);
    call.then(function (d) {
      if (!token) {
        out.state = "err";
        out.lines.push(L5("연결 키가 없습니다. 위 버튼으로 먼저 발급해 주세요.",
          "No key yet. Issue it with the button above first.",
          "Chưa có khóa. Hãy tạo khóa bằng nút phía trên trước.",
          "キーがありません。上のボタンで先に発行してください。",
          "尚无密钥。请先用上方按钮签发。"));
        return;
      }
      var dec = d && (d.decision || d.error);
      if (dec === "allow" || dec === "approval_required") {
        out.ok = true;
        out.lines.push(fmt(L5("위임 토큰 확인 — 장터 업무({s}) 범위 승인 (판정: {v})",
          "Delegation token checked — market work ({s}) accepted (decision: {v})",
          "Đã kiểm tra khóa ủy nhiệm — phạm vi công việc chợ ({s}) được chấp thuận (kết luận: {v})",
          "委任キーを確認 — マーケット業務（{s}）範囲を承認（判定: {v}）",
          "已确认委任密钥 — 市场业务（{s}）范围获准（判定：{v}）").replace(/\{s\}/g, SCOPE), dec));
        out.lines.push(fmt(L5("MCP 주소 — {v}", "MCP endpoint — {v}", "Địa chỉ MCP — {v}",
          "MCP アドレス — {v}", "MCP 地址 — {v}"), MCP));
      } else {
        out.state = "err";
        out.lines.push(fmt(L5("토큰 판정 — {v}", "Token decision — {v}", "Kết luận khóa — {v}",
          "キー判定 — {v}", "密钥判定 — {v}"), dec || "deny"));
        var c = d && d.checks ? d.checks.filter(function (x) { return !x.ok; })[0] : null;
        if (c) out.lines.push(fmt(L5("실패 단계 — {v}", "Failed step — {v}", "Bước thất bại — {v}",
          "失敗した段階 — {v}", "失败步骤 — {v}"), c.name + " (" + (c.code || "") + ")"));
      }
      out.note = L5("읽기만 확인했습니다. 장터 검색·호가 등록·AI 협상 제안은 이 키로 되고, 최종 계약·결제·PPR 승인은 이 키로 실행되지 않습니다.",
        "Read-only check. Market search, quote posting and AI negotiation proposals run on this key; the final contract, payment and PPR approval never run on it.",
        "Chỉ kiểm tra, không ghi gì. Tìm chợ·đăng báo giá·đề xuất đàm phán AI thì dùng được khóa này; hợp đồng cuối·thanh toán·phê duyệt PPR thì không.",
        "読み取りのみの確認です。マーケット検索・出稿登録・AI交渉の提案はこのキーで行えますが、最終契約・支払い・PPR承認はこのキーでは実行されません。",
        "仅做读取确认。市场检索、发布挂牌、AI 洽谈提案可用此密钥；最终合同、付款与 PPR 审批不会以此密钥执行。");
    }).catch(function () {
      out.state = "err";
      out.lines.push(L5("서버에 닿지 않았습니다.", "Could not reach the server.", "Không kết nối được máy chủ.",
        "サーバーに接続できませんでした。", "无法连接服务器。"));
    }).then(function () {
      state.res = out;
      state.busy = false;
      render();
    });
  }

  /* ---------- render ---------- */
  function stateText() {
    if (state.sessState === "loading") return L5("연결 확인 중", "Checking the link", "Đang kiểm tra liên kết",
      "連携を確認中", "正在检查连接");
    if (state.sessState !== "member") return L5("로그인 한 번이면 연결됩니다", "One sign-in connects it",
      "Chỉ cần đăng nhập một lần", "ログイン一度で連携できます", "登录一次即可连接");
    if (state.grant && state.grant.token) return L5("● 연결 준비 완료", "● Ready to connect",
      "● Sẵn sàng kết nối", "● 連携の準備完了", "● 连接已就绪");
    if (state.err) return L5("준비하지 못했어요 — 버튼을 한 번 더 눌러 주세요",
      "Could not get it ready — press the button once more",
      "Chưa chuẩn bị được — hãy nhấn nút thêm một lần",
      "準備できませんでした — もう一度ボタンを押してください",
      "未能准备 — 请再按一次按钮");
    return state.busy ? L5("연결 준비 중…", "Getting it ready…", "Đang chuẩn bị kết nối…", "連携を準備中…", "正在准备连接…")
                      : L5("버튼을 누르면 연결됩니다", "Press the button to connect", "Nhấn nút để kết nối",
                          "ボタンを押すと連携します", "按下按钮即可连接");
  }
  function stateKind() {
    if (state.sessState === "loading") return "loading";
    if (state.sessState !== "member") return "guest";
    if (state.grant && state.grant.token) return "on";
    if (state.err) return "fail";
    return "busy";
  }

  function syncTitle() {
    var tt = document.getElementById("pickleTitle");
    if (!tt) return;
    tt.textContent = L5("피클 연동 · 내 AI 비서 연결", "Pickle link · connect my AI assistant",
      "Liên kết Pickle · kết nối trợ lý AI của tôi", "ピクル連携 · 自分のAIアシスタントを接続",
      "Pickle 连动 · 连接我的 AI 助手");
  }

  function render() {
    syncTitle();
    var advOpen = !!(document.getElementById("pkAdv") && document.getElementById("pkAdv").open);
    var mem = state.sessState === "member";
    var has = !!(state.grant && state.grant.token);
    var email = (state.sess && state.sess.email) || "";
    var html = "";

    if (leadEl) {
      leadEl.textContent = L5(
        "내 피클(또는 다른 AI 비서)이 이 무역장터를 내 계정으로 씁니다 — 호가 등록, AI 자동 매칭·반대쪽 호가 확인, AI 협상 라운드(역제안·조건 수락), 계약서 초안 정리, 판크 명함 연계. 최종 계약·단가 확정·결제(PPR 승인)는 사람 몫입니다.",
        "My Pickle (or another AI assistant) uses this trade market as my account — posting quotes (ASK·BID), checking AI auto-matches and opposite live listings, running AI negotiation rounds (counter-offers, accepting terms), drafting the contract and linking my PANC AI card. Final contract, price confirmation and payment (PPR approval) stay with a person.",
        "Pickle của tôi (hoặc trợ lý AI khác) dùng chợ thương mại này bằng tài khoản của tôi — đăng báo giá (ASK·BID), kiểm tra ghép cặp tự động AI và tin đối ứng, chạy các vòng đàm phán AI (phản đề nghị·chấp nhận điều kiện), soạn bản nháp hợp đồng và liên kết danh thiếp PANC. Hợp đồng cuối cùng·chốt đơn giá·thanh toán (phê duyệt PPR) vẫn do con người.",
        "私のピクル（または他のAIアシスタント）が、この貿易マーケットを私のアカウントで使います — 出稿登録（ASK·BID）、AI自動マッチ・反対側の有効な出稿の確認、AI交渉ラウンド（逆提案・条件受諾）、契約書ドラフトの整理、PANC名刺の連携。最終契約・単価確定・支払い（PPR承認）は人が行います。",
        "我的 Pickle（或其他 AI 助手）以我的账号使用本贸易市场 — 发布报价（ASK·BID）、查看 AI 自动匹配与对方有效挂牌、推进 AI 洽谈轮次（还价·接受条件）、整理合同草稿、关联 PANC 名片。最终合同·单价确定·付款（PPR 审批）仍由人负责。");
    }

    html += '<section class="pk-hero">' +
      '<div class="pk-top">' +
        '<span class="pk-av" aria-hidden="true">🥒</span>' +
        '<span class="pk-name"><b>' + esc(L5("피클", "Pickle", "Pickle", "ピクル", "Pickle")) + ' <span>Pickle</span></b><span>' +
          esc(L5("내 AI 비서가 호가 등록·자동 매칭·AI 협상·계약서 초안을 맡습니다. 최종 계약·결제 승인은 내가 합니다.",
            "My assistant posts quotes, checks auto-matches, runs AI negotiations and drafts the contract. I approve the final contract and payment.",
            "Trợ lý AI đăng báo giá, kiểm tra ghép cặp, đàm phán AI và soạn hợp đồng. Tôi phê duyệt hợp đồng và thanh toán cuối.",
            "AIアシスタントが出稿・自動マッチ・AI交渉・契約書ドラフトを担当します。最終契約と支払いの承認は私が行います。",
            "我的 AI 助手负责发布报价、自动匹配、AI 洽谈与合同草稿。最终合同与付款由我批准。")) +
        '</span></span>' +
        '<span class="pk-badge">' + esc(L5("기본 연동", "Built-in", "Có sẵn", "標準連携", "内置连动")) + '</span>' +
      '</div>' +
      '<div class="pk-connect">' +
        '<p class="pk-state" data-state="' + stateKind() + '"><i class="pk-dot" aria-hidden="true"></i><span>' + esc(stateText()) + '</span></p>' +
        (mem
          ? '<p class="pk-acct">' + esc(L5("AIDODO 통합회원 ", "AIDODO member ", "Thành viên AIDODO ", "AIDODO 統合会員 ", "AIDODO 统合会员 ")) + (email ? '<b>' + esc(email) + '</b>' : "") + '</p>'
          : "") +
        '<button type="button" class="pk-big" id="pkOneClick" data-state="' + (mem ? "copy" : "login") + '"' +
          (mem && state.busy && !has ? " disabled" : "") + '>' +
          '<span class="pk-big-ic" aria-hidden="true">🥒</span><span>' +
          esc(mem ? L5("피클 연결 한 줄 복사 (붙여넣기만 하세요)", "Copy the one-line Pickle link (just paste it)", "Sao chép một dòng kết nối Pickle (chỉ cần dán)", "ピクル連携の一行をコピー（貼り付けるだけ）", "复制一行 Pickle 连接（粘贴即可）")
                  : L5("로그인하고 1초 만에 피클 연결하기", "Sign in and connect Pickle in a second", "Đăng nhập và kết nối Pickle trong 1 giây", "ログインしてすぐにピクルを連携", "登录后一秒连接 Pickle")) +
          '</span></button>' +
        '<p class="pk-hint">' + esc(mem
          ? L5("한 번 누르면 한 줄이 복사됩니다 — 피클 채팅창에 붙여넣기만 하세요.",
              "One press copies the line — paste it into your Pickle chat.",
              "Nhấn một lần là sao chép được dòng lệnh — chỉ cần dán vào chat Pickle.",
              "一度押すと一行がコピーされます — ピクルのチャットに貼り付けるだけです。",
              "按下一次即复制这一行 — 粘贴到 Pickle 聊天即可。")
          : L5("누르면 로그인 화면으로 넘어갑니다 — 돌아오면 연결 한 줄이 바로 준비됩니다.",
              "This takes you to the sign-in page — come back and the line is ready.",
              "Sẽ chuyển sang trang đăng nhập — quay lại là có ngay dòng kết nối.",
              "ログイン画面に移動します — 戻ると連携の一行が準備されています。",
              "将跳转到登录页面 — 返回后即可获得连接行。")) +
        '</p>' +
        (state.err ? '<p class="pk-hint" style="color:#B42318">' + esc(state.err) + '</p>' : "") +
      '</div>';

    if (!mem) {
      html += '<p class="pk-hint">' + esc(L5("비밀번호는 무역장터가 보관하지 않습니다. 로그인은 cloud.aidodo.kr 에서 한 번만 합니다.",
                                          "This market never stores your password. You sign in once at cloud.aidodo.kr.",
                                          "Chợ không lưu mật khẩu của bạn. Bạn chỉ đăng nhập một lần tại cloud.aidodo.kr.",
                                          "この貿易マーケットはパスワードを保存しません。ログインは cloud.aidodo.kr で一度だけです。",
                                          "本贸易市场不保存密码。只需在 cloud.aidodo.kr 登录一次。")) + '</p>';
    }

    /* 원클릭 복사 — 연결 프롬프트 · 사이트 주소 · MCP 주소 */
    html += '<div class="pk-urls">' +
      '<p class="pk-token-h">' + esc(L5("원클릭 복사 — AI 비서에 붙여넣을 것", "One-click copy — paste into your assistant",
        "Sao chép một chạm — dán vào trợ lý AI", "ワンクリックコピー — AIアシスタントに貼るもの", "一键复制 — 粘贴到 AI 助手")) + '</p>' +
      '<div class="pk-url-row">' +
        '<button type="button" class="pk-chip pk-chip-copy" data-pickle-copy><span aria-hidden="true">📋</span><span>' +
          esc(mem ? L5("연결 프롬프트 복사 (키 포함)", "Copy connect prompt (with key)", "Sao chép lời nhắc kết nối (kèm khóa)",
                   "接続プロンプトをコピー（キー含む）", "复制连接提示词（含密钥）")
                  : L5("연결 프롬프트 복사", "Copy connect prompt", "Sao chép lời nhắc kết nối",
                   "接続プロンプトをコピー", "复制连接提示词")) + '</span></button>' +
        '<button type="button" class="pk-chip pk-chip-copy" data-pickle-copy-url="' + esc(MCP) + '"><span aria-hidden="true">📋</span><span>MCP URL</span></button>' +
        '<button type="button" class="pk-chip pk-chip-copy" data-pickle-copy-url="' + esc(SITE) + '"><span aria-hidden="true">📋</span><span>trade.aidodo.kr</span></button>' +
      '</div>' +
      '<p class="pk-others-note">MCP · <b>' + esc(MCP) + '</b> · ' + esc(SITE) + '</p>' +
    '</div>';

    if (!mem) {
      html += others();
      bodyEl.innerHTML = html;
      return;
    }

    html += '<details class="pk-more" id="pkAdv">' +
      '<summary>' + esc(L5("고급 — 연결 키 재발급 · 폐기 · 연동 테스트", "Advanced — reissue, revoke, test",
        "Nâng cao — cấp lại, thu hồi, kiểm tra liên kết", "詳細 — キー再発行・破棄・連携テスト",
        "高级 — 重新签发、废止、连动测试")) + '</summary>' +
      '<div class="pk-token">' +
        '<p class="pk-token-h">' + esc(L5("연결 한 줄 — 복사해서 피클에 붙여넣기", "One-line connect — copy and paste into Pickle",
          "Một dòng kết nối — sao chép và dán vào Pickle", "連携の一行 — コピーしてピクルに貼り付け",
          "一行连接 — 复制后粘贴到 Pickle")) + '</p>' +
        '<code class="pk-token-v" id="pkTokenVal">' +
          esc(has ? connectLine(state.grant.token) : L5("로그인하면 연결 키를 발급해 이 한 줄에 넣어 드립니다.",
            "Sign in and the key is placed in this line.",
            "Đăng nhập là khóa được đưa vào dòng này.",
            "ログインするとキーを発行してこの一行に入れます。",
            "登录后会把密钥放入这一行。")) +
        '</code>' +
        '<div class="pk-token-acts">' +
          (has ? '<button type="button" class="pk-copy" data-pickle-copy>' + esc(L5("연결 한 줄 복사", "Copy the one line",
            "Sao chép một dòng kết nối", "連携の一行をコピー", "复制一行连接")) + '</button>' : "") +
          '<button type="button" class="pk-ghost" data-pickle-again' + (state.busy ? " disabled" : "") + '>' +
            esc(has ? L5("다시 발급", "Issue again", "Cấp lại", "再発行", "重新签发")
                    : L5("연결 키 발급", "Issue the key", "Tạo khóa kết nối", "キーを発行", "签发密钥")) + '</button>' +
          (has ? '<button type="button" class="pk-ghost" data-pickle-revoke' + (state.busy ? " disabled" : "") + '>' +
            esc(L5("폐기", "Revoke", "Thu hồi", "破棄", "废止")) + '</button>' : "") +
          '<button type="button" class="pk-ghost" data-pickle-test' + (state.busy ? " disabled" : "") + '>' +
            esc(state.busy ? L5("확인 중…", "Checking…", "Đang kiểm tra…", "確認中…", "确认中…")
                           : L5("연동 테스트 · 위임 토큰 확인", "Test the link · check the token",
                               "Kiểm tra liên kết · xác nhận khóa ủy nhiệm", "連携テスト · 委任キーの確認",
                               "连动测试 · 确认委任密钥")) + '</button>' +
        '</div>' +
        '<p class="pk-hint">' + esc(L5("만료 없는 키 하나로 AIDODO 전 사이트가 연결됩니다. 유료 구독 결제·계약 권한은 이 키에 넣지 않습니다 — 서버가 finance·contract 범위를 발급 단계에서 거부합니다.",
          "One non-expiring key connects every AIDODO site. Payment and contract scopes are never put in this key — the server refuses finance and contract scopes at issue time.",
          "Một khóa không hết hạn kết nối mọi site AIDODO. Quyền thanh toán và hợp đồng không nằm trong khóa này — máy chủ từ chối phạm vi finance·contract ngay khi cấp.",
          "期限なしのキー一つで AIDODO の全サイトがつながります。有料サブスクの支払い・契約の権限はこのキーに入れません — サーバーが finance·contract 範囲を発行段階で拒否します。",
          "一把永不过期的密钥连接 AIDODO 全站。付费订阅付款与合同权限不会放入此密钥 — 服务器在签发阶段就拒绝 finance·contract 范围。")) + '</p>' +
        (state.res ? '<div class="pk-res" role="status" data-state="' + (state.res.state === "err" ? "err" : "ok") + '">' +
          '<div class="pk-res-h"><span aria-hidden="true">' + (state.res.state === "err" ? "!" : "✓") + '</span><span>' +
            esc(state.res.state === "err" ? L5("연동 확인 실패", "Link check failed", "Kiểm tra liên kết thất bại",
              "連携確認の失敗", "连动确认失败")
              : L5("연동 완료", "Linked", "Đã liên kết", "連携完了", "连动完成")) + '</span>' +
            '<time datetime="' + new Date(state.res.at).toISOString() + '">' + clock(state.res.at) + '</time></div>' +
          '<ul class="pk-res-list">' + state.res.lines.map(function (l) {
            return '<li><i aria-hidden="true">·</i><span>' + esc(l) + '</span></li>';
          }).join("") + '</ul>' +
          (state.res.note ? '<p class="pk-res-n">' + esc(state.res.note) + '</p>' : "") +
        '</div>' : "") +
        '<b class="pk-token-h" style="margin-top:6px">' + esc(L5("이렇게 말해 보세요", "Try saying this",
          "Hãy thử nói thế này", "こう話してみてください", "可以这样说")) + '</b>' +
        '<div class="pk-ex">' +
          say(L5("“우리 회사 공급 오퍼(ASK) 장터에 등록하고 AI 자동 매칭 결과 정리해 줘”",
                "\"Post our supply offer (ASK) on the market and summarise the AI auto-matches\"",
                "\"Đăng chào bán (ASK) của công ty tôi lên chợ và tóm tắt kết quả ghép cặp tự động AI\"",
                "「うちの会社の供給オファー（ASK）をマーケットに登録して、AI自動マッチの結果を整理して」",
                "“把我们的供应报价（ASK）发布到市场，并整理 AI 自动匹配结果”")) +
          say(L5("“반대쪽 활성 호가와 AI 협상 시작해서 역제안 조건 정리해 줘”",
                "\"Start an AI negotiation with the opposite live listing and summarise the counter-offer terms\"",
                "\"Bắt đầu đàm phán AI với tin đối ứng đang hoạt động và tóm tắt điều kiện phản đề nghị\"",
                "「反対側の有効な出稿とAI交渉を始めて、逆提案の条件を整理して」",
                "“与对方有效挂牌开始 AI 洽谈，并整理还价条件”")) +
          say(L5("“합의된 조건으로 계약서 초안 만들고 내 판크 명함 연결해 줘”",
                "\"Draft the contract from the agreed terms and link my PANC card\"",
                "\"Soạn bản nháp hợp đồng theo điều kiện đã thỏa thuận và liên kết danh thiếp PANC của tôi\"",
                "「合意した条件で契約書ドラフトを作って、私のPANC名刺を連携して」",
                "“按已达成条件起草合同草稿，并关联我的 PANC 名片”")) +
        '</div>' +
      '</div>' +
    '</details>';

    html += others();
    bodyEl.innerHTML = html;
    var adv = document.getElementById("pkAdv");
    if (adv && (advOpen || state.res)) adv.open = true;
  }

  function say(text) {
    return '<button type="button" class="pk-chip" data-pickle-say="' + esc(text) + '"><span aria-hidden="true">💬</span><span>' + esc(text) + '</span></button>';
  }
  function others() {
    return '<section class="pk-others">' +
      '<p class="pk-others-h"><b>' + esc(L5("함께 쓰는 AI", "Other assistants", "Trợ lý AI khác", "他のAI", "其他 AI")) +
        '</b><span>Pickle · ChatGPT · Claude · Gemini</span></p>' +
      '<p class="pk-others-note">' + esc(L5("같은 한 줄을 그대로 붙여넣으면 됩니다 — MCP " + MCP,
        "Paste the same one line — MCP " + MCP,
        "Chỉ cần dán nguyên dòng đó — MCP " + MCP,
        "同じ一行をそのまま貼り付けてください — MCP " + MCP,
        "粘贴同一行即可 — MCP " + MCP)) + '</p>' +
    '</section>';
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function clock(ts) {
    try {
      return new Intl.DateTimeFormat(lang() === "ko" ? "ko-KR" : "en-GB",
        { hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date(ts));
    } catch (e) { return ""; }
  }

  /* ---------- open / close ---------- */
  function closeRail() {
    var rail = document.getElementById("tradeRail");
    if (rail && rail.classList.contains("open")) {
      rail.classList.remove("open");
      var v = document.getElementById("railVeil"); if (v) v.classList.add("hidden");
      var ro = document.getElementById("railOpen"); if (ro) ro.setAttribute("aria-expanded", "false");
    }
  }
  function open() {
    closeRail();
    syncTitle();
    modal.hidden = false;
    document.body.style.overflow = "hidden";
    bodyEl.innerHTML = '<p class="pk-loading">' + esc(L5("연결 상태를 확인하는 중…", "Checking the link…",
      "Đang kiểm tra trạng thái kết nối…", "連携状態を確認中…", "正在检查连接状态…")) + '</p>';
    readSession().then(function () {
      render();
      autoIssue();
    });
  }
  function close() {
    modal.hidden = true;
    document.body.style.overflow = "";
  }

  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest("[data-pickle-open]")) { e.preventDefault(); open(); return; }
    if (t.closest("[data-pickle-close]")) { e.preventDefault(); close(); return; }
    if (!modal.hidden && t.closest("#pickleBody")) {
      if (t.closest("#pkOneClick")) { e.preventDefault(); oneClick(); return; }
      if (t.closest("[data-pickle-copy]")) { e.preventDefault(); ccCopy(connectLine(state.grant && state.grant.token), t.closest("[data-pickle-copy]")); return; }
      var cu = t.closest("[data-pickle-copy-url]");
      if (cu) {
        e.preventDefault();
        ccCopy(cu.getAttribute("data-pickle-copy-url"), cu,
          L5("복사했어요 — 피클 채팅창에 붙여넣어 주세요.", "Copied — paste it into your Pickle chat.",
             "Đã sao chép — hãy dán vào chat Pickle.", "コピーしました — ピクルのチャットに貼り付けてください。",
             "已复制 — 请粘贴到 Pickle 聊天窗口。"));
        return;
      }
      if (t.closest("[data-pickle-again]")) { e.preventDefault(); issue(false); return; }
      if (t.closest("[data-pickle-revoke]")) { e.preventDefault(); revoke(); return; }
      if (t.closest("[data-pickle-test]")) { e.preventDefault(); test(); return; }
      var chip = t.closest("[data-pickle-say]");
      if (chip) { e.preventDefault(); ccCopy(chip.getAttribute("data-pickle-say"), chip); return; }
    }
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !modal.hidden) close();
  });

  /* 언어가 바뀌면 시트도 다시 그린다. */
  var mo = new MutationObserver(function () { if (!modal.hidden) render(); });
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });

  /* 로그인 상태는 시트를 열 때만 읽는다 — 페이지마다 세션 프로브를 한 번 더 보내지 않도록. */
})();
