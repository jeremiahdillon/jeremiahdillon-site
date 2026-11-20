/* ============================================================
   site.js — shared behavior for every page on jeremiahdillon.com
   Copy buttons on code windows. A button is rendered hidden in
   the HTML and revealed here, so it never appears without JS.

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

  function init() {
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
