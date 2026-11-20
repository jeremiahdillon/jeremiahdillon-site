/* ============================================================
   article.js — shared behavior for jeremiahdillon.com/writing/
   A lightweight, dependency-free image lightbox, play-once
   videos (see initVideos below), a "Contents" list built from
   the essay's h2s (initToc), and Older/Newer links read from
   the /writing/ index (initPager), so publishing a new essay
   needs no edits to older ones.
   Click any article image (lead or inline figure) to view it
   enlarged over a dimmed backdrop; click the backdrop, the
   close button, or press Esc to dismiss.
   ============================================================ */
(function () {
  /* ----------------------------------------------------------
     Play-once videos: <video data-play-once muted playsinline
     poster="final-frame.webp">. Starts when scrolled into view,
     plays through once, and holds its final frame. The "Replay"
     link in the caption is always visible; clicking it or the
     video restarts playback from the beginning at any time.
     The poster (the final frame) is what shows when scripts,
     autoplay, or motion are off.
     ---------------------------------------------------------- */
  function initVideos() {
    var videos = document.querySelectorAll('video[data-play-once]');
    if (!videos.length) return;
    var reduceMotion = window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var REPLAY = '↻ Replay';
    var PLAY = '▶ Play';

    Array.prototype.forEach.call(videos, function (v) {
      var poster = v.getAttribute('poster');
      var figure = v.closest('figure');
      var caption = figure && figure.querySelector('figcaption');
      var started = false;

      v.muted = true;
      v.loop = false;

      // Always-visible control in the caption, so nothing shifts when
      // the video ends. Clicking it (or the video) at any point
      // restarts playback from the beginning.
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'video-replay';
      btn.textContent = REPLAY;
      if (caption) caption.appendChild(btn);

      function play() {
        started = true;
        btn.textContent = REPLAY;
        try { v.currentTime = 0; } catch (e) {}
        var p = v.play();
        if (p && p.catch) {
          p.catch(function () {
            // Autoplay refused: fall back to the final-frame poster.
            if (poster) v.setAttribute('poster', poster);
            btn.textContent = PLAY;
          });
        }
      }

      v.addEventListener('click', play);
      btn.addEventListener('click', play);

      if (reduceMotion || !('IntersectionObserver' in window)) {
        btn.textContent = PLAY;
        return;
      }

      // Autoplay path: show the opening frame, not the final one, until it runs.
      v.removeAttribute('poster');
      v.preload = 'auto';

      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting && !started) {
            io.disconnect();
            play();
          }
        });
      }, { threshold: 0.6 });
      io.observe(v);
    });
  }

  /* ----------------------------------------------------------
     Contents: list the essay's h2s in a right-hand rail (shown
     on wide screens by article.css) and mark the one in view.
     Only rendered when an essay has three or more sections.
     ---------------------------------------------------------- */
  function slugify(text) {
    return text.toLowerCase()
      .replace(/['’"]/g, '')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  }

  function initToc() {
    var body = document.querySelector('.article-body');
    if (!body) return;
    var heads = body.querySelectorAll('h2');
    if (heads.length < 3) return;

    var toc = document.createElement('nav');
    toc.className = 'toc';
    toc.setAttribute('aria-label', 'Contents');
    var html = '<p class="label">Contents</p><ul>';
    Array.prototype.forEach.call(heads, function (h) {
      if (!h.id) h.id = slugify(h.textContent);
      html += '<li><a href="#' + h.id + '"></a></li>';
    });
    toc.innerHTML = html + '</ul>';
    var links = toc.querySelectorAll('a');
    Array.prototype.forEach.call(heads, function (h, i) {
      links[i].textContent = h.textContent;
    });
    // Placed before <main> so it comes right after the site nav in
    // reading and tab order; the grid puts it in the right-hand column.
    var main = document.querySelector('main');
    document.body.insertBefore(toc, main);
    document.body.classList.add('has-toc');

    var current = -1;
    function update() {
      var line = window.innerHeight * 0.3;
      var idx = -1;
      for (var i = 0; i < heads.length; i++) {
        if (heads[i].getBoundingClientRect().top <= line) idx = i;
      }
      if (idx === current) return;
      if (current >= 0) links[current].removeAttribute('aria-current');
      if (idx >= 0) links[idx].setAttribute('aria-current', 'true');
      current = idx;
    }
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () { ticking = false; update(); });
    }, { passive: true });
    update();
  }

  /* ----------------------------------------------------------
     Older / Newer: read the essay order from the /writing/
     index (newest first) and link the neighbours of this page.
     Silently does nothing if the index can't be fetched.
     ---------------------------------------------------------- */
  function initPager() {
    var foot = document.querySelector('.article-foot-nav');
    if (!foot || !window.fetch || !window.DOMParser) return;
    var indexUrl = new URL('../', location.href);

    fetch(indexUrl.href, { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.text() : Promise.reject(); })
      .then(function (text) {
        var doc = new DOMParser().parseFromString(text, 'text/html');
        var items = Array.prototype.map.call(
          doc.querySelectorAll('.essay-list .essay-title-link'),
          function (a) {
            return {
              href: new URL(a.getAttribute('href'), indexUrl).pathname,
              title: (a.querySelector('.essay-title') || a).textContent.trim()
            };
          });
        var here = location.pathname.replace(/index\.html$/, '');
        var i = -1;
        items.forEach(function (it, n) { if (it.href === here) i = n; });
        if (i < 0) return;
        var newer = items[i - 1], older = items[i + 1];
        if (!newer && !older) return;

        var pager = document.createElement('nav');
        pager.className = 'article-pager';
        pager.setAttribute('aria-label', 'More essays');
        function link(it, cls, label) {
          var a = document.createElement('a');
          a.className = cls;
          a.href = it.href;
          a.innerHTML = '<span class="label"></span><span class="pager-title"></span>';
          a.firstChild.textContent = label;
          a.lastChild.textContent = it.title;
          pager.appendChild(a);
        }
        if (older) link(older, 'pager-prev', '← Older');
        if (newer) link(newer, 'pager-next', 'Newer →');
        foot.parentNode.insertBefore(pager, foot);
      })
      .catch(function () {});
  }

  function init() {
    initVideos();
    initToc();
    initPager();

    var overlay = document.createElement('div');
    overlay.className = 'lightbox';
    overlay.setAttribute('hidden', '');
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', 'Enlarged image');
    overlay.innerHTML =
      '<button class="lightbox-close" aria-label="Close image">Close [esc]</button>' +
      '<img alt="">';
    document.body.appendChild(overlay);

    var lbImg = overlay.querySelector('img');
    var closeBtn = overlay.querySelector('.lightbox-close');
    var opener = null;

    function open(src, alt, from) {
      opener = from || null;
      lbImg.src = src;
      lbImg.alt = alt || '';
      overlay.removeAttribute('hidden');
      closeBtn.focus();
      // next frame so the opacity transition runs
      requestAnimationFrame(function () { overlay.classList.add('open'); });
      document.body.style.overflow = 'hidden';
    }

    function close() {
      overlay.classList.remove('open');
      document.body.style.overflow = '';
      if (opener) opener.focus();
      opener = null;
      setTimeout(function () {
        overlay.setAttribute('hidden', '');
        lbImg.removeAttribute('src');
      }, 200);
    }

    // Clicking the image keeps it open; clicking anywhere else closes.
    overlay.addEventListener('click', function (e) {
      if (e.target === lbImg) return;
      close();
    });

    var IMG_SEL = '.article-body figure img, .article-lead img';

    // Images open the lightbox from the keyboard too.
    Array.prototype.forEach.call(document.querySelectorAll(IMG_SEL), function (img) {
      img.tabIndex = 0;
      img.setAttribute('role', 'button');
      img.setAttribute('aria-label', 'Enlarge image: ' + (img.alt || 'figure'));
    });

    document.addEventListener('keydown', function (e) {
      if (!overlay.hasAttribute('hidden')) {
        if (e.key === 'Escape') close();
        // The close button is the dialog's only control: keep focus on it.
        else if (e.key === 'Tab') { e.preventDefault(); closeBtn.focus(); }
        return;
      }
      if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches(IMG_SEL)) {
        e.preventDefault();
        open(e.target.currentSrc || e.target.src, e.target.alt, e.target);
      }
    });

    // Delegate clicks from any article image.
    document.addEventListener('click', function (e) {
      var img = e.target.closest(IMG_SEL);
      if (img) open(img.currentSrc || img.src, img.alt, img);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
