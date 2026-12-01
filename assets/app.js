/* cited-whitepaper page script: renders the paper and its sources from the embedded data,
   wires the tabs, citation markers, hover previews and the light/dark switch. */
(function () {
  'use strict';
  var D = JSON.parse(document.getElementById('wp-data').textContent);
  var byId = {}, numOf = {};
  D.sources.forEach(function (s, i) { byId[s.id] = s; numOf[s.id] = i + 1; });
  var occurrences = {};           // source id -> [{anchor, label}]
  var currentLabel = '';
  var figureCount = 0;

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function el(html) { var t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; }

  /* ── Markdown: [^id] citation markers and :::figure blocks ── */
  marked.use({
    gfm: true,
    extensions: [{
      name: 'cite', level: 'inline',
      start: function (src) { var i = src.indexOf('[^'); return i < 0 ? undefined : i; },
      tokenizer: function (src) {
        var m = /^\[\^([A-Za-z0-9][A-Za-z0-9_.-]*)\]/.exec(src);
        if (m) return { type: 'cite', raw: m[0], id: m[1] };
      },
      renderer: function (tok) {
        var n = numOf[tok.id];
        if (!n) return '<a class="cite missing" title="No source with id ' + esc(tok.id) + '">?</a>';
        var list = occurrences[tok.id] || (occurrences[tok.id] = []);
        var anchor = 'c-' + n + '-' + (list.length + 1);
        list.push({ anchor: anchor, label: currentLabel });
        return '<a class="cite" id="' + anchor + '" href="#s-' + n + '" data-id="' + esc(tok.id) + '" aria-label="Source ' + n + '">' + n + '</a>';
      }
    }, {
      // :::figure
      // ![alt](evidence/plot.png)          <- media: everything before the last blank-line-separated block
      //
      // Caption text, with markers [^id].   <- caption: the last block (optional)
      // :::
      name: 'figure', level: 'block',
      start: function (src) { var m = /(^|\n):::\s*figure/.exec(src); return m ? m.index + m[1].length : undefined; },
      tokenizer: function (src) {
        var m = /^:::\s*figure[^\n]*\n([\s\S]*?)\n:::[ \t]*(?:\n|$)/.exec(src);
        if (m) return { type: 'figure', raw: m[0], body: m[1] };
      },
      renderer: function (tok) {
        var blocks = tok.body.trim().split(/\n\s*\n/);
        var cap = blocks.length > 1 ? blocks.pop() : '';
        figureCount += 1;
        return '<figure id="fig-' + figureCount + '">' + marked.parse(blocks.join('\n\n')) +
          (cap ? '<figcaption><span class="fig-n">Figure ' + figureCount + '</span>' + marked.parseInline(cap.trim()) + '</figcaption>' : '') +
          '</figure>\n';
      }
    }]
  });
  function md(src, label) {
    if (label !== undefined) currentLabel = label;
    var wrap = document.createElement('div');
    wrap.innerHTML = marked.parse(src || '');
    wrap.querySelectorAll('table').forEach(function (t) {
      if (t.parentNode.classList && t.parentNode.classList.contains('table-wrap')) return;
      var w = document.createElement('div'); w.className = 'table-wrap';
      t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
    wrap.querySelectorAll('a[href^="http"]').forEach(function (a) { a.target = '_blank'; a.rel = 'noopener noreferrer'; });
    return wrap.innerHTML;
  }

  /* ── Paper panel ── */
  var paper = document.getElementById('panel-paper');
  var meta = D.meta || {};
  var h = [];
  var metaItems = [];
  if (meta.date) metaItems.push('<li>' + esc(meta.date) + '</li>');
  if (meta.author) metaItems.push('<li>' + esc(meta.author) + '</li>');
  metaItems.push('<li><b>' + D.stats.words.toLocaleString() + '</b> words</li>');
  metaItems.push('<li><b>' + D.stats.minutes + '</b> min read</li>');
  metaItems.push('<li><b>' + D.sources.length + '</b> sources</li>');
  h.push('<div class="row title-block"><div class="gut"><span class="label">' + esc(meta.kicker || 'White paper') + '</span></div><div>' +
    '<h1>' + esc(meta.title || 'Untitled') + '</h1>' +
    (meta.subtitle ? '<p class="subtitle">' + esc(meta.subtitle) + '</p>' : '') +
    '<ul class="meta">' + metaItems.join('') + '</ul></div></div>');

  function part(cls, id, gut, inner) {
    return '<section class="row part ' + cls + '" id="' + id + '"><div class="gut">' + gut + '</div><div class="prose">' + inner + '</div></section>';
  }
  // Render in reading order so each source's "Cited in" list follows the paper.
  var taskHtml = md(D.task, 'Task');
  var backgroundHtml = md(D.background, 'Background');
  var overviewHtml = md(D.overview, 'Overview');
  var sectionHtml = D.sections.map(function (s, i) {
    return { n: pad(i + 1), title: s.title, html: md(s.md, '§' + pad(i + 1)) };
  });
  var takeawaysHtml = md(D.takeaways, 'Takeaways');
  var furtherHtml = D.further ? md(D.further, 'Further research') : '';

  h.push(part('part-task', 'task', '<span class="label">Research task</span>', taskHtml));
  h.push(part('part-background', 'background', '<span class="label">Background</span>', backgroundHtml));
  var toc = '<ol class="toc">' + sectionHtml.map(function (s, i) {
    var uniq = {}; (D.sections[i].md.match(/\[\^[A-Za-z0-9][A-Za-z0-9_.-]*\]/g) || []).forEach(function (c) { uniq[c] = 1; });
    var k = Object.keys(uniq).length;
    return '<li><a href="#sec-' + s.n + '"><span class="n">' + s.n + '</span><span class="t">' + esc(s.title) + '</span><span class="c">' + k + (k === 1 ? ' source' : ' sources') + '</span></a></li>';
  }).join('') + '</ol>';
  h.push(part('part-overview', 'overview', '<span class="label">Overview</span>', overviewHtml + toc));
  sectionHtml.forEach(function (s) {
    h.push(part('part-section', 'sec-' + s.n, '<span class="num">' + s.n + '</span>', '<h2>' + esc(s.title) + '</h2>' + s.html));
  });
  h.push(part('part-takeaways', 'takeaways', '<span class="label">Key takeaways</span>', takeawaysHtml));
  if (furtherHtml) h.push(part('part-further', 'further', '<span class="label">Further research</span>', furtherHtml));
  h.push('<div class="row"><div></div><div class="endnote"><span class="label">End of paper</span><button type="button" data-go="sources">All ' + D.sources.length + ' sources →</button></div></div>');
  paper.innerHTML = h.join('');

  /* ── Sources panel ── */
  function hostOf(u) { try { var x = new URL(u); return x.hostname.replace(/^www\./, '') + (x.pathname.length > 1 ? x.pathname : ''); } catch (e) { return u; } }
  function isPdf(u) { return /\.pdf($|[?#])/i.test(u) || /\/pdf\//i.test(u) || /#page=/i.test(u); }
  function fragmentLink(url, quote) {
    // Deep link to the quoted passage (URL text fragment) on HTML pages. Harmless where unsupported.
    if (!url || !/^https?:/i.test(url) || isPdf(url)) return null;
    var words = String(quote).replace(/…|\.\.\./g, ' ').replace(/\s+/g, ' ').trim().split(' ');
    if (words.length < 3) return null;
    function enc(s) { return encodeURIComponent(s).replace(/-/g, '%2D'); }
    var directive = words.length <= 8 ? enc(words.join(' ')) : enc(words.slice(0, 4).join(' ')) + ',' + enc(words.slice(-4).join(' '));
    return url.split('#')[0] + '#:~:text=' + directive;
  }
  function fmtSize(b) { return b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB'; }
  function out(href, text) { return '<a href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">' + esc(text) + '</a>'; }
  function loc(e, s) {
    var bits = [];
    if (e.locator) bits.push('<span>' + esc(e.locator) + '</span>');
    if (e.url) bits.push(out(e.url, 'Open at this point'));
    else if (e.type === 'quote') { var fl = fragmentLink(s.url, e.text); if (fl) bits.push(out(fl, 'Jump to passage')); }
    return bits.length ? '<span class="ev-loc">' + bits.join('') + '</span>' : '';
  }

  function evidence(e, s) {
    switch (e.type) {
      case 'quote':
        return '<div class="ev ev-quote"><blockquote' + (e.lang ? ' lang="' + esc(e.lang) + '"' : '') + '>' + esc(e.text) + '</blockquote>' +
          (e.translation ? '<p class="ev-trans"><span class="ev-tag">Translation</span><br>' + esc(e.translation) + '</p>' : '') + loc(e, s) + '</div>';
      case 'note':
        return '<div class="ev ev-note"><span class="ev-tag">' + esc(e.label || 'Summarised, not quoted') + '</span><div class="body">' + md(e.text) + '</div>' + loc(e, s) + '</div>';
      case 'table':
        return '<div class="ev ev-table">' + md(e.markdown) + (e.caption ? '<span class="ev-loc"><span>' + esc(e.caption) + '</span></span>' : '') + loc(e, s) + '</div>';
      case 'image':
        return '<div class="ev ev-image"><figure><img src="' + e.data + '" alt="' + esc(e.alt || '') + '" loading="lazy">' +
          ((e.caption || e.credit) ? '<figcaption>' + esc(e.caption || '') + (e.credit ? (e.caption ? ' — ' : '') + esc(e.credit) : '') + '</figcaption>' : '') +
          '</figure>' + loc(e, s) + '</div>';
      case 'file':
        return '<div class="ev ev-file"><a href="' + e.data + '" download="' + esc(e.name) + '"><span>↓ ' + esc(e.label || e.name) + '</span><span class="sz">' + fmtSize(e.bytes) + '</span></a>' + loc(e, s) + '</div>';
      default:
        return '';
    }
  }
  var SHOW_FIRST = 3;
  function evidenceList(s) {
    var items = (s.evidence || []).map(function (e) { return evidence(e, s); });
    if (items.length <= SHOW_FIRST + 1) return items.join('');
    var rest = items.slice(SHOW_FIRST);
    return items.slice(0, SHOW_FIRST).join('') + '<details class="more"><summary>' + rest.length + ' more items from this source</summary>' + rest.join('') + '</details>';
  }

  var sp = document.getElementById('panel-sources');
  var sh = ['<div class="row src-head"><div class="gut"><span class="label">Evidence</span></div><div><h1>Sources</h1>' +
    '<p>Every numbered marker in the paper points to an entry here: what the source is, why it was used, the material taken from it, and where to find the rest.</p></div></div>'];
  D.sources.forEach(function (s, i) {
    var n = i + 1;
    var seen = {};
    var by = [s.author, s.publisher, s.date].filter(function (x) { if (!x || seen[x]) return false; seen[x] = 1; return true; }).map(esc).join(' · ');
    var links = [];
    if (s.url) links.push('<a class="out" href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer">' + esc(hostOf(s.url)) + '</a>');
    else links.push('<span class="local">' + esc(s.found_at || 'Provided with the request; the material is embedded above.') + '</span>');
    if (s.url && s.found_at) links.push('<span class="local">' + esc(s.found_at) + '</span>');
    if (s.accessed) links.push('<span class="local">Accessed ' + esc(s.accessed) + '</span>');
    var seenLabel = {};
    var cited = (occurrences[s.id] || []).map(function (o) {
      var k = seenLabel[o.label] = (seenLabel[o.label] || 0) + 1;
      return '<a href="#' + o.anchor + '">' + esc(o.label) + (k > 1 ? ' · ' + k : '') + '</a>';
    }).join('');
    sh.push('<article class="row src" id="s-' + n + '"><div class="gut"><span class="num">' + pad(n) + '</span></div><div>' +
      '<h2 class="src-title">' + esc(s.title) + '</h2>' +
      '<p class="src-by">' + (s.kind ? '<span class="kind">' + esc(s.kind) + '</span>' : '') + by + '</p>' +
      '<dl class="fields">' +
      '<dt class="label">Relevance</dt><dd>' + md(s.relevance) + '</dd>' +
      '<dt class="label">Material</dt><dd>' + evidenceList(s) + '</dd>' +
      '<dt class="label">Find it</dt><dd><div class="links">' + links.join('') + '</div></dd>' +
      '<dt class="label">Cited in</dt><dd><div class="cited-in">' + (cited || '<span class="local">Not cited in the text</span>') + '</div></dd>' +
      '</dl></div></article>');
  });
  sp.innerHTML = sh.join('');
  document.getElementById('src-count').textContent = D.sources.length;
  document.getElementById('bar-id').textContent = [meta.kicker || 'White paper', meta.title].filter(Boolean).join(' — ');

  /* ── Light / dark: Auto follows the system live; Light and Dark are remembered ── */
  var root = document.documentElement, schemeBtn = document.getElementById('scheme'), schemeLabel = document.getElementById('scheme-label');
  var modes = ['auto', 'light', 'dark'];
  function currentMode() { return root.getAttribute('data-scheme') || 'auto'; }
  function applyMode(m) {
    if (m === 'auto') root.removeAttribute('data-scheme'); else root.setAttribute('data-scheme', m);
    try { if (m === 'auto') localStorage.removeItem('cwp-scheme'); else localStorage.setItem('cwp-scheme', m); } catch (e) {}
    schemeBtn.setAttribute('data-mode', m);
    schemeLabel.textContent = m.charAt(0).toUpperCase() + m.slice(1);
    schemeBtn.title = 'Colour scheme: ' + m + ' (click to change)';
  }
  schemeBtn.addEventListener('click', function () { applyMode(modes[(modes.indexOf(currentMode()) + 1) % modes.length]); });
  applyMode(currentMode());

  /* ── Tabs + hash routing ── */
  var tabs = { paper: document.getElementById('tab-paper'), sources: document.getElementById('tab-sources') };
  var panels = { paper: paper, sources: sp };
  var active = 'paper', savedY = { paper: 0, sources: 0 };

  function show(name, opts) {
    opts = opts || {};
    if (name !== active) {
      savedY[active] = window.scrollY;
      Object.keys(panels).forEach(function (k) {
        panels[k].hidden = k !== name;
        tabs[k].setAttribute('aria-selected', String(k === name));
        tabs[k].tabIndex = k === name ? 0 : -1;
      });
      active = name;
      if (!opts.target) window.scrollTo(0, opts.restore ? savedY[name] : 0);
    }
    if (opts.target) {
      var t = document.getElementById(opts.target);
      if (t) {
        var d = t.closest('details'); if (d) d.open = true;
        t.scrollIntoView({ block: t.classList.contains('cite') ? 'center' : 'start' });
        var f = t.classList.contains('src') ? t.querySelector('.src-title') : t;
        f.classList.remove('flash'); void f.offsetWidth; f.classList.add('flash');
      }
    }
  }
  function route(initial) {
    var id = decodeURIComponent(location.hash.replace(/^#/, '').split(':~:')[0]);
    if (!id || id === 'paper') return show('paper', { restore: !initial });
    if (id === 'sources') return show('sources', { restore: !initial });
    var t = document.getElementById(id);
    if (!t) return;
    show(sp.contains(t) ? 'sources' : 'paper', { target: id });
  }
  window.addEventListener('hashchange', function () { route(false); });
  tabs.paper.addEventListener('click', function () { location.hash = 'paper'; });
  tabs.sources.addEventListener('click', function () { location.hash = 'sources'; });
  document.querySelector('.tabs').addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      var next = active === 'paper' ? 'sources' : 'paper';
      location.hash = next; tabs[next].focus();
    }
  });
  document.addEventListener('click', function (e) {
    var go = e.target.closest('[data-go]');
    if (go) { location.hash = go.getAttribute('data-go'); return; }
    var a = e.target.closest('a[href^="#"]');
    if (a && a.getAttribute('href') === location.hash) { e.preventDefault(); route(false); }
    var img = e.target.closest('.ev-image img');
    if (img) {
      var lb = el('<div class="lightbox" role="dialog" aria-label="Enlarged image"><img alt=""></div>');
      lb.firstChild.src = img.src; lb.firstChild.alt = img.alt;
      lb.addEventListener('click', function () { lb.remove(); });
      document.body.appendChild(lb);
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { var lb = document.querySelector('.lightbox'); if (lb) lb.remove(); }
  });
  // Printing shows everything, including collapsed evidence.
  window.addEventListener('beforeprint', function () { document.querySelectorAll('details.more').forEach(function (d) { d.dataset.wasOpen = d.open ? '1' : ''; d.open = true; }); });
  window.addEventListener('afterprint', function () { document.querySelectorAll('details.more').forEach(function (d) { d.open = d.dataset.wasOpen === '1'; }); });

  /* ── Hover preview on citation markers ── */
  var pop = null;
  function hidePop() { if (pop) { pop.remove(); pop = null; } }
  function showPop(a) {
    hidePop();
    var s = byId[a.getAttribute('data-id')]; if (!s) return;
    var tmp = document.createElement('div'); tmp.innerHTML = marked.parse(s.relevance || '');
    pop = el('<div class="pop" role="tooltip"><span class="label">Source ' + pad(numOf[s.id]) + (s.kind ? ' · ' + esc(s.kind) : '') + '</span>' +
      '<div class="pt">' + esc(s.title) + '</div><p class="pr">' + esc(tmp.textContent.trim()) + '</p><div class="label ph">Click for the material →</div></div>');
    document.body.appendChild(pop);
    var r = a.getBoundingClientRect(), pw = pop.offsetWidth, ph = pop.offsetHeight;
    var x = Math.min(Math.max(12, r.left + window.scrollX - 20), window.scrollX + document.documentElement.clientWidth - pw - 12);
    var above = r.top > ph + 70;
    pop.style.left = x + 'px';
    pop.style.top = (window.scrollY + (above ? r.top - ph - 8 : r.bottom + 8)) + 'px';
  }
  paper.addEventListener('mouseover', function (e) { var a = e.target.closest('a.cite[data-id]'); if (a) showPop(a); });
  paper.addEventListener('mouseout', function (e) { if (e.target.closest('a.cite')) hidePop(); });
  paper.addEventListener('focusin', function (e) { var a = e.target.closest('a.cite[data-id]'); if (a) showPop(a); });
  paper.addEventListener('focusout', hidePop);
  window.addEventListener('scroll', hidePop, { passive: true });

  route(true);
}());
