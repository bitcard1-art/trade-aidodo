/* AIDODO 공용 "담당 찾기" — agent-finder.js (2026-12-22 · 2단계)
 * - 의존성 0 · 정적 JSON 1회 fetch (https://aidodo.kr/assets/agent-routing-276.json) · 유료 API 0원
 * - 첫 화면 결과는 최대 3장: [본부장 고정] + [국가 본부장] + [담당 1명]
 * - 딥링크: ?rep={slug} 또는 ?card={card_id} → 해당 담당 카드 1장 강조
 * - JS 실패 시: HTML 안의 정적 본부장 카드 1장이 그대로 남는다(점진적 향상)
 * - 5개국어(ko·en·ja·vi·zh): 페이지 언어(URL ?lang= → html[data-lang] → html[lang] → navigator.language)
 * - 사용:
 *   <section class="agent-finder" data-site="b2b.aidodo.kr" data-lang="ko"> …정적 본부장 카드… </section>
 *   <script src="/assets/agent-finder.js?v=20261222a" defer></script>
 */
(function () {
  'use strict';
  if (window.__AIDODO_AGENT_FINDER__) return;
  window.__AIDODO_AGENT_FINDER__ = true;

  var DATA_URL = 'https://aidodo.kr/assets/agent-routing-276.json';
  var CSS_ID = 'aidodo-agent-finder-css';

  var I18N = {
    ko: {
      label: '담당 찾기', kicker: 'AIDODO 276명 · 50개국',
      title: '국가와 업종을 고르면 담당이 나옵니다',
      country: '국가', vertical: '업종', allVertical: '업종 전체',
      head: '본부장', countryHead: '국가 본부장', rep: '담당', target: '요청하신 담당',
      open: '판크 명함 열기 ↗', org: '전체 276명 조직도 보기 →',
      note: '결과는 최대 3장입니다. 카드를 누르면 판크(PANC) AI 명함이 열립니다.',
      more: '조건에 맞는 담당이 {n}명 있어 대표 1명을 보여 드립니다. 전체는 조직도에서 확인하세요.',
      empty: '이 국가·업종의 전담자는 아직 지정 전입니다. 본부장 명함으로 먼저 문의해 주세요.'
    },
    en: {
      label: 'Find your contact', kicker: 'AIDODO 276 agents · 50 countries',
      title: 'Pick a country and industry to see who handles it',
      country: 'Country', vertical: 'Industry', allVertical: 'All industries',
      head: 'Division head', countryHead: 'Country head', rep: 'Your contact', target: 'Requested contact',
      open: 'Open PANC card ↗', org: 'See the full 276-agent org chart →',
      note: 'Up to 3 cards. Tap a card to open its PANC AI card.',
      more: '{n} contacts match — showing 1 representative. See all in the org chart.',
      empty: 'No dedicated contact is assigned for this country and industry yet. Start with the division head’s card.'
    },
    ja: {
      label: '担当を探す', kicker: 'AIDODO 276名 · 50か国',
      title: '国と業種を選ぶと担当者が表示されます',
      country: '国', vertical: '業種', allVertical: 'すべての業種',
      head: '本部長', countryHead: '国別本部長', rep: '担当', target: 'ご指定の担当',
      open: 'PANC 名刺を開く ↗', org: '276名の全体組織図を見る →',
      note: '表示は最大3枚。カードを押すと PANC AI 名刺が開きます。',
      more: '条件に合う担当が {n}名います — 代表1名を表示しています。全体は組織図で確認できます。',
      empty: 'この国・業種の専任担当はまだ未指定です。本部長の名刺から先にお問い合わせください。'
    },
    vi: {
      label: 'Tìm người phụ trách', kicker: 'AIDODO 276 người · 50 quốc gia',
      title: 'Chọn quốc gia và ngành để xem người phụ trách',
      country: 'Quốc gia', vertical: 'Ngành', allVertical: 'Tất cả ngành',
      head: 'Trưởng bộ phận', countryHead: 'Trưởng khu vực', rep: 'Người phụ trách', target: 'Người phụ trách được yêu cầu',
      open: 'Mở danh thiếp PANC ↗', org: 'Xem sơ đồ tổ chức 276 người →',
      note: 'Tối đa 3 thẻ. Nhấn vào thẻ để mở danh thiếp PANC AI.',
      more: 'Có {n} người phụ trách phù hợp — hiển thị 1 đại diện. Xem tất cả trong sơ đồ tổ chức.',
      empty: 'Quốc gia và ngành này chưa có người phụ trách riêng. Hãy liên hệ qua danh thiếp trưởng bộ phận.'
    },
    zh: {
      label: '查找负责人', kicker: 'AIDODO 276人 · 50个国家',
      title: '选择国家和行业，即可查看负责人',
      country: '国家', vertical: '行业', allVertical: '全部行业',
      head: '本部长', countryHead: '国家本部长', rep: '负责人', target: '您指定的负责人',
      open: '打开 PANC 名片 ↗', org: '查看 276 人完整组织图 →',
      note: '最多显示 3 张卡片。点击卡片即可打开 PANC AI 名片。',
      more: '符合条件的负责人有 {n} 位 — 先显示 1 位代表，全部可在组织图中查看。',
      empty: '该国家·行业尚未指定专职负责人，请先通过本部长名片咨询。'
    }
  };

  var CSS = [
    '.agent-finder{--af-ink:#0f1729;--af-muted:#5c6a7e;--af-line:#dbe2ef;--af-accent:#1d4ed8;--af-gold:#b08344;box-sizing:border-box;width:100%;max-width:var(--af-max,1120px);margin:20px auto 0;padding:0 16px;font-family:inherit;line-height:1.45;text-align:left;color:var(--af-ink)}',
    '.agent-finder *,.agent-finder *::before,.agent-finder *::after{box-sizing:border-box}',
    '.agent-finder__inner{background:#fff;border:1px solid var(--af-line);border-radius:18px;padding:18px 18px 12px;box-shadow:0 8px 24px rgba(15,23,42,.06);overflow:hidden}',
    '.agent-finder__kicker{margin:0 0 4px;font-size:12px;font-weight:800;letter-spacing:.02em;color:var(--af-accent)}',
    '.agent-finder__title{margin:0 0 12px;font-size:clamp(17px,4.2vw,22px);line-height:1.3;font-weight:800;color:var(--af-ink);word-break:keep-all;overflow-wrap:anywhere}',
    '.agent-finder__pick{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0 0 12px}',
    '.agent-finder__pick[hidden]{display:none}',
    '.agent-finder__field{display:flex;flex-direction:column;gap:4px;min-width:0;font-size:12px;font-weight:700;color:#334155}',
    '.agent-finder__field select{width:100%;max-width:100%;min-width:0;height:42px;padding:0 34px 0 12px;border:1px solid #cbd5e1;border-radius:10px;background-color:#fff;color:var(--af-ink);font:inherit;font-size:14px;font-weight:700;appearance:none;-webkit-appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'12\' height=\'8\' viewBox=\'0 0 12 8\'%3E%3Cpath d=\'M1 1l5 5 5-5\' fill=\'none\' stroke=\'%23334155\' stroke-width=\'2\' stroke-linecap=\'round\'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 12px center;background-size:12px 8px;text-overflow:ellipsis}',
    '.agent-finder__field select:focus-visible{outline:2px solid var(--af-accent);outline-offset:1px}',
    '.agent-finder__result{display:flex;flex-wrap:wrap;gap:10px;min-width:0}',
    '.agent-finder__result:empty{display:none}',
    '.af-card{flex:1 1 240px;min-width:0;max-width:100%;display:flex;flex-direction:column;gap:3px;padding:12px 14px;border:1px solid var(--af-line);border-radius:14px;background:#f8fafc;text-decoration:none;color:var(--af-ink);transition:border-color .15s,background .15s}',
    '.af-card:hover,.af-card:focus-visible{border-color:var(--af-accent);background:#fff}',
    '.af-card__badge{align-self:flex-start;font-size:11px;font-weight:800;line-height:1.4;padding:2px 8px;border-radius:999px;background:#e8efff;color:#1d4ed8;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}',
    '.af-card--head{border-color:#0f1729;background:#0f1729;color:#fff}',
    '.af-card--head .af-card__badge{background:rgba(255,255,255,.16);color:#fff}',
    '.af-card--head .af-card__role{color:rgba(255,255,255,.82)}',
    '.af-card--head .af-card__go{color:#fff}',
    '.af-card--country .af-card__badge{background:#e6f4f1;color:#0e5b52}',
    '.af-card--target{border-color:var(--af-gold);box-shadow:0 0 0 2px rgba(176,131,68,.28);background:#fff}',
    '.af-card--target .af-card__badge{background:#f6ead9;color:#7a551f}',
    '.af-card__name{font-size:15.5px;font-weight:800;line-height:1.35;word-break:keep-all;overflow-wrap:anywhere}',
    '.af-card__role{font-size:12.5px;line-height:1.45;color:var(--af-muted);word-break:keep-all;overflow-wrap:anywhere}',
    '.af-card__go{margin-top:2px;font-size:12.5px;font-weight:800;color:var(--af-accent);overflow-wrap:anywhere}',
    '.agent-finder__note{margin:10px 0 0;font-size:11.5px;line-height:1.55;color:var(--af-muted);word-break:keep-all;overflow-wrap:anywhere}',
    '.agent-finder__all{display:inline-block;margin:8px 0 4px;font-size:13px;font-weight:800;color:var(--af-accent);text-decoration:none;overflow-wrap:anywhere}',
    '.agent-finder__all:hover{text-decoration:underline}',
    '@media (max-width:480px){.agent-finder{padding:0 12px}.agent-finder__inner{padding:14px 12px 10px;border-radius:14px}.agent-finder__pick{grid-template-columns:1fr}.af-card{flex:1 1 100%}}'
  ].join('\n');

  function injectCSS() {
    if (document.getElementById(CSS_ID)) return;
    var st = document.createElement('style');
    st.id = CSS_ID;
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function readLang() {
    var q = '';
    try { q = (new URLSearchParams(location.search).get('lang') || '').toLowerCase(); } catch (e) {}
    var de = document.documentElement;
    var cands = [q, (de.getAttribute('data-lang') || '').toLowerCase(), (de.getAttribute('lang') || '').toLowerCase(), (navigator.language || '').toLowerCase()];
    for (var i = 0; i < cands.length; i++) {
      var c = cands[i];
      if (!c) continue;
      if (c.indexOf('ko') === 0) return 'ko';
      if (c.indexOf('en') === 0) return 'en';
      if (c.indexOf('ja') === 0) return 'ja';
      if (c.indexOf('vi') === 0) return 'vi';
      if (c.indexOf('zh') === 0) return 'zh';
    }
    return 'ko';
  }

  function displayNames(lang) {
    try {
      if (typeof Intl !== 'undefined' && Intl.DisplayNames) {
        return new Intl.DisplayNames([lang === 'zh' ? 'zh-Hans' : lang], { type: 'region' });
      }
    } catch (e) {}
    return null;
  }

  var dataPromise = null;
  function loadData() {
    if (!dataPromise) {
      dataPromise = fetch(DATA_URL, { cache: 'force-cache', mode: 'cors', credentials: 'omit' })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
    }
    return dataPromise;
  }

  function initSection(sec) {
    var domain = sec.getAttribute('data-site');
    if (!domain) return;
    var state = { lang: readLang(), data: null, site: null, byCode: {}, country: '', vIndex: -1, target: null, dn: null };
    var els = {
      pick: sec.querySelector('[data-af="pick"]'),
      country: sec.querySelector('[data-af="country"]'),
      vertical: sec.querySelector('[data-af="vertical"]'),
      result: sec.querySelector('[data-af="result"]'),
      note: sec.querySelector('[data-af="note"]')
    };
    if (!els.country || !els.vertical || !els.result) return;

    function t() { return I18N[state.lang] || I18N.ko; }

    function hasHangul(s) { return /[\uAC00-\uD7A3]/.test(String(s || '')); }

    // 비한국어(en/ja/vi/zh) 화면에서는 영문/로마자 이름·직함을 쓴다(한국어 화면은 기존 실명·직함 그대로).
    function agentName(a) {
      if (!a) return '';
      if (state.lang === 'ko') return a.display_name || a.name || a.slug || '';
      if (a.display_name_en) return a.display_name_en;
      var n = a.display_name || a.name || '';
      return hasHangul(n) ? (a.slug || '') : (n || a.slug || '');
    }

    function agentRole(a) {
      if (!a) return '';
      if (state.lang === 'ko') return a.role_title || '';
      if (a.role_title_en) return a.role_title_en;
      var r = a.role_title || '';
      return hasHangul(r) ? '' : r;
    }

    function countryName(code) {
      var fb = '';
      if (state.data && state.data.countries) {
        for (var i = 0; i < state.data.countries.length; i++) {
          if (state.data.countries[i].code === code) { fb = state.data.countries[i].name || ''; break; }
        }
      }
      try {
        if (state.dn) { var n = state.dn.of(code); if (n && n !== code) return n; }
      } catch (e) {}
      return fb || code;
    }

    function applyLabels() {
      var T = t();
      sec.setAttribute('aria-label', T.label);
      var map = {
        'kicker': T.kicker, 'title': T.title,
        'label-country': T.country, 'label-vertical': T.vertical,
        'org': T.org
      };
      var nodes = sec.querySelectorAll('[data-af]');
      for (var i = 0; i < nodes.length; i++) {
        var el = nodes[i], k = el.getAttribute('data-af');
        if (k === 'note') { el.textContent = T.note; continue; }
        if (k === 'result' || k === 'pick' || k === 'country' || k === 'vertical') continue;
        if (Object.prototype.hasOwnProperty.call(map, k)) {
          if (el.tagName === 'A' && k === 'org') el.textContent = map[k];
          else el.textContent = map[k];
        }
      }
      els.country.setAttribute('aria-label', T.country);
      els.vertical.setAttribute('aria-label', T.vertical);
    }

    function buildCountryOptions(keep) {
      var T = t();
      var sel = els.country;
      var codes = Object.keys(state.byCode);
      // 정렬: 담당(matrix) 수 내림차순 → 이름 오름차순
      codes.sort(function (a, b) {
        var d = (state.byCode[b].count || 0) - (state.byCode[a].count || 0);
        if (d) return d;
        return countryName(a).localeCompare(countryName(b));
      });
      sel.innerHTML = '';
      codes.forEach(function (code) {
        var o = document.createElement('option');
        o.value = code;
        o.textContent = countryName(code);
        sel.appendChild(o);
      });
      if (keep && state.byCode[keep]) sel.value = keep;
      else if (codes.length) sel.value = codes[0];
      state.country = sel.value || '';
    }

    function ensureCountry(code) {
      if (!code || state.byCode[code]) return;
      state.byCode[code] = { count: 0 };
      var o = document.createElement('option');
      o.value = code; o.textContent = countryName(code);
      els.country.appendChild(o);
    }

    function buildVerticalOptions() {
      var T = t();
      var sel = els.vertical;
      sel.innerHTML = '';
      var o0 = document.createElement('option');
      o0.value = ''; o0.textContent = T.allVertical;
      sel.appendChild(o0);
      var opts = (state.site && state.site.vertical_options) || [];
      opts.forEach(function (opt, i) {
        var o = document.createElement('option');
        o.value = String(i);
        o.textContent = (state.lang !== 'ko' && opt.vertical_en) ? opt.vertical_en : (opt.vertical || '');
        sel.appendChild(o);
      });
      sel.value = state.vIndex >= 0 && opts[state.vIndex] ? String(state.vIndex) : '';
    }

    function agentsForSite() {
      var all = (state.data && state.data.agents) || [];
      return all.filter(function (a) { return (a.site || []).indexOf(domain) >= 0 && !a.chair_reference; });
    }
    function allAgents() { return (state.data && state.data.agents) || []; }

    function byCard(cardId) {
      if (!cardId) return null;
      var all = allAgents();
      for (var i = 0; i < all.length; i++) if (all[i].card_id === cardId) return all[i];
      return null;
    }

    function headCard() {
      var s = state.site || {};
      var h = s.head || {};
      var a = null, all = allAgents();
      for (var i = 0; i < all.length; i++) if (all[i].agent_id === s.head_agent_id) { a = all[i]; break; }
      return {
        cls: 'af-card--head',
        badge: t().head,
        name: state.lang === 'ko' ? (h.name || (a && agentName(a)) || '') : ((a && agentName(a)) || h.name_en || ''),
        role: agentRole(a),
        cardUrl: h.card_url || (a && a.card_url) || ''
      };
    }

    function countryHeadCard(code) {
      if (!code) return null;
      var ch = state.data.country_heads && state.data.country_heads[code];
      if (!ch || !ch.card_id || !ch.name) return null;
      var a = byCard(ch.card_id);
      return {
        cls: 'af-card--country',
        badge: t().countryHead + ' · ' + countryName(code),
        name: state.lang === 'ko' ? ch.name : ((a && agentName(a)) || ch.name_en || (hasHangul(ch.name) ? countryName(code) : ch.name)),
        role: agentRole(a),
        cardUrl: ch.card_url || ('https://panc.krsys.net/c/' + ch.card_id)
      };
    }

    function agentCard(a, badge, extraCls) {
      if (!a || !a.card_id) return null;
      return {
        cls: extraCls || '',
        badge: badge || t().rep,
        name: agentName(a),
        role: agentRole(a),
        cardUrl: a.card_url || ('https://panc.krsys.net/c/' + a.card_id)
      };
    }

    function pickRep(country, vIndex) {
      var list = agentsForSite().filter(function (a) { return a.country === country; });
      var matrix = list.filter(function (a) { return a.entity_type === 'matrix' || a.entity_type === 'seed32'; });
      var sales = list.filter(function (a) { return a.entity_type === 'sales'; });
      var opts = (state.site && state.site.vertical_options) || [];
      var opt = vIndex >= 0 ? opts[vIndex] : null;
      var cands;
      if (opt) {
        cands = matrix.filter(function (a) { return a.platform === opt.platform && a.vertical === opt.vertical; });
        if (!cands.length) cands = matrix.filter(function (a) { return a.vertical === opt.vertical; });
        if (!cands.length) cands = matrix;
        if (!cands.length) cands = sales;
      } else {
        cands = matrix.length ? matrix : sales;
      }
      cands = cands.slice().sort(function (a, b) {
        return String(a.agent_id || '').localeCompare(String(b.agent_id || ''));
      });
      return { agent: cands[0] || null, total: cands.length };
    }

    function render() {
      var T = t();
      var cards = [];
      var seen = {};
      function push(c) {
        if (!c || !c.cardUrl) return;
        if (seen[c.cardUrl]) return;
        seen[c.cardUrl] = 1;
        cards.push(c);
      }
      push(headCard());

      if (state.target) {
        // 딥링크: 요청한 담당 카드 1장을 강조
        var tgt = state.target;
        push(countryHeadCard(tgt.country || state.country));
        var tc = agentCard(tgt, T.target, 'af-card--target');
        push(tc);
        els.note.textContent = T.note;
      } else {
        push(countryHeadCard(state.country));
        var r = pickRep(state.country, state.vIndex);
        if (r.agent) push(agentCard(r.agent, T.rep, ''));
        if (r.total > 1 && r.agent) els.note.textContent = T.note + ' ' + T.more.replace('{n}', String(r.total));
        else if (!r.agent && cards.length < 2) els.note.textContent = T.empty;
        else els.note.textContent = T.note;
      }
      if (cards.length > 3) cards = cards.slice(0, 3);

      els.result.innerHTML = '';
      cards.forEach(function (c) {
        var a = document.createElement('a');
        a.className = 'af-card' + (c.cls ? ' ' + c.cls : '');
        a.href = c.cardUrl;
        a.target = '_blank';
        a.rel = 'noopener';
        var b = document.createElement('span'); b.className = 'af-card__badge'; b.textContent = c.badge;
        var n = document.createElement('span'); n.className = 'af-card__name'; n.textContent = c.name;
        var ro = document.createElement('span'); ro.className = 'af-card__role'; ro.textContent = c.role || '';
        var g = document.createElement('span'); g.className = 'af-card__go'; g.textContent = T.open;
        a.appendChild(b); a.appendChild(n);
        if (c.role) a.appendChild(ro);
        a.appendChild(g);
        els.result.appendChild(a);
      });
    }

    function detectCountry() {
      var qp = {};
      try { qp = new URLSearchParams(location.search); } catch (e) {}
      var q = (qp.get('country') || '').toUpperCase();
      if (q && state.byCode[q]) return q;
      var l = state.lang;
      if (l === 'ko' && state.byCode.KR) return 'KR';
      if (l === 'ja' && state.byCode.JP) return 'JP';
      if (l === 'vi' && state.byCode.VN) return 'VN';
      if (l === 'zh') {
        if (state.byCode.TW) return 'TW';
        if (state.byCode.SG) return 'SG';
      }
      var m = /[-_]([A-Za-z]{2})$/.exec(navigator.language || '');
      if (m && state.byCode[m[1].toUpperCase()]) return m[1].toUpperCase();
      var def = (state.site && state.site.default_country) || 'KR';
      if (state.byCode[def]) return def;
      return Object.keys(state.byCode)[0] || '';
    }

    function resolveDeepLink() {
      var qp = {};
      try { qp = new URLSearchParams(location.search); } catch (e) {}
      var rep = qp.get('rep') || '';
      var card = qp.get('card') || '';
      if (!rep && !card) return null;
      var all = allAgents();
      for (var i = 0; i < all.length; i++) {
        var a = all[i];
        if ((rep && (a.slug === rep || a.agent_id === rep)) || (card && a.card_id === card)) return a;
      }
      return null; // 모르는 값이면 기본(본부장 1장)으로
    }

    function setup() {
      state.lang = readLang();
      state.dn = displayNames(state.lang);

      var site = state.data.sites && state.data.sites[domain];
      if (!site) return; // 이 사이트 매핑이 없으면 정적 본부장 카드 유지
      state.site = site;

      // 이 사이트의 국가 목록: 매트릭스(씨앗 포함) 국가 + 국가 본부장이 확정된 영업 대표 국가
      var byCode = {};
      var heads = state.data.country_heads || {};
      allAgents().forEach(function (a) {
        if ((a.site || []).indexOf(domain) < 0 || !a.country || a.chair_reference) return;
        if (a.entity_type === 'matrix' || a.entity_type === 'seed32') {
          byCode[a.country] = byCode[a.country] || { count: 0 };
          byCode[a.country].count++;
        } else if (a.entity_type === 'sales') {
          var ch = heads[a.country];
          if (ch && ch.status === 'confirmed' && ch.card_id) byCode[a.country] = byCode[a.country] || { count: 0 };
        }
      });
      state.byCode = byCode;
      if (!Object.keys(byCode).length) return;

      state.target = resolveDeepLink();
      buildVerticalOptions();
      var keep = detectCountry();
      if (state.target) {
        if (state.target.country) { ensureCountry(state.target.country); keep = state.target.country; }
        var opts = site.vertical_options || [];
        for (var i = 0; i < opts.length; i++) {
          if (opts[i].vertical === state.target.vertical) { state.vIndex = i; break; }
        }
        els.vertical.value = state.vIndex >= 0 ? String(state.vIndex) : '';
      }
      buildCountryOptions(keep);
      applyLabels();
      if (els.pick) els.pick.hidden = false;
      render();

      els.country.addEventListener('change', function () {
        state.country = els.country.value;
        state.target = null;
        render();
      });
      els.vertical.addEventListener('change', function () {
        state.vIndex = els.vertical.value === '' ? -1 : parseInt(els.vertical.value, 10);
        state.target = null;
        render();
      });

      // 사이트 언어 전환(html[lang]·html[data-lang] 변경) 감지 → 라벨·국가명 다시 그림
      try {
        var mo = new MutationObserver(function () {
          var l = readLang();
          if (l === state.lang) return;
          state.lang = l;
          state.dn = displayNames(l);
          var curCountry = state.country;
          var curV = els.vertical.value;
          buildVerticalOptions();
          buildCountryOptions(curCountry);
          els.vertical.value = curV;
          state.vIndex = curV === '' ? -1 : parseInt(curV, 10);
          applyLabels();
          render();
        });
        mo.observe(document.documentElement, { attributes: true, attributeFilter: ['lang', 'data-lang'] });
      } catch (e) {}
    }

    loadData().then(function (d) {
      state.data = d;
      injectCSS();
      setup();
    }).catch(function () { /* 정적 본부장 1장 유지 */ });
  }

  function boot() {
    var secs = document.querySelectorAll('section.agent-finder[data-site], .agent-finder[data-site]');
    for (var i = 0; i < secs.length; i++) initSection(secs[i]);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
