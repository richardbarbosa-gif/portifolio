/* Demo "SEO sendo instalado" (seo.html). Sem biblioteca.
   O código de verdade já está no HTML (leitor de tela, copiar, robôs de busca). Este script só desenha a camada
   visual por cima: capas que escondem o que ainda não foi "digitado", o cursor do texto, a setinha do mouse e as dicas.
   Tudo anda com transform/opacity. Só roda com a tela visível; pausa fora dela e com a aba oculta.
   Movimento reduzido: código completo, dicas fixas, sem animação. */
(function () {
  'use strict';
  var wrap = document.querySelector('[data-seo-demo]');
  if (!wrap || !window.Promise || !Array.from) return;
  window.__seoDemo = 1;

  function $(s, el) { return (el || wrap).querySelector(s); }
  function $$(s, el) { return Array.from((el || wrap).querySelectorAll(s)); }
  var tabs = $$('[role=tab]'), panels = $$('[role=tabpanel]'), outs = $$('.out');
  var fx = $('.ide-fx'), mx = $('.mx'), my = $('.my'), mc = $('.mcur'), ring = $('.mring');
  var tip = $('.tip'), tipArrow = $('.tip b'), tipTx = $('.tip-tx'), outWait = $('.out-wait');
  var prog = $('.ide-prog i'), stat = $('.ide-stat b'), posEl = $('.ide-pos'), langEl = $('.ide-lang');
  var bSkip = document.querySelector('[data-demo-skip]'), bReplay = document.querySelector('[data-demo-replay]');
  var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var touch = matchMedia('(hover: none), (pointer: coarse)').matches;
  var STOP = {};
  function track(n) { if (typeof window.track === 'function') window.track(n); }
  if (touch) wrap.classList.add('is-touch');

  // ---------- painéis ----------
  var P = panels.map(function (pn, i) {
    var inn = $('.code-in', pn);
    var cv = document.createElement('div');
    cv.className = 'cv'; cv.setAttribute('aria-hidden', 'true');
    cv.innerHTML = '<i class="cv-below"></i><i class="cv-line"></i><i class="caret"></i>';
    inn.appendChild(cv);
    return {
      i: i, pn: pn, inn: inn, cv: cv, sc: $('.code-scroll', pn), gut: $('.gut', pn),
      lines: $('pre.code', pn).textContent.split('\n').map(function (l) { return Array.from(l); }),
      typed: (pn.getAttribute('data-typed') || '').split(',').map(Number),
      notes: $$('.ide-notes li', pn).map(function (li) { return { l: +li.getAttribute('data-line') - 1, t: li.lastChild.textContent.trim(), q: li.hasAttribute('data-quiet') }; }),
      lang: pn.getAttribute('data-lang')
    };
  });
  // esqueleto do resultado: o conteúdo de cada item vai para .fv e ganha uma barra .sk por cima
  var FL = outs.map(function (o) {
    return $$('[data-fill]', o).map(function (el) {
      var v = document.createElement('span'), k = document.createElement('i');
      v.className = 'fv'; while (el.firstChild) v.appendChild(el.firstChild);
      k.className = 'sk'; k.setAttribute('aria-hidden', 'true');
      el.appendChild(v); el.appendChild(k); return el;
    });
  });
  function live(i, on) { outs[i].classList.toggle('live', on); FL[i].forEach(function (el) { el.classList.remove('in'); }); }
  function fill(i, n) { FL[i].forEach(function (el) { if (+el.getAttribute('data-fill') === n) el.classList.add('in'); }); }
  var total = P.reduce(function (a, p) { return a + p.lines.length; }, 0), done = 0, cur = 0;

  // onde começa a digitação de uma linha: o editor completa a tag ou a chave, a pessoa digita o valor
  function from(s) {
    var str = s.join('');
    var m = /(content|alt|href)="|^\s*<(title|h1|p|loc|lastmod)>|"\s*:\s*\[?\s*"|^(User-agent|Allow|Disallow|Sitemap):\s*/.exec(str);
    var n = m ? m.index + m[0].length : Math.max(0, str.search(/\S/));
    return Array.from(str.slice(0, n)).length;
  }

  // ---------- relógio que pausa (fora da tela, aba oculta) ----------
  var gen = 0, t = 0, waits = [], playing = false, raf = 0, last = 0;
  function loop(now) {
    raf = 0;
    if (!playing) return;
    t += Math.min(now - last, 100); last = now;
    var due = waits.filter(function (w) { return w.at <= t; });
    waits = waits.filter(function (w) { return w.at > t; });
    due.forEach(function (w) { w.go(); });
    raf = requestAnimationFrame(loop);
  }
  function until(at) {
    var g = gen;
    return new Promise(function (ok, no) { waits.push({ at: at, go: function () { g === gen ? ok() : no(STOP); } }); });
  }
  function wait(ms) { return until(t + ms); }
  function cancel() { gen++; var w = waits; waits = []; w.forEach(function (x) { x.go(); }); }
  function setPlaying(v) {
    if (v === playing) return;
    playing = v; wrap.classList.toggle('is-playing', v);
    if (v && !raf) { last = performance.now(); raf = requestAnimationFrame(loop); }
  }

  // ---------- estado do editor ----------
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function at(p, l, k) {
    p.inn.style.setProperty('--l', l); p.inn.style.setProperty('--k', k); // a capa do código e a dos números leem as duas
    if (p.i === cur) posEl.textContent = 'Ln ' + (l + 1) + ', Col ' + (k + 1);
  }
  function setStat(s) { stat.textContent = s; }
  function show(i) {
    cur = i;
    tabs.forEach(function (tb, j) { var on = j === i; tb.setAttribute('aria-selected', on); tb.tabIndex = on ? 0 : -1; panels[j].hidden = !on; });
    langEl.textContent = P[i].lang;
  }
  function showOut(i) { outs.forEach(function (o, j) { o.classList.toggle('on', j === i); }); outWait.hidden = i >= 0; }
  var CH = 8, LH = 22, PAD = 14, GW = 48;
  function metrics(p) {
    var cs = getComputedStyle(p.inn), probe = document.createElement('span');
    LH = parseFloat(cs.lineHeight) || LH; PAD = parseFloat(cs.paddingTop) || PAD;
    probe.textContent = '0000000000'; probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre';
    p.inn.appendChild(probe); CH = probe.getBoundingClientRect().width / 10 || CH; p.inn.removeChild(probe);
    GW = p.gut.getBoundingClientRect().width || GW;
  }
  function followY(p, l) {
    var sc = p.sc, h = sc.clientHeight, y = PAD + l * LH;
    if (y + LH * 2.5 > sc.scrollTop + h || y < sc.scrollTop) sc.scrollTo({ top: Math.max(0, y - h * 0.42), behavior: 'smooth' });
  }
  function followX(p, k) {
    var sc = p.sc, w = sc.clientWidth, x = GW + k * CH;
    if (x > sc.scrollLeft + w - 30) sc.scrollLeft = x - w * 0.6;
    else if (x < sc.scrollLeft + GW) sc.scrollLeft = Math.max(0, x - GW - 24);
  }
  function delay(ch) {
    var d = rnd(11, 30);
    if (ch === ' ') d += rnd(6, 30);
    else if (/[.,;:!?]/.test(ch)) d += rnd(50, 120);
    if (Math.random() < 0.025) d += rnd(140, 340); // hesitação de quem pensa no meio da frase
    return d;
  }

  // ---------- mouse ----------
  var mp = { x: 0, y: 0 }, mOn = false;
  function place(x, y, d) {
    mx.style.setProperty('--d', d + 'ms'); my.style.setProperty('--d', d + 'ms');
    mx.style.transform = 'translate3d(' + x + 'px,0,0)'; my.style.transform = 'translate3d(0,' + y + 'px,0)';
    mp = { x: x, y: y };
  }
  function moveTo(x, y) {
    if (touch) { place(x, y, 0); mc.classList.add('on'); return wait(240); }
    if (!mOn) { place(x + 60, y + 90, 0); void mx.offsetWidth; mc.classList.add('on'); mOn = true; }
    var d = Math.round(Math.max(380, Math.min(900, 260 + Math.hypot(x - mp.x, y - mp.y) * 0.95)));
    place(x, y, d);
    return wait(d + 70);
  }
  function hideMouse() { mc.classList.remove('on'); mOn = false; }
  function click() {
    mc.classList.add('down'); ring.classList.remove('go'); void ring.offsetWidth; ring.classList.add('go');
    return wait(150).then(function () { mc.classList.remove('down'); return wait(130); });
  }
  function box(el) {
    var r = el.getBoundingClientRect(), f = fx.getBoundingClientRect();
    return { l: r.left - f.left, t: r.top - f.top, r: r.right - f.left, b: r.bottom - f.top, w: r.width, h: r.height };
  }
  function showTip(text, x, y, area) {
    tipTx.textContent = text;
    var w = tip.offsetWidth, h = tip.offsetHeight;
    var tx = Math.max(area.l + 8, Math.min(x + 18, area.r - w - 10)), ty = y + 16;
    if (ty + h > area.b - 6) ty = y - h - 20;
    tipArrow.textContent = tx >= x - 6 ? '←' : '↑';
    tip.style.setProperty('--tx', Math.round(tx) + 'px'); tip.style.setProperty('--ty', Math.round(ty) + 'px');
    tip.classList.add('on');
  }
  function hideTip() { tip.classList.remove('on'); }

  async function point(p, n) {
    var s = p.lines[n.l], col = Math.min(from(s) + 2, Math.max(0, s.length - 1));
    metrics(p); followY(p, n.l);
    // tela estreita: em vez de rolar o código para o lado, aponta o começo da linha
    if (GW + col * CH > p.sc.clientWidth - 60) col = Math.max(0, s.join('').search(/\S/)) + 1;
    var cx = GW + col * CH;
    if (cx > p.sc.scrollLeft + p.sc.clientWidth - 80 || cx < p.sc.scrollLeft + GW) p.sc.scrollLeft = Math.max(0, cx - p.sc.clientWidth * 0.35);
    await wait(260);
    var a = box(p.sc), x = a.l + cx - p.sc.scrollLeft + CH * 0.4, y = a.t + PAD + n.l * LH - p.sc.scrollTop + LH * 0.6;
    x = Math.min(x, a.r - 60);
    setStat('explicando');
    await moveTo(x, y);
    if (touch) await click();
    showTip(n.t, x, y, a);
    await wait(880 + n.t.length * 10);
    hideTip();
    if (touch) hideMouse();
    await wait(180);
  }

  async function typeFile(p) {
    var name = tabs[p.i].lastChild.textContent.trim();
    show(p.i); metrics(p);
    p.sc.scrollTop = 0; p.sc.scrollLeft = 0; at(p, 0, 0);
    live(p.i, true); showOut(p.i); // o resultado nasce como esqueleto e vai se preenchendo
    setStat('digitando · ' + name);
    await wait(420);
    for (var l = 0; l < p.lines.length; l++) {
      var s = p.lines[l], len = s.length;
      followY(p, l);
      if (!len) { at(p, l, 0); await wait(rnd(50, 110)); }
      else if (p.typed.indexOf(l + 1) >= 0) {
        var f = from(s);
        if (p.sc.scrollLeft) p.sc.scrollLeft = 0;
        at(p, l, f); followX(p, f);
        await wait(rnd(140, 300));
        wrap.classList.add('is-typing');
        // vários caracteres podem sair no mesmo quadro (60 por segundo): o ritmo é o da pessoa, não o da tela
        // o horário de cada tecla é marcado em cima do anterior (vt), então o atraso de quadro não se acumula
        for (var k = f, vt = t; k < len; k++) {
          vt += delay(s[k]);
          if (vt - t >= 16 || k === len - 1) { at(p, l, k + 1); followX(p, k + 1); await until(vt); }
        }
        wrap.classList.remove('is-typing');
        await wait(rnd(100, 220));
      } else {
        if (p.sc.scrollLeft) p.sc.scrollLeft = 0;
        at(p, l, len); await wait(rnd(28, 70)); // linha que o editor completa sozinho
      }
      fill(p.i, l + 1);
      done++; prog.style.transform = 'scaleX(' + (done / total).toFixed(3) + ')';
      for (var j = 0; j < p.notes.length; j++) if (p.notes[j].l === l && !p.notes[j].q) { await point(p, p.notes[j]); setStat('digitando · ' + name); }
    }
    if (p.sc.scrollLeft) p.sc.scrollLeft = 0;
    showOut(p.i);
    var card = $('.out-card', outs[p.i]), side = card && box(card).l > box(p.sc).r;
    setStat(side ? 'resultado →' : 'resultado ↓'); // no celular o resultado fica embaixo do editor
    if (!touch && side) { // resultado ao lado do editor: a setinha vai até ele, sem cobrir o texto
      await wait(450); var c = box(card); await moveTo(c.r - 34, c.t + 22);
    }
    await wait(p.i === P.length - 1 ? 4600 : 2200);
  }

  async function goTab(i) {
    var tb = tabs[i], list = tb.parentNode, a = box(tb), lb = box(list);
    if (a.r > lb.r || a.l < lb.l) { list.scrollTo({ left: tb.offsetLeft - 24, behavior: 'smooth' }); await wait(420); a = box(tb); }
    await moveTo(a.l + a.w * 0.42, a.t + a.h * 0.62);
    await click();
    if (touch) hideMouse();
  }

  function reset() {
    done = 0; prog.style.transform = 'scaleX(0)';
    P.forEach(function (p) { at(p, 0, 0); p.sc.scrollTop = 0; p.sc.scrollLeft = 0; });
    outs.forEach(function (o, i) { live(i, false); });
    showOut(-1); hideTip(); hideMouse(); show(0);
    tabs[0].parentNode.scrollLeft = 0;
    wrap.classList.remove('is-static', 'is-done');
  }
  async function run() {
    reset();
    bSkip.hidden = false; bReplay.hidden = false; bReplay.classList.remove('hot');
    try {
      for (var i = 0; i < P.length; i++) { if (i) await goTab(i); await typeFile(P[i]); }
      finish(true);
    } catch (e) { if (e !== STOP) throw e; }
  }
  function finish(natural) {
    setPlaying(false);
    wrap.classList.add('is-static', 'is-done'); wrap.classList.remove('is-typing');
    prog.style.transform = 'scaleX(1)'; hideTip(); hideMouse();
    outs.forEach(function (o) { o.classList.remove('live'); });
    setStat(natural ? 'concluído' : 'código completo');
    showOut(cur); bSkip.hidden = true; bReplay.hidden = false; bReplay.classList.add('hot');
    var last = P[cur]; posEl.textContent = 'Ln ' + last.lines.length + ', Col ' + (last.lines[last.lines.length - 1].length + 1);
    if (natural) track('seo-demo-concluida');
  }
  function running() { return started && !wrap.classList.contains('is-static'); }

  // ---------- abas (sempre funcionam; mexer nelas assume o controle) ----------
  function userTab(i) { if (running()) { cancel(); finish(false); } show(i); showOut(i); }
  tabs.forEach(function (tb, i) {
    tb.addEventListener('click', function () { userTab(i); });
    tb.addEventListener('keydown', function (e) {
      var k = e.key, j = k === 'ArrowRight' ? i + 1 : k === 'ArrowLeft' ? i - 1 : k === 'Home' ? 0 : k === 'End' ? tabs.length - 1 : null;
      if (j === null) return;
      e.preventDefault(); j = (j + tabs.length) % tabs.length; tabs[j].focus(); userTab(j);
    });
  });
  show(0); wrap.classList.add('is-ready');

  // altura do painel de resultado = a do maior resultado (ficam empilhados; nada pula quando trocam)
  var stage = $('.out-stage'), rt = 0;
  function fitStage() { stage.style.minHeight = ''; stage.style.minHeight = Math.max.apply(null, outs.map(function (o) { return o.scrollHeight; })) + 'px'; }
  fitStage();
  addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(fitStage, 200); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitStage);

  // ---------- movimento reduzido: tudo estático, dicas fixas ----------
  if (reduced) {
    wrap.classList.add('is-static', 'is-reduced');
    P.forEach(function (p) {
      var holder = document.createElement('div'); holder.className = 'pins'; holder.setAttribute('aria-hidden', 'true');
      p.notes.forEach(function (n, k) { // número no fim da linha; o texto fica na lista visível logo abaixo
        var e = document.createElement('div'), s = document.createElement('span');
        e.className = 'pin'; e.style.setProperty('--l', n.l); e.style.setProperty('--c', p.lines[n.l].length + 2);
        s.textContent = k + 1; e.appendChild(s); holder.appendChild(e);
      });
      p.inn.appendChild(holder);
    });
    showOut(0);
    return;
  }

  // ---------- começa quando a tela aparece; pausa fora dela ----------
  var started = false, inView = false;
  function update() { setPlaying(running() && inView && !document.hidden); }
  P.forEach(function (p) { at(p, 0, 0); });
  setStat('pronto'); live(0, true); showOut(0); // esqueleto à vista desde o começo
  bSkip.hidden = false;
  bSkip.addEventListener('click', function () { if (!running()) return; cancel(); finish(false); });
  bReplay.addEventListener('click', function () {
    cancel(); track('seo-demo-replay'); started = true; run(); update();
    var r = $('.ide').getBoundingClientRect(); // no celular o botão fica embaixo do resultado: traz o editor de volta
    if (r.top < 0 || r.bottom > innerHeight) $('.ide').scrollIntoView({ block: 'start', behavior: 'smooth' });
  });
  document.addEventListener('visibilitychange', update);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) {
      inView = en[0].isIntersecting;
      if (inView && !started) { started = true; run(); }
      update();
    }, { threshold: 0.35 }).observe($('.ide'));
  } else { started = true; inView = true; run(); update(); }
})();
