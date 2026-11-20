/* ============================================================
   site.js — shared behavior for every page on jeremiahdillon.com
   1. Copy buttons on code windows.
   2. Theme button (footer): cycles System → Light → Dark and
      remembers the choice in localStorage.
   3. Markdown button (footer): shows the page's generated
      index.md (tools/md.py) in place of the page, for "bot view".
      Deliberately not remembered: a reload or another page always
      shows the normal page. Without JS it is a plain link to the file.

   Copy buttons are rendered hidden in the HTML and revealed here,
   so they never appear without JS.

   <button class="code-copy" hidden>Copy</button> copies the
   window's <pre> text. Add data-copy-source="jsonld" to copy every
   JSON-LD block on the page instead, pretty-printed (one block as an
   object, several as an array).
   ============================================================ */
(function () {
  function sourceText(btn) {
    if (btn.getAttribute('data-copy-source') === 'jsonld') {
      var blocks = document.querySelectorAll('script[type="application/ld+json"]');
      var raw = Array.prototype.map.call(blocks, function (s) { return s.textContent.trim(); });
      try {
        var data = raw.map(function (t) { return JSON.parse(t); });
        return JSON.stringify(data.length === 1 ? data[0] : data, null, 2);
      } catch (e) {
        return raw.join('\n\n');
      }
    }
    var win = btn.closest('.code-window');
    var pre = win && win.querySelector('pre');
    return pre ? pre.textContent : '';
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy') ? resolve() : reject(); }
      catch (e) { reject(e); }
      finally { document.body.removeChild(ta); }
    });
  }

  /* ---------- Theme: System → Light → Dark ---------- */
  var THEMES = ['system', 'light', 'dark'];
  var THEME_NAMES = { system: 'System', light: 'Light', dark: 'Dark' };
  var THEME_COLORS = { light: '#fbfbfb', dark: '#0c0c0c' };
  var root = document.documentElement;

  function currentTheme() {
    var t = root.getAttribute('data-theme');
    return t === 'light' || t === 'dark' ? t : 'system';
  }

  function applyTheme(t) {
    if (t === 'system') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', t);
    try {
      if (t === 'system') localStorage.removeItem('theme');
      else localStorage.setItem('theme', t);
    } catch (e) {}
    // Browser UI colour: follow the forced theme, or restore the per-scheme defaults.
    Array.prototype.forEach.call(document.querySelectorAll('meta[name="theme-color"]'), function (m) {
      if (!m.hasAttribute('data-default')) m.setAttribute('data-default', m.getAttribute('content'));
      m.setAttribute('content', t === 'system' ? m.getAttribute('data-default') : THEME_COLORS[t]);
    });
    syncThemeButton();
  }

  function syncThemeButton() {
    var btn = document.querySelector('.theme-toggle');
    if (!btn) return;
    var t = currentTheme();
    var next = THEMES[(THEMES.indexOf(t) + 1) % THEMES.length];
    btn.setAttribute('aria-label', THEME_NAMES[t] + ' theme. Switch to ' + THEME_NAMES[next]);
    btn.title = btn.getAttribute('aria-label');
    Array.prototype.forEach.call(btn.querySelectorAll('[data-icon]'), function (i) {
      i.classList.toggle('on', i.getAttribute('data-icon') === t);
    });
  }

  function initTheme() {
    var btn = document.querySelector('.theme-toggle');
    if (!btn) return;
    btn.hidden = false;
    btn.addEventListener('click', function () {
      var t = currentTheme();
      applyTheme(THEMES[(THEMES.indexOf(t) + 1) % THEMES.length]);
    });
    if (currentTheme() !== 'system') applyTheme(currentTheme());
    else syncThemeButton();
  }

  /* ---------- Markdown ("bot") view ---------- */
  function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // Light syntax highlighting: dim the Markdown markers, keep links live.
  function highlight(md) {
    var inFence = false;
    return md.split('\n').map(function (line) {
      var h = escapeHtml(line);
      if (/^```/.test(line)) { inFence = !inFence; return '<span class="md-mk">' + h + '</span>'; }
      if (inFence) return h;
      h = h.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g,
        '<span class="md-mk">!&#91;</span>$1<span class="md-mk">&#93;(</span><span class="md-url">$2</span><span class="md-mk">)</span>');  // entities: not re-matched as a link
      h = h.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,
        '<span class="md-mk">[</span><a href="$2">$1</a><span class="md-mk">](</span><span class="md-url">$2</span><span class="md-mk">)</span>');
      h = h.replace(/\*\*(.+?)\*\*/g, '<span class="md-mk">**</span><strong>$1</strong><span class="md-mk">**</span>');
      h = h.replace(/^(#{1,6} )(.*)$/, '<span class="md-mk">$1</span><strong>$2</strong>');
      h = h.replace(/^(&gt;\s?|- |\d+\. )/, '<span class="md-mk">$1</span>');
      return h;
    }).join('\n');
  }

  var mdView = null;

  function setMdButton(on) {
    var a = document.querySelector('.md-toggle');
    if (!a) return;
    a.setAttribute('aria-label', on ? 'Back to the page view' : 'View this page as Markdown');
    a.title = a.getAttribute('aria-label');
    Array.prototype.forEach.call(a.querySelectorAll('[data-icon]'), function (i) {
      i.classList.toggle('on', i.getAttribute('data-icon') === (on ? 'human' : 'bot'));
    });
  }

  function showMarkdown(href) {
    return fetch(href, { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.text() : Promise.reject(); })
      .then(function (md) {
        var main = document.querySelector('main');
        mdView = document.createElement('div');
        mdView.className = 'md-view';
        mdView.tabIndex = -1;  // focus target, so the swap is announced
        mdView.setAttribute('aria-label', 'Markdown version of this page');
        var path = new URL(href, location.href).pathname.replace(/^\//, '');
        mdView.innerHTML =
          '<div class="md-bar"><span class="md-path"></span><span class="md-actions">' +
          '<button type="button" class="md-back">View page</button>' +
          '<button type="button" class="md-copy">Copy Markdown</button></span></div>' +
          '<pre class="md-src"></pre>';
        mdView.querySelector('.md-path').textContent = path;
        mdView.querySelector('.md-src').innerHTML = highlight(md);
        var copyBtn = mdView.querySelector('.md-copy');
        copyBtn.addEventListener('click', function () {
          copy(md).then(function () { copyBtn.textContent = 'Copied'; },
                        function () { copyBtn.textContent = 'Copy failed'; })
            .then(function () { setTimeout(function () { copyBtn.textContent = 'Copy Markdown'; }, 1800); });
        });
        // The footer toggle is far below once we jump to the top, so offer the way back here too.
        mdView.querySelector('.md-back').addEventListener('click', hideMarkdown);
        main.insertBefore(mdView, main.firstChild);
        root.classList.add('md-on');
        setMdButton(true);
      });
  }

  function toTop() { window.scrollTo({ top: 0, behavior: 'instant' }); }

  function hideMarkdown() {
    if (mdView) mdView.remove();
    mdView = null;
    root.classList.remove('md-on');
    setMdButton(false);
    toTop();
    var main = document.querySelector('main');
    main.tabIndex = -1;
    main.focus({ preventScroll: true });
  }

  function initMarkdown() {
    var a = document.querySelector('.md-toggle');
    if (!a || !window.fetch) return;
    a.title = a.getAttribute('aria-label');
    a.addEventListener('click', function (e) {
      e.preventDefault();
      if (mdView) { hideMarkdown(); return; }
      showMarkdown(a.href).then(function () {
        toTop();
        mdView.focus({ preventScroll: true });
      }, function () { location.href = a.href; });
    });
  }

  function init() {
    initTheme();
    initMarkdown();
    var buttons = document.querySelectorAll('.code-copy');
    Array.prototype.forEach.call(buttons, function (btn) {
      var label = btn.textContent;
      var timer;
      btn.hidden = false;
      btn.addEventListener('click', function () {
        copy(sourceText(btn)).then(function () {
          btn.textContent = 'Copied';
        }, function () {
          btn.textContent = 'Copy failed';
        }).then(function () {
          clearTimeout(timer);
          timer = setTimeout(function () { btn.textContent = label; }, 1800);
        });
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
