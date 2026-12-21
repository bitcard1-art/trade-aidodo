/*!
 * AIDODO brand identity v1.0.1 (2026-12-21) — static logo in HTML, JS only binds modal/slogan
 * v1.0.1: 정적 로고(img.aidodo-brand-img) 중복 삽입 방지 + 클릭 모달 연결
 * — 두 톤 오렌지 DO(∞) 로고 · 공식 슬로건 "당신과 함께 갑니다." · 로고의 의미 모달(5개국어)
 * 파일: /assets/aidodo-brand.js · /assets/aidodo-logo-mark.png · /assets/aidodo-logo-full.png
 * 사용: 모든 페이지 </body> 직전 <script src="/assets/aidodo-brand.js?v=20261221b" defer></script>
 *       대표 허브의 본문 브랜드 섹션은 script 에 data-brand-story="1" 을 준다.
 */
(function () {
  'use strict';
  if (window.__aidodoBrandLoaded) return;
  window.__aidodoBrandLoaded = true;

  var VER = '1.0.1';
  var SCRIPT_EL = document.currentScript;
  var LOGO_MARK = '/assets/aidodo-logo-mark.png';
  var LOGO_FULL = '/assets/aidodo-logo-full.png';
  var LANGS = ['ko', 'en', 'ja', 'vi', 'zh'];
  var LANG_LABEL = { ko: 'KO', en: 'EN', ja: 'JA', vi: 'VI', zh: 'ZH' };

  var T = {
    ko: {
      slogan: '당신과 함께 갑니다.',
      kicker: 'AIDODO 브랜드 스토리',
      title: 'AIDODO 로고의 의미',
      meaningsTitle: '로고에 담은 세 가지 약속',
      meanings: [
        { t: '이름과 무한대 (DO × ∞)', d: '\u003cb\u003eAI·DO·DO\u003c/b\u003e의 \u003cb\u003eDO\u003c/b\u003e를 무한대(∞) 곡선으로 이어, 국경과 시간의 한계 없이 24시간 돌아가는 글로벌 실행력을 뜻합니다.' },
        { t: '두 색이 맞잡은 곡선 (함께 감 · 선순환)', d: '왼쪽의 진한 오렌지(AIDODO의 기술)와 오른쪽의 따뜻한 앰버 오렌지(고객·도전자)가 서로 손을 맞잡듯 교차합니다. “혼자 두지 않고 함께 간다, 당신이 잘될 때 우리도 함께 자란다”는 동행과 상생의 선순환입니다.' },
        { t: '오렌지 컬러 (차가운 AI가 아닌 따뜻한 다리)', d: '차가운 파랑·검정 대신 사람의 온기와 희망·새로운 시작을 상징하는 오렌지색으로, “당신과 함께 갑니다”라는 철학을 색깔로 먼저 보여 줍니다.' }
      ],
      orgTitle: '법인 정보',
      intro: 'AI가 일하고 사람이 결정하는 글로벌 AI 비즈니스 플랫폼입니다.',
      legal: '주식회사 에이아이도도 (AIDODO Inc.)',
      address: '경기도 용인시 기흥구 한보라2로 47-70',
      storyBtn: '브랜드 스토리',
      homeBtn: '홈으로',
      closeBtn: '닫기',
      moreBtn: '로고의 의미 보기',
      logoAlt: 'AIDODO 로고 — 두 톤 오렌지 DO 무한대',
      openAria: 'AIDODO 로고의 의미 보기',
      langLabel: '언어'
    },
    en: {
      slogan: 'With You, Every Step.',
      kicker: 'AIDODO Brand Story',
      title: 'The Meaning Behind the AIDODO Logo',
      meaningsTitle: 'Three promises in our logo',
      meanings: [
        { t: 'Name and infinity (DO × ∞)', d: 'The \u003cb\u003eDO\u003c/b\u003e of \u003cb\u003eAI·DO·DO\u003c/b\u003e flows into the infinity (∞) curve — global execution that runs 24 hours a day, with no borders and no limit of time.' },
        { t: 'Two colors, hands clasped (together · virtuous cycle)', d: 'Deep orange on the left (AIDODO’s technology) and warm amber orange on the right (the customer and challenger) cross like two hands clasped. It is the virtuous cycle of walking together and growing together — “we never leave you alone; when you succeed, we grow with you.”' },
        { t: 'Orange color (a warm bridge, not cold AI)', d: 'Instead of cold blue or black, the orange stands for human warmth, hope and a new beginning — showing the philosophy “With You, Every Step” through color first.' }
      ],
      orgTitle: 'Company',
      intro: 'A global AI business platform where AI works and people decide.',
      legal: 'AIDODO Inc. (주식회사 에이아이도도)',
      address: '47-70 Hanbora 2-ro, Giheung-gu, Yongin-si, Gyeonggi-do, Republic of Korea',
      storyBtn: 'Brand Story',
      homeBtn: 'Home',
      closeBtn: 'Close',
      moreBtn: 'See the logo story',
      logoAlt: 'AIDODO logo — two-tone orange DO infinity',
      openAria: 'See the meaning behind the AIDODO logo',
      langLabel: 'Language'
    },
    ja: {
      slogan: 'あなたと共に歩みます。',
      kicker: 'AIDODO ブランドストーリー',
      title: 'AIDODO ロゴの意味',
      meaningsTitle: 'ロゴに込めた3つの約束',
      meanings: [
        { t: '名前と無限大（DO × ∞）', d: '\u003cb\u003eAI・DO・DO\u003c/b\u003eの\u003cb\u003eDO\u003c/b\u003eを無限大（∞）の曲線につなぎ、国境や時間の限界なく24時間動き続けるグローバルな実行力を表します。' },
        { t: '二つの色が手を組む曲線（共に歩む・好循環）', d: '左の深いオレンジ（AIDODOの技術）と右の温かなアンバーオレンジ（お客様・挑戦者）が、手を携えるように交差します。「一人にせず共に歩み、あなたの成功が私たちの成長につながる」という同行と共栄の好循環です。' },
        { t: 'オレンジカラー（冷たいAIではなく温かな橋）', d: '冷たい青や黒ではなく、人の温もり・希望・新たな始まりを象徴するオレンジ色。「あなたと共に歩みます」という哲学を色で先に示しています。' }
      ],
      orgTitle: '法人情報',
      intro: 'AIが働き、人が決めるグローバルAIビジネスプラットフォームです。',
      legal: 'AIDODO Inc.（주식회사 에이아이도도）',
      address: '京畿道龍仁市器興区ハンボラ2路 47-70',
      storyBtn: 'ブランドストーリー',
      homeBtn: 'ホームへ',
      closeBtn: '閉じる',
      moreBtn: 'ロゴの意味を見る',
      logoAlt: 'AIDODO ロゴ — 2トーンオレンジのDO無限大',
      openAria: 'AIDODO ロゴの意味を見る',
      langLabel: '言語'
    },
    vi: {
      slogan: 'Đồng hành cùng bạn trên mọi chặng đường.',
      kicker: 'Câu chuyện thương hiệu AIDODO',
      title: 'Ý nghĩa logo AIDODO',
      meaningsTitle: 'Ba lời hứa trong logo',
      meanings: [
        { t: 'Tên gọi và vô cực (DO × ∞)', d: 'Chữ \u003cb\u003eDO\u003c/b\u003e trong \u003cb\u003eAI·DO·DO\u003c/b\u003e được nối liền thành đường cong vô cực (∞) — thể hiện năng lực thực thi toàn cầu chạy 24 giờ mỗi ngày, không giới hạn biên giới hay thời gian.' },
        { t: 'Hai màu nắm tay nhau (đồng hành · vòng tuần hoàn tốt đẹp)', d: 'Màu cam đậm bên trái (công nghệ của AIDODO) và màu cam hổ phách ấm áp bên phải (khách hàng, người dám thử) giao nhau như hai bàn tay nắm chặt. Đó là vòng tuần hoàn của sự đồng hành và cùng phát triển — “không để bạn đi một mình; khi bạn thành công, chúng tôi cùng lớn lên.”' },
        { t: 'Màu cam (cây cầu ấm áp, không phải AI lạnh lùng)', d: 'Thay vì xanh hay đen lạnh lẽo, màu cam tượng trưng cho hơi ấm con người, niềm hy vọng và khởi đầu mới — thể hiện triết lý “Đồng hành cùng bạn trên mọi chặng đường” trước tiên qua màu sắc.' }
      ],
      orgTitle: 'Thông tin pháp nhân',
      intro: 'Nền tảng kinh doanh AI toàn cầu, nơi AI làm việc và con người quyết định.',
      legal: 'AIDODO Inc. (주식회사 에이아이도도)',
      address: '47-70 Hanbora 2-ro, Giheung-gu, Yongin-si, Gyeonggi-do, Hàn Quốc',
      storyBtn: 'Câu chuyện thương hiệu',
      homeBtn: 'Về trang chủ',
      closeBtn: 'Đóng',
      moreBtn: 'Xem ý nghĩa logo',
      logoAlt: 'Logo AIDODO — chữ DO vô cực màu cam hai tông',
      openAria: 'Xem ý nghĩa logo AIDODO',
      langLabel: 'Ngôn ngữ'
    },
    zh: {
      slogan: '与您同行每一步。',
      kicker: 'AIDODO 品牌故事',
      title: 'AIDODO 标志的含义',
      meaningsTitle: '标志中的三个承诺',
      meanings: [
        { t: '名字与无限（DO × ∞）', d: '将\u003cb\u003e AI·DO·DO \u003c/b\u003e的\u003cb\u003e DO \u003c/b\u003e连成无限（∞）曲线，寓意不受国界与时间限制、24 小时运转的全球执行力。' },
        { t: '两色相握的曲线（同行 · 良性循环）', d: '左侧的深橙（AIDODO 的技术）与右侧的暖琥珀橙（客户与挑战者）像双手相握般交汇。寓意“不让你独行，你成功时我们也一同成长”的同行与共赢的良性循环。' },
        { t: '橙色（温暖之桥，而非冰冷的 AI）', d: '不用冰冷的蓝与黑，而用象征人的温度、希望与新开始的橙色，先用色彩表达“与您同行每一步”的理念。' }
      ],
      orgTitle: '法人信息',
      intro: 'AI 工作、人来决定的全球 AI 商务平台。',
      legal: 'AIDODO Inc.（주식회사 에이아이도도）',
      address: '韩国京畿道龙仁市器兴区韩宝拉2路 47-70',
      storyBtn: '品牌故事',
      homeBtn: '返回首页',
      closeBtn: '关闭',
      moreBtn: '查看标志含义',
      logoAlt: 'AIDODO 标志 — 双色橙色 DO 无限',
      openAria: '查看 AIDODO 标志的含义',
      langLabel: '语言'
    }
  };

  function normLang(v) {
    if (!v) return '';
    var s = String(v).toLowerCase().slice(0, 2);
    if (s === 'kr') s = 'ko';
    return LANGS.indexOf(s) >= 0 ? s : '';
  }

  var LANG_KEYS = ['aidodo.lang', 'aidodo-b2b-lang', 'showcase.lang', 'trade_lang', 'kamf.lang', 'kamf_lang', 'aidodo_lang', 'aidodoLang', 'aidodo-lang', 'lang'];

  function detectLang() {
    try {
      var q = new URLSearchParams(location.search).get('lang');
      var n = normLang(q); if (n) return n;
    } catch (e) {}
    try {
      for (var i = 0; i < LANG_KEYS.length; i++) {
        var v = localStorage.getItem(LANG_KEYS[i]);
        var nl = normLang(v); if (nl) return nl;
      }
    } catch (e) {}
    try {
      var sels = document.querySelectorAll('select[data-lang-select], select#langSelect, select#owLangSel, select#plLangSel, select[name="lang"], .lang-dd-sel, .langsel select, .lang-pick select');
      for (var j = 0; j < sels.length; j++) {
        var sv = normLang(sels[j].value);
        if (sv && sels[j].value) return sv;
      }
    } catch (e) {}
    var hl = normLang(document.documentElement.getAttribute('lang'));
    if (hl) return hl;
    return 'ko';
  }

  var curLang = detectLang();
  var modalLang = null; // 사용자가 모달 안에서 고른 언어 (null = 자동)
  var lastFocus = null;

  function t() { return T[curLang] || T.ko; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }

  /* ── CSS ─────────────────────────────────────────────── */
  var CSS = [
    ':root{--ab-orange:#F86800;--ab-amber:#F89828;--ab-ink:#181820;--ab-cream:#FFF8F1;}',
    /* 헤더 로고 교체 */
    'img.aidodo-brand-img{display:inline-block !important;height:26px !important;width:auto !important;max-width:none !important;object-fit:contain;flex:0 0 auto;background:transparent !important;border:0 !important;border-radius:0 !important;box-shadow:none !important;padding:0 !important;margin:0 !important;vertical-align:middle;cursor:pointer;}',
    '.aidodo-branded{align-items:center !important;}',
    '.rail-brand img.aidodo-brand-img,.sd-brand img.aidodo-brand-img,.pl-brand img.aidodo-brand-img{height:24px !important;}',
    '.foot-brand img.aidodo-brand-img,img.aidodo-brand-img.aidodo-brand-img-fm{height:30px !important;}',
    '.aidodo-branded.aidodo-has-stack{display:flex !important;align-items:center !important;gap:10px !important;min-width:0;}',
    '.aidodo-brand-stack{display:flex;flex-direction:column;min-width:0;}',
    'img.aidodo-brand-img:focus-visible{outline:2px solid var(--ab-orange);outline-offset:3px;border-radius:4px;}',
    '@media (max-width:430px){.brand img.aidodo-brand-img{height:22px !important;}.rail-brand img.aidodo-brand-img{height:22px !important;}}',
    /* 헤더 슬로건 칩 (넓은 화면에서만) */
    '.aidodo-hdr-slogan{display:none;align-items:center;gap:6px;border:1px solid rgba(248,104,0,.28);background:rgba(248,152,40,.10);color:#C25400;font-weight:700;font-size:11.5px;letter-spacing:.01em;line-height:1;padding:7px 10px;border-radius:999px;white-space:nowrap;cursor:pointer;font-family:inherit;flex:0 0 auto;}',
    '.aidodo-hdr-slogan::before{content:"";width:6px;height:6px;border-radius:50%;background:linear-gradient(135deg,var(--ab-orange),var(--ab-amber));flex:0 0 auto;}',
    '.aidodo-hdr-slogan:hover{background:rgba(248,152,40,.18);}',
    '@media (min-width:1340px){.aidodo-hdr-slogan{display:inline-flex;}}',
    '@media (max-width:430px){.top-inner .brand.aidodo-branded{gap:6px !important;}.top-inner .brand.aidodo-branded img.aidodo-brand-img{height:20px !important;}}',
    /* 모달 */
    '#aidodo-brand-modal{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:18px;box-sizing:border-box;font-family:Pretendard,"Pretendard Variable",-apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic","Apple SD Gothic Neo",sans-serif;color:var(--ab-ink);}',
    '#aidodo-brand-modal[hidden]{display:none !important;}',
    '#aidodo-brand-modal .ab-backdrop{position:absolute;inset:0;background:rgba(15,17,26,.62);backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px);}',
    '#aidodo-brand-modal .ab-dialog{position:relative;width:min(720px,100%);max-height:min(94vh,880px);overflow-y:auto;background:#fff;border-radius:22px;box-shadow:0 30px 80px rgba(0,0,0,.35);padding:22px 26px 16px;box-sizing:border-box;text-align:left;-webkit-overflow-scrolling:touch;}',
    '#aidodo-brand-modal .ab-x{position:absolute;top:12px;right:12px;width:38px;height:38px;border-radius:50%;border:1px solid #eee3d8;background:#fff8f1;color:#6b5b4a;font-size:20px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0;font-family:inherit;}',
    '#aidodo-brand-modal .ab-x:hover{background:#ffedd9;color:#3d2a17;}',
    '#aidodo-brand-modal .ab-head{display:flex;flex-direction:column;align-items:center;text-align:center;gap:6px;margin:0 0 6px;}',
    '#aidodo-brand-modal .ab-full{width:min(228px,60%);height:auto;display:block;margin:0 auto 2px;}',
    '#aidodo-brand-modal .ab-kicker{margin:0;font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;color:var(--ab-orange);}',
    '#aidodo-brand-modal h2.ab-title{margin:2px 0 0;font-size:clamp(20px,3.4vw,26px);font-weight:850;letter-spacing:-.02em;line-height:1.25;color:var(--ab-ink);}',
    '#aidodo-brand-modal .ab-slogan{margin:4px 0 0;font-size:clamp(19px,3.6vw,26px);font-weight:850;letter-spacing:-.02em;line-height:1.28;background:linear-gradient(100deg,var(--ab-orange),var(--ab-amber));-webkit-background-clip:text;background-clip:text;color:transparent;}',
    '#aidodo-brand-modal .ab-rule{height:1px;background:linear-gradient(90deg,rgba(248,104,0,.35),rgba(248,152,40,.12),transparent);margin:11px 0 10px;border:0;}',
    '#aidodo-brand-modal ol.ab-meanings{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:9px;}',
    '#aidodo-brand-modal ol.ab-meanings li{display:flex;gap:12px;align-items:flex-start;background:#fffaf5;border:1px solid #fbe7d2;border-radius:14px;padding:10px 13px;}',
    '#aidodo-brand-modal .ab-num{flex:0 0 auto;width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,var(--ab-orange),var(--ab-amber));color:#fff;font-weight:850;font-size:13.5px;display:flex;align-items:center;justify-content:center;margin-top:1px;}',
    '#aidodo-brand-modal .ab-mt{margin:0 0 3px;font-size:14.5px;font-weight:800;letter-spacing:-.01em;color:#3a1f07;}',
    '#aidodo-brand-modal .ab-md{margin:0;font-size:13.5px;line-height:1.62;color:#4b3a2a;word-break:keep-all;overflow-wrap:anywhere;}',
    '#aidodo-brand-modal .ab-org{margin:11px 0 0;background:#f7f8fa;border:1px solid #e8ebf0;border-radius:14px;padding:10px 13px;font-size:12.5px;line-height:1.6;color:#3d4654;}',
    '#aidodo-brand-modal .ab-org b{color:var(--ab-ink);font-weight:800;}',
    '#aidodo-brand-modal .ab-org .ab-org-t{margin:0 0 4px;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#8a94a4;}',
    '#aidodo-brand-modal .ab-org p{margin:0;}',
    '#aidodo-brand-modal .ab-actions{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end;margin:12px 0 0;}',
    '#aidodo-brand-modal .ab-btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;border-radius:999px;padding:10px 18px;font-size:13.5px;font-weight:800;line-height:1;cursor:pointer;text-decoration:none;border:1px solid #ecd9c5;background:#fff;color:#4a3520;font-family:inherit;}',
    '#aidodo-brand-modal .ab-btn:hover{background:#fff5e9;}',
    '#aidodo-brand-modal .ab-btn.ab-primary{border-color:transparent;background:linear-gradient(100deg,var(--ab-orange),var(--ab-amber));color:#fff;box-shadow:0 6px 16px rgba(248,104,0,.28);}',
    '#aidodo-brand-modal .ab-langs{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:center;margin:10px 0 0;padding-top:9px;border-top:1px solid #f1ece5;}',
    '#aidodo-brand-modal .ab-langs span{font-size:11px;color:#98a2b3;font-weight:700;margin-right:2px;}',
    '#aidodo-brand-modal .ab-langs button{border:1px solid #e7dfd5;background:#fff;color:#6a5a48;border-radius:999px;padding:5px 10px;font-size:11px;font-weight:800;letter-spacing:.04em;cursor:pointer;font-family:inherit;line-height:1;}',
    '#aidodo-brand-modal .ab-langs button[aria-pressed="true"]{background:linear-gradient(100deg,var(--ab-orange),var(--ab-amber));color:#fff;border-color:transparent;}',
    '@media (max-width:520px){#aidodo-brand-modal{padding:10px;}#aidodo-brand-modal .ab-dialog{padding:22px 15px 16px;border-radius:18px;max-height:94vh;}#aidodo-brand-modal .ab-x{top:8px;right:8px;width:34px;height:34px;}#aidodo-brand-modal ol.ab-meanings li{padding:11px 11px;gap:9px;}#aidodo-brand-modal .ab-actions{justify-content:stretch;}#aidodo-brand-modal .ab-actions>*{flex:1 1 auto;}}',
    /* 푸터 브랜드 스트립 */
    '.aidodo-brand-strip{width:100%;box-sizing:border-box;margin:18px 0 0;padding:16px 14px 0;border-top:1px solid rgba(128,128,128,.25);}',
    '.aidodo-brand-strip-in{max-width:1120px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;justify-content:space-between;text-align:left;}',
    '.aidodo-brand-trigger{display:inline-flex;align-items:center;gap:9px;border:0;background:transparent;padding:4px 2px;cursor:pointer;font-family:inherit;color:inherit;text-align:left;border-radius:10px;}',
    '.aidodo-brand-trigger:hover{background:rgba(248,152,40,.10);}',
    '.aidodo-brand-trigger img{height:26px;width:auto;display:block;flex:0 0 auto;}',
    '.aidodo-brand-trigger .ab-st-t{display:flex;flex-direction:column;line-height:1.2;gap:1px;}',
    '.aidodo-brand-trigger .ab-st-b{font-weight:850;font-size:13px;letter-spacing:.08em;}',
    '.aidodo-brand-trigger .ab-st-s{font-size:12px;font-weight:700;color:#F86800;letter-spacing:-.01em;}',
    '.aidodo-brand-strip .ab-st-legal{font-size:11.5px;line-height:1.55;opacity:.78;flex:1 1 260px;min-width:0;}',
    '.aidodo-brand-strip .ab-st-more{display:inline-flex;align-items:center;gap:5px;border:1px solid rgba(248,104,0,.4);background:transparent;color:#F86800;border-radius:999px;padding:7px 12px;font-size:11.5px;font-weight:800;cursor:pointer;font-family:inherit;white-space:nowrap;line-height:1;}',
    '.aidodo-brand-strip .ab-st-more:hover{background:rgba(248,152,40,.12);}',
    /* 대표 허브 본문 브랜드 섹션 */
    'section.aidodo-brand-section{background:linear-gradient(180deg,#fffaf5 0%,#fff 100%);border-top:1px solid #fbe2c8;border-bottom:1px solid #f6e7d6;padding:clamp(36px,6vw,68px) 18px;scroll-margin-top:84px;box-sizing:border-box;color:var(--ab-ink);font-family:Pretendard,"Pretendard Variable",-apple-system,BlinkMacSystemFont,"Segoe UI","Malgun Gothic",sans-serif;}',
    'section.aidodo-brand-section .ab-sec-in{max-width:980px;margin:0 auto;text-align:center;}',
    'section.aidodo-brand-section .ab-kicker{margin:0;font-size:11px;font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:var(--ab-orange);}',
    'section.aidodo-brand-section .ab-sec-logo{width:min(340px,66%);height:auto;display:block;margin:14px auto 8px;}',
    'section.aidodo-brand-section .ab-slogan{margin:0;font-size:clamp(24px,4.6vw,40px);font-weight:850;letter-spacing:-.025em;line-height:1.25;background:linear-gradient(100deg,var(--ab-orange),var(--ab-amber));-webkit-background-clip:text;background-clip:text;color:transparent;}',
    'section.aidodo-brand-section h2.ab-sec-title{margin:6px 0 0;font-size:clamp(15px,2.2vw,18px);font-weight:800;color:#5a4632;letter-spacing:-.01em;}',
    'section.aidodo-brand-section ol.ab-meanings{list-style:none;margin:26px 0 0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;text-align:left;}',
    'section.aidodo-brand-section ol.ab-meanings li{display:flex;flex-direction:column;gap:8px;background:#fff;border:1px solid #fbe7d2;border-radius:16px;padding:18px 16px;box-shadow:0 8px 22px rgba(248,104,0,.06);}',
    'section.aidodo-brand-section .ab-num{width:30px;height:30px;border-radius:50%;background:linear-gradient(135deg,var(--ab-orange),var(--ab-amber));color:#fff;font-weight:850;font-size:14px;display:flex;align-items:center;justify-content:center;}',
    'section.aidodo-brand-section .ab-mt{margin:0;font-size:15px;font-weight:850;letter-spacing:-.01em;color:#3a1f07;word-break:keep-all;}',
    'section.aidodo-brand-section .ab-md{margin:0;font-size:13.5px;line-height:1.7;color:#54402c;word-break:keep-all;overflow-wrap:anywhere;}',
    'section.aidodo-brand-section .ab-sec-org{margin:22px auto 0;max-width:760px;background:#fff;border:1px solid #f0e4d6;border-radius:16px;padding:14px 18px;font-size:13px;line-height:1.7;color:#4b5563;}',
    'section.aidodo-brand-section .ab-sec-org b{color:var(--ab-ink);font-weight:800;}',
    'section.aidodo-brand-section .ab-sec-org p{margin:0;}',
    'section.aidodo-brand-section .ab-sec-actions{margin:16px 0 0;display:flex;justify-content:center;gap:8px;flex-wrap:wrap;}',
    'section.aidodo-brand-section .ab-btn{display:inline-flex;align-items:center;justify-content:center;border-radius:999px;padding:11px 20px;font-size:13.5px;font-weight:800;line-height:1;cursor:pointer;text-decoration:none;border:1px solid transparent;background:linear-gradient(100deg,var(--ab-orange),var(--ab-amber));color:#fff;box-shadow:0 8px 18px rgba(248,104,0,.22);font-family:inherit;}',
    '@media (max-width:760px){section.aidodo-brand-section ol.ab-meanings{grid-template-columns:1fr;}}'
  ].join('\n');

  function injectCss() {
    if (document.getElementById('aidodo-brand-css')) return;
    var st = document.createElement('style');
    st.id = 'aidodo-brand-css';
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  /* ── DOM 도우미 ─────────────────────────────────────── */
  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  function markImg(thumb) {
    var img = document.createElement('img');
    img.src = thumb || LOGO_MARK;
    img.alt = '';
    img.className = 'aidodo-brand-img';
    img.setAttribute('aria-hidden', 'false');
    img.setAttribute('role', 'button');
    img.setAttribute('tabindex', '0');
    img.decoding = 'async';
    img.loading = 'eager';
    return img;
  }

  /* ── 모달 ───────────────────────────────────────────── */
  var modal = null, dialog = null;

  function buildModal() {
    modal = el('div', 'aidodo-brand-modal');
    modal.id = 'aidodo-brand-modal';
    modal.hidden = true;
    modal.innerHTML =
      '<div class="ab-backdrop" data-ab-close></div>' +
      '<div class="ab-dialog" role="dialog" aria-modal="true" aria-labelledby="aidodoBrandModalTitle" tabindex="-1">' +
        '<button type="button" class="ab-x" data-ab-close aria-label="닫기">✕</button>' +
        '<div class="ab-head">' +
          '<img class="ab-full" src="' + LOGO_FULL + '" alt="">' +
          '<p class="ab-kicker"></p>' +
          '<h2 class="ab-title" id="aidodoBrandModalTitle"></h2>' +
          '<p class="ab-slogan"></p>' +
        '</div>' +
        '<hr class="ab-rule">' +
        '<ol class="ab-meanings"></ol>' +
        '<div class="ab-org"><p class="ab-org-t"></p><p class="ab-org-l"></p><p class="ab-org-a"></p></div>' +
        '<div class="ab-actions">' +
          '<a class="ab-btn ab-primary" data-ab-home href="#top"></a>' +
          '<button type="button" class="ab-btn" data-ab-close></button>' +
        '</div>' +
        '<div class="ab-langs"><span data-ab-lang-label></span></div>' +
      '</div>';
    document.body.appendChild(modal);
    dialog = modal.querySelector('.ab-dialog');
    modal.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-ab-close]')) { closeModal(); return; }
      var lg = ev.target.closest('[data-ab-lang]');
      if (lg) { modalLang = lg.getAttribute('data-ab-lang'); renderModal(); }
    });
    modal.querySelector('[data-ab-home]').addEventListener('click', function () { closeModal(); });
    modal.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') { ev.preventDefault(); closeModal(); }
      if (ev.key === 'Tab') {
        var f = modal.querySelectorAll('button, [href], [tabindex]:not([tabindex="-1"])');
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
        else if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
      }
    });
  }

  function fillMeanings(ol, tr) {
    ol.innerHTML = '';
    for (var i = 0; i < tr.meanings.length; i++) {
      var m = tr.meanings[i];
      var li = el('li', '');
      li.innerHTML = '<span class="ab-num">' + (i + 1) + '</span><div class="ab-mw"><p class="ab-mt">' + esc(m.t) + '</p><p class="ab-md">' + m.d + '</p></div>';
      ol.appendChild(li);
    }
  }

  function renderModal() {
    if (!modal) return;
    var lang = modalLang || curLang;
    var tr = T[lang] || T.ko;
    modal.setAttribute('data-lang', lang);
    modal.querySelector('.ab-full').alt = tr.logoAlt;
    modal.querySelector('.ab-kicker').textContent = tr.kicker;
    modal.querySelector('.ab-title').textContent = tr.title;
    modal.querySelector('.ab-slogan').textContent = tr.slogan;
    fillMeanings(modal.querySelector('ol.ab-meanings'), tr);
    modal.querySelector('.ab-org-t').textContent = tr.orgTitle;
    modal.querySelector('.ab-org-l').innerHTML = '<b>' + esc(tr.legal) + '</b> · ' + esc(tr.intro);
    modal.querySelector('.ab-org-a').textContent = tr.address;
    var home = modal.querySelector('[data-ab-home]');
    home.textContent = tr.homeBtn;
    var src = document.querySelector('header .brand, header .pl-brand, header a[class*="brand"]');
    var href = src && src.getAttribute && src.getAttribute('href');
    if (!href || href.charAt(0) === '#') {
      // 해시 링크는 그대로 쓰되, 없으면 현재 사이트 첫 화면으로
      home.setAttribute('href', href || (location.pathname.split('/').slice(0, 2).join('/') + '/'));
    } else {
      home.setAttribute('href', href);
    }
    modal.querySelector('[data-ab-close].ab-btn').textContent = tr.closeBtn;
    modal.querySelector('.ab-x').setAttribute('aria-label', tr.closeBtn);
    modal.querySelector('[data-ab-lang-label]').textContent = tr.langLabel;
    var box = modal.querySelector('.ab-langs');
    box.querySelectorAll('[data-ab-lang]').forEach(function (b) { b.remove(); });
    for (var i = 0; i < LANGS.length; i++) {
      var b = el('button', '');
      b.type = 'button';
      b.setAttribute('data-ab-lang', LANGS[i]);
      b.setAttribute('aria-pressed', LANGS[i] === lang ? 'true' : 'false');
      b.textContent = LANG_LABEL[LANGS[i]];
      box.appendChild(b);
    }
  }

  function openModal(lang) {
    if (!modal) buildModal();
    curLang = detectLang();
    modalLang = lang || null;
    renderModal();
    lastFocus = document.activeElement;
    modal.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    var x = modal.querySelector('.ab-x');
    if (x) { try { x.focus({ preventScroll: true }); } catch (e) {} }
  }

  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.documentElement.style.overflow = '';
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus({ preventScroll: true }); } catch (e) {} }
  }

  /* ── 로고 교체 · 슬로건 ───────────────────────────────── */
  function bindTrigger(node) {
    node.style.cursor = 'pointer';
    node.addEventListener('click', function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      openModal();
    });
    node.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ev.stopPropagation(); openModal(); }
    });
  }

  function upgradeBrand(elx) {
    if (!elx || elx.getAttribute('data-aidodo-branded') === '1') return;
    elx.setAttribute('data-aidodo-branded', '1');
    /* 2026-12-21: 로고를 HTML에 정적으로 박아 두었다(첫 프레임부터 새 로고).
       이미 정적 img 가 있으면 다시 만들지 않고 클릭 모달만 연결한다. */
    var img = elx.querySelector('img.aidodo-brand-img');
    if (!img) {
      var old = elx.querySelector('.brand-mark, .brand-dot, .pl-logo, .logo, .mark');
      img = markImg();
      if (old) { old.parentNode.replaceChild(img, old); }
      else { elx.insertBefore(img, elx.firstChild); }
    } else {
      if (!img.hasAttribute('role')) img.setAttribute('role', 'button');
      if (!img.hasAttribute('tabindex')) img.setAttribute('tabindex', '0');
      if (img.getAttribute('alt') === null) img.setAttribute('alt', '');
    }
    // cs.aidodo.kr: .brand 안에 h1 + p 가 세로로 쌓여 있음 → 텍스트 묶음으로 감싸 로고 옆에 세운다
    var h1 = elx.querySelector(':scope > h1');
    if (h1) {
      var stack = el('span', 'aidodo-brand-stack');
      var kids = Array.prototype.slice.call(elx.children);
      for (var i = 0; i < kids.length; i++) {
        if (kids[i] !== img) stack.appendChild(kids[i]);
      }
      elx.appendChild(stack);
      elx.classList.add('aidodo-has-stack');
    }
    elx.classList.add('aidodo-branded');
    img.setAttribute('title', (T[curLang] || T.ko).openAria);
    img.setAttribute('aria-label', (T[curLang] || T.ko).openAria);
    bindTrigger(img);
  }

  function upgradeAll() {
    var nodes = document.querySelectorAll('.brand, .rail-brand, .pl-brand, .sd-brand');
    for (var i = 0; i < nodes.length; i++) upgradeBrand(nodes[i]);
    // 푸터의 작은 브랜드 마크(svg.fm · .foot-brand .brand-mark)
    var fm = document.querySelectorAll('svg.fm, .foot-brand .brand-mark');
    for (var j = 0; j < fm.length; j++) {
      var s = fm[j];
      if (s.getAttribute('data-aidodo-branded') === '1') continue;
      s.setAttribute('data-aidodo-branded', '1');
      var im = markImg();
      im.classList.add('aidodo-brand-img-fm');
      im.setAttribute('role', 'img');
      im.setAttribute('tabindex', '-1');
      s.parentNode.replaceChild(im, s);
    }
  }

  function addHeaderSlogan() {
    if (document.querySelector('.aidodo-hdr-slogan')) return;
    var brand = document.querySelector('header .brand, header .pl-brand');
    if (!brand || !brand.parentNode) return;
    var chip = el('button', 'aidodo-hdr-slogan');
    chip.type = 'button';
    chip.setAttribute('data-aidodo-slogan', '1');
    chip.setAttribute('aria-label', (T[curLang] || T.ko).openAria);
    chip.textContent = (T[curLang] || T.ko).slogan;
    chip.addEventListener('click', function (ev) { ev.preventDefault(); openModal(); });
    brand.parentNode.insertBefore(chip, brand.nextSibling);
  }

  function addFooterStrip() {
    var foot = document.querySelector('footer');
    if (!foot || foot.querySelector('.aidodo-brand-strip')) return;
    var strip = el('div', 'aidodo-brand-strip');
    strip.innerHTML =
      '<div class="aidodo-brand-strip-in">' +
        '<button type="button" class="aidodo-brand-trigger" data-ab-open>' +
          '<img src="' + LOGO_MARK + '" alt="">' +
          '<span class="ab-st-t"><span class="ab-st-b">AIDODO</span><span class="ab-st-s" data-ab-slogan></span></span>' +
        '</button>' +
        '<button type="button" class="ab-st-more" data-ab-open></button>' +
      '</div>';
    foot.appendChild(strip);
    strip.querySelectorAll('[data-ab-open]').forEach(function (b) {
      b.addEventListener('click', function (ev) { ev.preventDefault(); openModal(); });
    });
  }

  function addStorySection() {
    if (document.getElementById('brand-story')) return;
    var foot = document.querySelector('footer');
    var sec = el('section', 'aidodo-brand-section');
    sec.id = 'brand-story';
    sec.setAttribute('aria-labelledby', 'aidodoBrandStoryTitle');
    sec.innerHTML =
      '<div class="ab-sec-in">' +
        '<p class="ab-kicker" data-ab-kicker></p>' +
        '<img class="ab-sec-logo" src="' + LOGO_FULL + '" alt="">' +
        '<p class="ab-slogan" data-ab-slogan></p>' +
        '<h2 class="ab-sec-title" id="aidodoBrandStoryTitle" data-ab-sec-title></h2>' +
        '<ol class="ab-meanings"></ol>' +
        '<div class="ab-sec-org"><p data-ab-org></p></div>' +
        '<div class="ab-sec-actions"><button type="button" class="ab-btn" data-ab-open></button></div>' +
      '</div>';
    if (foot && foot.parentNode) foot.parentNode.insertBefore(sec, foot);
    else document.body.appendChild(sec);
    sec.querySelector('[data-ab-open]').addEventListener('click', function () { openModal(); });
  }

  function refreshTexts() {
    var tr = t();
    var chip = document.querySelector('.aidodo-hdr-slogan');
    if (chip) { chip.textContent = tr.slogan; chip.setAttribute('aria-label', tr.openAria); }
    var strip = document.querySelector('.aidodo-brand-strip');
    if (strip) {
      strip.querySelector('[data-ab-slogan]').textContent = tr.slogan;
      strip.querySelector('.ab-st-more').textContent = tr.moreBtn;
    }
    var sec = document.getElementById('brand-story');
    if (sec) {
      sec.querySelector('[data-ab-kicker]').textContent = tr.kicker;
      sec.querySelector('img.ab-sec-logo').alt = tr.logoAlt;
      sec.querySelector('[data-ab-slogan]').textContent = tr.slogan;
      sec.querySelector('[data-ab-sec-title]').textContent = tr.meaningsTitle;
      fillMeanings(sec.querySelector('ol.ab-meanings'), tr);
      sec.querySelector('[data-ab-org]').innerHTML = '<b>' + esc(tr.legal) + '</b> · ' + esc(tr.intro) + ' · ' + esc(tr.address);
      sec.querySelector('[data-ab-open]').textContent = tr.moreBtn;
    }
    var imgs = document.querySelectorAll('img.aidodo-brand-img');
    for (var i = 0; i < imgs.length; i++) {
      imgs[i].setAttribute('title', tr.openAria);
      imgs[i].setAttribute('aria-label', tr.openAria);
    }
    if (modal && !modal.hidden) renderModal();
  }

  function watchLang() {
    // 사이트 언어 전환(셀렉트 변경·html lang 변경)을 감지해 주입 문구를 다시 그린다
    document.addEventListener('change', function (ev) {
      var tg = ev.target;
      if (tg && tg.tagName === 'SELECT' && (((tg.id || '').toLowerCase().indexOf('lang') >= 0) || (tg.hasAttribute && tg.hasAttribute('data-lang-select')))) {
        setTimeout(function () { curLang = detectLang(); refreshTexts(); }, 30);
      }
    }, true);
    try {
      var mo = new MutationObserver(function () {
        var nl = detectLang();
        if (nl !== curLang) { curLang = nl; refreshTexts(); }
      });
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
    } catch (e) {}
    window.addEventListener('aidodo:lang', function (ev) {
      var nl = normLang(ev && ev.detail && (ev.detail.lang || ev.detail)) || detectLang();
      curLang = nl; refreshTexts();
    });
  }

  function init() {
    injectCss();
    curLang = detectLang();
    upgradeAll();
    addHeaderSlogan();
    addFooterStrip();
    var sc = SCRIPT_EL || document.querySelector('script[src*="aidodo-brand.js"]');
    if (sc && sc.getAttribute('data-brand-story') === '1') addStorySection();
    refreshTexts();
    watchLang();
    window.AIDODO_BRAND = {
      version: VER,
      open: openModal,
      close: closeModal,
      detectLang: detectLang,
      get lang() { return curLang; },
      setLang: function (l) { var n = normLang(l); if (n) { curLang = n; refreshTexts(); } }
    };
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
