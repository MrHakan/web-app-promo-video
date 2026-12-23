// What only this app needs in its shots: runs in the page before the app, after the kit's own helpers (window.__promo).
Object.assign(window.__promo, {
  /** The pointer glides to an element or a planet and clicks it at `at` seconds. */
  goAndClick(t, from, to, at) {
    const p = this.ease((t - at + 1) / 0.9), [x, y] = this.mix(from, to, p);
    this.cursor(x, y, t > at && t < at + 0.15);
    this.once(`click ${at}`, t >= at, () => this.mouse('click', x, y));
  }
  // around(fn): if it is here, every perFrame runs through it. An app that moves things in coarse steps and draws
  // them in between needs it: put things at the drawn place, call fn(), put them back. See references/filming.md.
});
