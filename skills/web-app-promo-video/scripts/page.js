// Injected into the app's page before its own scripts: the virtual clock, and small helpers for shots.
// `__film.step(ms)` is the only thing that moves time, so each frame is exactly 1/fps of the app's own time.
(() => {
  if (window !== window.top) return;
  const o = window.__filmOptions ?? {};
  const RealDate = Date, epoch = o.date ? RealDate.parse(o.date) : RealDate.now();
  let now = 0, id = 0, frames = [];
  const timers = new Map(), started = new WeakMap();

  performance.now = () => now;
  window.requestAnimationFrame = (cb) => { frames.push([++id, cb]); return id; };
  window.cancelAnimationFrame = (i) => { frames = frames.filter(([j]) => j !== i); };
  window.Date = new Proxy(RealDate, {
    construct: (T, a, N) => Reflect.construct(T, a.length ? a : [epoch + now], N),
    apply: () => new RealDate(epoch + now).toString(),
    get: (T, k) => k === 'now' ? () => epoch + now : Reflect.get(T, k)
  });
  if (o.timers !== false) {
    const add = (cb, ms, a, every) => { timers.set(++id, { at: now + Math.max(0, +ms || 0), cb, a, every }); return id; };
    window.setTimeout = (cb, ms, ...a) => add(cb, ms, a, 0);
    window.setInterval = (cb, ms, ...a) => add(cb, ms, a, Math.max(1, +ms || 0));
    window.clearTimeout = window.clearInterval = (i) => { timers.delete(i); };
  }
  if (o.seed != null) {
    let s = o.seed >>> 0;
    Math.random = () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const run = (cb, a) => { try { if (typeof cb === 'function') cb(...a); } catch (e) { console.error(e); } };

  // CSS animations and transitions run on the browser's own clock: hold each one and set its time by hand.
  const animate = () => {
    for (const a of document.getAnimations?.() ?? []) {
      if (a.timeline !== document.timeline || a.playState === 'finished') continue;
      if (!started.has(a)) {
        if (a.playState !== 'running') continue;
        started.set(a, now - (Number(a.currentTime) || 0));
        a.pause();
      }
      const t = now - started.get(a), end = Number(a.effect?.getComputedTiming().endTime);
      if (t >= end) { started.delete(a); a.finish(); } else a.currentTime = t;
    }
  };

  window.__film = {
    get now() { return now; },
    step(ms) {
      const end = now + ms;
      for (let guard = 0; guard < 5000; guard++) {
        let next = null;
        for (const [i, t] of timers) if (t.at <= end && (!next || t.at < next[1].at)) next = [i, t];
        if (!next) break;
        const [i, t] = next;
        now = Math.max(now, t.at);
        if (t.every) t.at += t.every; else timers.delete(i);
        run(t.cb, t.a);
      }
      now = end;
      const q = frames;
      frames = [];
      for (const [, cb] of q) run(cb, [now]);
      animate();
    },
    perFrame: null,
    /** One frame of a shot: its perFrame, then a step. `__promo.around(fn)`, if the app's helpers have it, wraps perFrame. */
    frame(t, p, ms) {
      if (this.perFrame) { const f = () => this.perFrame(t, p); window.__promo.around ? window.__promo.around(f) : f(); }
      this.step(ms);
    }
  };

  window.__promo = {
    /** 0..1 eased, and a value between a and b at p (numbers or arrays). */
    ease: (p) => { p = Math.max(0, Math.min(1, p)); return p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2; },
    mix: (a, b, p) => Array.isArray(a) ? a.map((x, i) => x + (b[i] - x) * p) : a + (b - a) * p,
    /** Middle of an element, in page px. */
    center(sel) { const r = document.querySelector(sel).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; },
    /** The mouse pointer is not in the pictures: this draws one. */
    cursor(x, y, down = false) {
      let c = document.querySelector('#__cursor');
      if (!c) {
        c = document.createElement('div');
        c.id = '__cursor';
        c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;width:30px;height:30px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.6))';
        c.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M4 2L4 19L8.6 15L11.6 21.6L14.6 20.3L11.7 13.8L18 13.4Z" fill="#fff" stroke="#111" stroke-width="1.2" stroke-linejoin="round"/></svg>';
        document.body.append(c);
      }
      c.style.transform = `translate(${x - 5}px, ${y - 2}px) scale(${down ? 0.88 : 1})`;
    },
    /** A mouse event at x, y on whatever is there (type: pointerdown, pointermove, pointerup, click). */
    mouse(type, x, y) {
      const el = document.elementFromPoint(x, y) ?? document.body, up = type === 'pointerup' || type === 'click';
      const E = type.startsWith('pointer') ? PointerEvent : MouseEvent;
      el.dispatchEvent(new E(type, { bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y, buttons: up ? 0 : 1, pointerId: 1, pointerType: 'mouse', isPrimary: true }));
      return el;
    },
    key(key, opts = {}) { for (const type of ['keydown', 'keyup']) document.body.dispatchEvent(new KeyboardEvent(type, { key, bubbles: true, cancelable: true, ...opts })); },
    /** Runs fn once, the first time perFrame reaches t seconds: once('open', t > 1.2, () => ...). */
    once(name, when, fn) { const d = this.done ??= new Set(); if (when && !d.has(name)) { d.add(name); fn(); } }
  };
})();
