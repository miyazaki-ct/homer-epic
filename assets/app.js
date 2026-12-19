/* 荷马史诗 · 中英对照 — 静态站点渲染器（无框架，hash 路由） */
(function () {
  'use strict';

  var BASE = (document.body && document.body.dataset.base) || './';
  var INLINE = window.__HOMER_INLINE__ || null;
  var state = { site: null, index: null, contentCache: new Map() };
  var currentPosKey = null;
  var saveTimer = null;
  var pendingJump = null;

  function $(sel, root) { return (root || document).querySelector(sel); }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function loadJSON(rel) {
    if (INLINE && Object.prototype.hasOwnProperty.call(INLINE, rel)) {
      return Promise.resolve(INLINE[rel]);
    }
    return fetch(BASE + rel, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status + ' · ' + rel);
      return r.json();
    });
  }

  var ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII',
    'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV'];
  var ZHNUM = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二',
    '十三', '十四', '十五', '十六', '十七', '十八', '十九', '二十', '二十一', '二十二', '二十三', '二十四'];

  function zhNum(n) { return ZHNUM[n] || String(n); }
  function fmt(n) {
    try { return new Intl.NumberFormat('zh-CN').format(n); } catch (e) { return String(n); }
  }

  /* ---------- preferences ---------- */
  var prefs = {
    get: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };

  function applyTheme(cycle) {
    var t = prefs.get('homer:pref:theme', 'auto');
    if (cycle) {
      var order = ['auto', 'dark', 'light'];
      t = order[(order.indexOf(t) + 1) % order.length];
      prefs.set('homer:pref:theme', t);
    }
    var html = document.documentElement;
    if (t === 'auto') { html.removeAttribute('data-theme'); } else { html.setAttribute('data-theme', t); }
    var btn = $('#theme-toggle');
    if (btn) {
      btn.textContent = t === 'dark' ? '\u263E' : (t === 'light' ? '\u2600' : '\u25D0');
      btn.title = '主题：' + ({ auto: '跟随系统', dark: '夜间', light: '日间' }[t]);
      btn.setAttribute('aria-label', btn.title);
    }
  }

  function applyFs() {
    document.documentElement.setAttribute('data-fs', prefs.get('homer:pref:fs', '1'));
  }

  function applyEnPref() {
    document.body.classList.toggle('show-en', prefs.get('homer:pref:en', '0') === '1');
    var b = $('#en-toggle');
    if (b) b.setAttribute('aria-pressed', prefs.get('homer:pref:en', '0') === '1' ? 'true' : 'false');
  }

  function showReadbar(on) {
    var rb = $('#readbar');
    if (rb) rb.hidden = !on;
  }

  /* ---------- routing ---------- */
  function parseRoute() {
    var h = location.hash || '#/';
    var m = h.match(/^#\/read\/([a-z]+)\/(\d+)(?:\/p(\d+))?$/);
    if (m) return { view: 'read', epic: m[1], no: parseInt(m[2], 10), anchor: m[3] ? parseInt(m[3], 10) : null };
    if (h === '#/' || h === '#' || h === '') return { view: 'home' };
    return { view: '404' };
  }

  function route() {
    var r = parseRoute();
    currentPosKey = null;
    if (r.view === 'home') { showReadbar(false); return renderHome(); }
    if (r.view === 'read') return renderRead(r.epic, r.no, r.anchor);
    showReadbar(false);
    renderNotFound();
    window.scrollTo(0, 0);
    return null;
  }

  /* ---------- home ---------- */
  function renderHome() {
    var site = state.site, index = state.index;
    var main = $('#main');
    document.title = site.name + ' · 中英对照重译';

    var hero =
      '<section class="hero">' +
      '<span class="kicker">' + esc(site.kicker) + '</span>' +
      '<h1>' + esc(site.name) + '</h1>' +
      '<p class="latin">' + esc(site.latin) + '</p>' +
      '<p class="lede">' + esc(site.tagline) + '</p>' +
      '<div class="stats">' +
      '<div><b>' + index.stats.translated + '</b>已译卷 / 共 ' + index.stats.total + ' 卷</div>' +
      '<div><b>' + fmt(index.stats.zh_chars) + '</b>中文译文（字）</div>' +
      '<div><b>1919 · 1924</b>Murray 底本年份</div>' +
      '</div>' +
      '</section>';

    var search =
      '<div class="searchwrap">' +
      '<div class="searchbox">' +
      '<input id="q" type="search" placeholder="在已译卷中搜索：人名、情节、任意词句" aria-label="搜索已译卷" />' +
      '<span class="hint">已译 ' + index.stats.translated + ' 卷</span>' +
      '</div>' +
      '<ul class="searchresults" id="results" hidden></ul>' +
      '</div>';

    var sections = site.epics.map(function (ep) {
      var books = index.books.filter(function (b) { return b.epic === ep.id; }).sort(function (a, b) { return a.no - b.no; });
      var done = books.filter(function (b) { return b.status === 'translated'; }).length;
      var cards = books.map(function (b) {
        var rn = '<span class="rn">' + ROMAN[b.no] + '.</span>';
        if (b.status === 'translated') {
          return '<a class="bookcard" href="#/read/' + b.epic + '/' + b.no + '">' + rn +
            '<span class="bk-no">' + esc(ep.latin) + ' · 第 ' + b.no + ' 卷</span>' +
            '<div class="bk-title">' + esc(b.title_zh) + '</div>' +
            '<div class="bk-sum">' + esc(b.summary || '') + '</div>' +
            '<span class="tag done">已译</span></a>';
        }
        return '<div class="bookcard pending">' + rn +
          '<span class="bk-no">第 ' + b.no + ' 卷</span>' +
          '<div class="bk-title" style="color:var(--ink-faint)">—</div>' +
          '<div class="bk-sum">正文待译，按卷发布。</div>' +
          '<span class="tag todo">待译</span></div>';
      }).join('');
      return '<section class="epic-section" id="epic-' + ep.id + '">' +
        '<div class="epic-head"><h2>' + esc(ep.name) + '</h2>' +
        '<span class="latin">' + esc(ep.latin) + '</span>' +
        '<span class="count">已译 ' + done + ' / ' + books.length + ' 卷 · ' + esc(ep.lines) + '</span></div>' +
        '<p class="epic-note">' + esc(ep.note) + '</p>' +
        '<div class="bookgrid">' + cards + '</div>' +
        '</section>';
    }).join('');

    var preface = '<section class="preface" id="preface"><h2>体例说明</h2>' +
      site.intro.map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') +
      '</section>';

    main.innerHTML = hero + search + sections + preface;

    $('#colophon-text').innerHTML =
      '原文：荷马《伊利亚特》《奥德赛》。英译底本：A. T. Murray, Loeb Classical Library（1919 / 1924），公有领域。' +
      '<br/>中文译文由 AI 依据底本精译并经逐段校对；署名与授权方式待定。扫描件来源：archive.org 公开扫描。';

    bindSearch();
    if (pendingJump) {
      var el = document.getElementById(pendingJump);
      pendingJump = null;
      if (el) el.scrollIntoView({ block: 'start' });
    } else {
      window.scrollTo(0, 0);
    }
  }

  /* ---------- search ---------- */
  function bindSearch() {
    var input = $('#q');
    if (!input) return;
    var timer = null;
    input.addEventListener('input', function () {
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () { runSearch(input.value); }, 200);
    });
  }

  function snippet(src, idx, q) {
    var start = Math.max(0, idx - 48);
    var end = Math.min(src.length, idx + q.length + 48);
    var before = src.slice(start, idx);
    var hit = src.slice(idx, idx + q.length);
    var after = src.slice(idx + q.length, end);
    return (start > 0 ? '…' : '') + esc(before) + '<mark>' + esc(hit) + '</mark>' + esc(after) + (end < src.length ? '…' : '');
  }

  function runSearch(raw) {
    var ul = $('#results');
    if (!ul) return;
    var q = (raw || '').trim().toLowerCase();
    if (!q) { ul.hidden = true; ul.innerHTML = ''; return; }
    var books = state.index.books.filter(function (b) { return b.status === 'translated'; });
    var jobs = books.filter(function (b) { return (b.search || '').toLowerCase().indexOf(q) >= 0; }).slice(0, 10);
    var token = ++runSearch.token;

    Promise.all(jobs.map(function (b) {
      var key = b.epic + '-' + b.no;
      return loadJSON('data/books/' + key + '.json').then(function (content) {
        state.contentCache.set(key, content);
        for (var i = 0; i < content.paragraphs.length; i++) {
          var p = content.paragraphs[i];
          var hz = (p.zh || '').toLowerCase();
          var pos = hz.indexOf(q);
          if (pos >= 0) return { b: b, p: p, html: snippet(p.zh, pos, q) };
          var he = (p.en || '').toLowerCase();
          pos = he.indexOf(q);
          if (pos >= 0) return { b: b, p: p, html: snippet(p.en, pos, q) };
        }
        return { b: b, p: null, html: '' };
      }).catch(function () { return { b: b, p: null, html: '' }; });
    })).then(function (rows) {
      if (token !== runSearch.token) return;
      var items = rows.filter(function (r) { return r.p; }).map(function (r) {
        var ep = state.site.epics.filter(function (e) { return e.id === r.b.epic; })[0];
        return '<li><a href="#/read/' + r.b.epic + '/' + r.b.no + '/p' + r.p.n + '">' +
          '<span class="r-book">' + esc(ep.name) + ' · 第 ' + r.b.no + ' 卷 · 第 ' + r.p.n + ' 段</span>' +
          '<div class="r-snip">' + r.html + '</div></a></li>';
      });
      if (!items.length) { items = ['<li class="searchempty">没有找到匹配内容。「' + esc(raw.trim()) + '」在已译卷中不存在。</li>']; }
      ul.innerHTML = items.join('');
      ul.hidden = false;
    });
  }
  runSearch.token = 0;

  /* ---------- read ---------- */
  function renderRead(epic, no, anchor) {
    var ep = state.site.epics.filter(function (e) { return e.id === epic; })[0];
    var book = state.index.books.filter(function (b) { return b.epic === epic && b.no === no; })[0];
    if (!ep || !book || book.status !== 'translated') { showReadbar(false); renderNotFound(); window.scrollTo(0, 0); return; }
    var key = epic + '-' + no;
    var go = function (content) { paintRead(ep, book, content, anchor); };
    if (state.contentCache.has(key)) { go(state.contentCache.get(key)); return; }
    loadJSON('data/books/' + key + '.json').then(function (content) {
      state.contentCache.set(key, content);
      go(content);
    }).catch(function (e) {
      showReadbar(false);
      $('#main').innerHTML = '<div class="notfound"><h1>加载失败</h1><p>' + esc(e.message) + '</p><p><a href="#/">返回目录</a></p></div>';
    });
  }

  function paintRead(ep, book, content, anchor) {
    var main = $('#main');
    document.title = ep.name + ' 第' + zhNum(book.no) + '卷 · ' + state.site.name;
    showReadbar(true);
    $('#read-title').textContent = ep.name + ' · 第 ' + zhNum(book.no) + ' 卷';

    var metaBits = [
      '底本 A. T. Murray（Loeb, ' + (content.source && content.source.year ? content.source.year : '1919 / 1924') + '）',
      content.lines || null,
      '对照 ' + content.paragraphs.length + ' 段',
      '中文 ' + fmt(content.stats.zh_chars) + ' 字',
      (content.edition_status === 'pilot' || content.status === 'pilot' ? 'v0.1 试译首发卷' : '已校对')
    ].filter(Boolean);

    var top = '<div class="readtop">' +
      '<span class="kicker">' + esc(ep.name) + ' · ' + esc(ep.latin) + '</span>' +
      '<h1>第 ' + zhNum(book.no) + ' 卷</h1>' +
      '<div class="readmeta">' + esc(metaBits.join(' ・ ')) + '</div>' +
      (book.summary || book.translator_note ?
        '<div class="readsummary"><b>卷首提要</b><br/>' + esc(book.summary || '') +
        (book.translator_note ? '<br/><span style="font-size:.9em">' + esc(book.translator_note) + '</span>' : '') + '</div>'
        : '') +
      '</div>';

    var paras = content.paragraphs.map(function (p) {
      var ln;
      if (p.from !== undefined && p.from !== null) {
        ln = p.from === p.to ? String(p.from) : p.from + '\u2013' + p.to;
      } else {
        ln = null;
      }
      return '<section class="para" id="p' + p.n + '" data-n="' + p.n + '">' +
        (ln ? '<span class="ln" title="对应 Murray 底本第 ' + p.from + '\u2013' + p.to + ' 行">原书 ' + ln + ' 行</span>' : '') +
        '<p class="zh">' + esc(p.zh) + '</p>' +
        '<p class="en" lang="en">' + esc(p.en) + '</p>' +
        '</section>';
    }).join('');

    var prevNo = book.no - 1, nextNo = book.no + 1;
    var prev = prevNo >= 1 ? navLink(epic(ep), prevNo, '← 第 ' + zhNum(prevNo) + ' 卷') : '<span class="pg none">← 卷首</span>';
    var next = nextNo <= 24 ? navLink(epic(ep), nextNo, '第 ' + zhNum(nextNo) + ' 卷 →') : '<span class="pg none">全卷终 · <a href="#/">返回目录</a></span>';

    function epic(e) { return e.id; }
    function navLink(id, n, text) {
      var b = state.index.books.filter(function (x) { return x.epic === id && x.no === n; })[0];
      if (b && b.status === 'translated') return '<a href="#/read/' + id + '/' + n + '">' + esc(text) + '</a>';
      return '<span class="pg none">第 ' + zhNum(n) + ' 卷（待译）</span>';
    }

    main.innerHTML = top + '<article class="reading" id="reading">' + paras + '</article>' +
      '<div class="booknav">' + prev + next + '</div>';

    currentPosKey = 'homer:pos:' + ep.id + '-' + book.no;

    if (anchor) {
      var el = document.getElementById('p' + anchor);
      if (el) {
        el.scrollIntoView({ block: 'start' });
        el.classList.add('flash');
        setTimeout(function () { el.classList.remove('flash'); }, 1800);
      } else {
        window.scrollTo(0, 0);
      }
    } else {
      var saved = parseFloat(prefs.get(currentPosKey, '0')) || 0;
      if (saved > 0) {
        var max = document.documentElement.scrollHeight - window.innerHeight;
        window.scrollTo(0, Math.round(saved * max));
      } else {
        window.scrollTo(0, 0);
      }
    }
  }

  /* ---------- misc views ---------- */
  function renderNotFound() {
    showReadbar(false);
    document.title = '未找到 · ' + state.site.name;
    $('#main').innerHTML = '<div class="notfound"><h1>没有这一页</h1>' +
      '<p>地址不存在，或该卷尚未发布。</p><p><a href="#/">返回目录</a></p></div>';
  }

  /* ---------- boot ---------- */
  function boot() {
    applyTheme(false);
    applyFs();
    applyEnPref();

    var tt = $('#theme-toggle');
    if (tt) tt.addEventListener('click', function () { applyTheme(true); });

    var et = $('#en-toggle');
    if (et) et.addEventListener('click', function () {
      var on = prefs.get('homer:pref:en', '0') === '1';
      prefs.set('homer:pref:en', on ? '0' : '1');
      applyEnPref();
    });

    var ft = $('#fs-toggle');
    if (ft) ft.addEventListener('click', function () {
      var fs = (parseInt(prefs.get('homer:pref:fs', '1'), 10) + 1) % 3;
      prefs.set('homer:pref:fs', String(fs));
      applyFs();
    });

    var np = $('#nav-preface');
    if (np) np.addEventListener('click', function (e) {
      e.preventDefault();
      if (parseRoute().view === 'home') {
        var el = document.getElementById('preface');
        if (el) el.scrollIntoView({ block: 'start' });
      } else {
        pendingJump = 'preface';
        if (location.hash === '#/' || location.hash === '') { renderHome(); } else { location.hash = '#/'; }
      }
    });

    window.addEventListener('scroll', function () {
      if (!currentPosKey || saveTimer) return;
      saveTimer = setTimeout(function () {
        saveTimer = null;
        if (!currentPosKey) return;
        var max = document.documentElement.scrollHeight - window.innerHeight;
        var ratio = max > 0 ? window.scrollY / max : 0;
        prefs.set(currentPosKey, String(ratio));
      }, 400);
    }, { passive: true });

    window.addEventListener('hashchange', route);

    Promise.all([loadJSON('data/site.json'), loadJSON('data/books.json')]).then(function (res) {
      state.site = res[0];
      state.index = res[1];
      route();
    }).catch(function (e) {
      $('#main').innerHTML = '<div class="notfound"><h1>数据加载失败</h1><p>' + esc(e.message) +
        '</p><p>请通过本地 HTTP 服务器打开（例如 <code>python3 -m http.server</code>），直接双击文件无法读取数据。</p></div>';
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
