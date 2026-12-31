/* ============================================================
 * 花蓮靈糧堂 2027 四季換色（質感版）  season-theme.js
 * 用法：每個網頁在 </head> 前面加一行
 *   <script src="https://kanassimac.github.io/linemenu/season-theme.js"></script>
 * 2027/1/1 00:00（台灣時間）以前不做任何事，維持原本配色
 * 1/1、4/1、7/1、10/1 的 00:00 自動換季；頁面開著不關也會換
 * 預覽：網址後面加 ?season=1～4；加 ?season=0 看原本配色
 * 適用：電子週報、團隊規範、主日敬拜、服事資訊／歌庫查詢、家事認領
 * ============================================================ */
(function () {
  // deep 最深、main 主色、mid 中間色、lt 淡底、bd 框線、bg 頁面底、st 表格間隔、ac 香檳金、gd 深金、gt 金色文字
  var K = ['deep', 'main', 'mid', 'lt', 'bd', 'bg', 'st', 'ac', 'gd', 'gt'];
  var PAL = {
    1: ['#0B1728', '#1F4468', '#4F7FA8', '#E4ECF2', '#B9CAD8', '#F5F8FA', '#EEF3F7', '#E2BD7B', '#C08F45', '#80591A'],
    2: ['#0B1F19', '#235246', '#5C9480', '#E2ECE6', '#B7CDC1', '#F5F8F6', '#EEF4F0', '#E3C382', '#B98F48', '#785A1E'],
    3: ['#2A100D', '#8C3A28', '#CC7752', '#F5E6DA', '#E2C5B0', '#FCF8F5', '#F8F1EB', '#F3C27E', '#CF8A3E', '#8A4E14'],
    4: ['#170F22', '#4A3266', '#8B6FAA', '#EAE3F0', '#CBBED6', '#F8F6FA', '#F3F0F6', '#E2BD7B', '#BD8E4A', '#7D571E']
  };
  var GOAL = {
    main: '建造榮耀主的生命',
    items: ['重整對齊主：竭力認識神的話並落實在生活中來磨塑屬靈生命',
      '委身事奉主：積極接受裝備訓練來投入教會、職場與國度事工',
      '投資傳揚主：努力擺上時間、金錢與其他資源來推動神國開展']
  };
  var TW = 8 * 3600 * 1000, root = document.documentElement;
  var forced = (location.search.match(/[?&]season=([0-4])(?:&|$)/) || [])[1];

  /** 依台灣時間判斷季別；0 = 還沒到 2027，2027 年以後停在第四季 */
  function seasonAt(t) {
    var d = new Date(t + TW), y = d.getUTCFullYear();
    return y < 2027 ? 0 : y > 2027 ? 4 : Math.floor(d.getUTCMonth() / 3) + 1;
  }
  /** 距離下一次換季的毫秒數 */
  function msToNext(t) {
    var list = [[2027, 0], [2027, 3], [2027, 6], [2027, 9]];
    for (var i = 0; i < list.length; i++) {
      var at = Date.UTC(list[i][0], list[i][1], 1) - TW;
      if (at > t) return at - t;
    }
    return Infinity;
  }

  // 依頁面自己的 CSS 變數判斷是哪一種頁面
  var cs = getComputedStyle(root), has = function (v) { return !!cs.getPropertyValue(v).trim(); };
  var skin = has('--pd') ? 'home' : has('--fz') ? 'tools' : has('--blue-lt') ? 'list' : has('--c-primary') ? 'doc' : '';

  var A = ':root[data-season]';
  var css = '';
  for (var q = 1; q <= 4; q++) {
    css += ':root[data-season="' + q + '"]{' + K.map(function (k, i) { return '--s-' + k + ':' + PAL[q][i]; }).join(';') + '}';
  }
  css += A + '{--s-card:radial-gradient(75% 85% at 100% 0%,var(--s-mid) 0%,transparent 100%),linear-gradient(150deg,var(--s-main) 0%,var(--s-deep) 100%);' +
    '--s-bar:linear-gradient(180deg,var(--s-deep) 0%,var(--s-main) 100%);}';

  /** 每行寫「選擇器{樣式}」，自動加上換季條件，優先順序高於原本樣式 */
  function rules(arr) {
    return arr.map(function (r) {
      var i = r.indexOf('{');
      return r.slice(0, i).split(',').map(function (s) { return A + ' ' + s; }).join(',') + r.slice(i);
    }).join('');
  }

  if (skin === 'doc') {          // 電子週報、團隊規範
    css += A + '{--c-primary:var(--s-main);--c-primary-light:var(--s-lt);--c-gold:var(--s-gd);--c-gold-light:var(--s-lt);--c-muted:var(--s-gd);--c-border:var(--s-bd);--c-bg:var(--s-bg)}' + rules([
      '.topbar{background:var(--s-deep)}',
      '.tb-btn.active{background:var(--s-ac);color:var(--s-deep)}',
      '.header{background:var(--s-card);box-shadow:inset 0 -2px 0 var(--s-ac)}',
      '.header-issue{color:var(--s-ac)}',
      '.vision .v-label,.goal .g-label,.devot .book-title{color:var(--s-gt)}',
      '.vision .v-main,.goal .g-main,.acc-title,th,.offering-total .ol,.offering-total .ov,.stat .v,.bp-tl .yr,.bp-quote,.role .rt,.think .tq,.gest .cap .term{color:var(--s-main)}',
      '.acc-chev{border-color:var(--s-gd)}',
      '.acc-hd.open{background:var(--s-bg);box-shadow:inset 0 2px 0 var(--s-ac)}',
      'tr:nth-child(even) td{background:var(--s-st)}',
      '.sub-hd,.prayer-cat h3{color:var(--s-main);border-bottom-color:var(--s-ac)}',
      '.sermon-card,.bp-hero{background:var(--s-card)}',
      '.sermon-card .speaker,.sermon-card .title{color:#FFFFFF}',
      '.sermon-card .ref{color:var(--s-ac)}',
      '.bp-hero .bp-kicker{color:var(--s-ac);opacity:1}',
      '.bp-tag{background:rgba(255,255,255,.12);border-color:var(--s-ac)}',
      '.bp-tl li::before{border-color:var(--s-gd)}',
      '.bp-tl li.now::before{background:var(--s-gd)}',
      '.bp-tl li.now .yr{color:var(--s-gt)}',
      '.bp-quote,.warn{border-left-color:var(--s-gd)}',
      '.stat.hl{background:var(--s-card);border-color:var(--s-main)}',
      '.stat.hl .v{color:var(--s-ac)}',
      '.progress .fill{background:linear-gradient(90deg,var(--s-gd),var(--s-ac))}',
      'a[style*="#6F9CC6"]{background:var(--s-card) !important}'      // 按鈕寫死舊藍色也會自動換
    ]);
  } else if (skin === 'list') {  // 主日敬拜
    css += A + '{--blue:var(--s-main);--blue-dk:var(--s-deep);--blue-lt:var(--s-lt);--gray-1:var(--s-bg);--gray-2:var(--s-lt)}' + rules([
      '.header{background:var(--s-deep)}',
      '.header-date{color:var(--s-ac);opacity:1}',
      '.tabs{background:var(--s-bar)}',
      '.tab-btn.active{box-shadow:inset 0 4px 0 var(--s-ac)}',
      '.song-label[style]{color:var(--s-gt) !important;background:#FBF3E4 !important}',
      '.lyrics-btn:active{background:var(--s-bd)}'
    ]);
  } else if (skin === 'tools') { // 服事資訊、歌庫查詢
    css += A + '{--blue:var(--s-main);--blue-dk:var(--s-deep);--blue-lt:var(--s-lt);--orange:var(--s-gt);--orange-lt:#FBF3E4;--gray-1:var(--s-bg);--gray-2:var(--s-lt)}' + rules([
      '.fontbar button.on{background:var(--s-ac);color:var(--s-deep)}',
      '.tab.on{box-shadow:inset 0 3px 0 var(--s-ac)}',
      '.chip.on,.me-head{background:var(--s-card)}',
      '.me-name{color:#FFFFFF}',
      '.me-sub{color:var(--s-ac)}',
      '.events{border-left-color:var(--s-gd)}',
      '.next-tag,.chip.next::after{background:var(--s-gt)}'
    ]) +
      '@media (max-width:1023px){' + rules(['.fontbar{background:var(--s-deep)}', '.tabs{background:var(--s-bar)}']) + '}' +
      '@media (min-width:1024px){' + rules(['.top::before{background:var(--s-card)}']) + '}';
  } else if (skin === 'home') {  // 家事認領
    css += A + '{--p:var(--s-mid);--pd:var(--s-main);--pl:var(--s-lt);--bd:var(--s-bd);--bg:var(--s-bg)}' + rules([
      '.top{background:var(--s-deep)}',
      '.top button[aria-pressed=true]{background:var(--s-ac);color:var(--s-deep)}',
      'header{background:var(--s-card);box-shadow:inset 0 -2px 0 var(--s-ac)}',
      'header p{color:var(--s-ac)}',
      'nav button[aria-selected=true]{border-color:var(--s-gd)}',
      '.b.main{background:var(--s-card)}',
      'select:disabled{background:var(--s-st)}'
    ]);
  }

  var tag = document.createElement('style');
  tag.textContent = css;
  document.head.appendChild(tag);

  /** 電子週報：年度目標由 2026 換成 2027（內容已是 2027 就不動） */
  function swapGoal() {
    var box = document.querySelector('.goal'), m = box && box.querySelector('.g-main');
    if (!m || m.textContent.trim() !== '活出神兒女的尊榮') return;
    m.textContent = GOAL.main;
    var li = box.querySelectorAll('li');
    GOAL.items.forEach(function (t, i) { if (li[i]) li[i].textContent = t; });
  }

  function apply() {
    var s = forced !== undefined ? +forced : seasonAt(Date.now());
    if (!s) return;
    root.setAttribute('data-season', s);
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', swapGoal);
    else swapGoal();
  }
  /** 等到換季時刻自動套用；最長每 6 小時重新對時一次 */
  function wait() {
    var ms = msToNext(Date.now());
    if (forced !== undefined || ms === Infinity) return;
    setTimeout(function () { apply(); wait(); }, Math.min(ms + 200, 6 * 3600 * 1000));
  }
  apply();
  wait();
  document.addEventListener('visibilitychange', function () { if (!document.hidden) apply(); });
})();
