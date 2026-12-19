/* Animated architectural blueprint for the sign-in and sign-up hero panels.
   Draws a drifting construction grid, floating floor-plan outlines, a scanning light and a skyline with lit windows.
   Respects reduced motion (draws one still frame) and pauses when the tab is hidden. Usage: Blueprint.start(canvas) */
window.Blueprint = (() => {
  const TURQ = "46,196,182", GOLD = "245,184,46", ORANGE = "232,117,26";
  function start(cv) {
    const g = cv.getContext("2d"); let W, H, plans = [], towers = [], t0 = 0, raf = 0;
    const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.motion === "reduced";
    function size() {
      const d = Math.min(devicePixelRatio || 1, 2), r = cv.getBoundingClientRect(); W = r.width; H = r.height;
      cv.width = W * d; cv.height = H * d; g.setTransform(d, 0, 0, d, 0, 0);
      plans = Array.from({ length: W < 500 ? 2 : 4 }, (_, i) => ({ x: Math.random() * W, y: Math.random() * H * .7, w: 90 + Math.random() * 90, h: 70 + Math.random() * 70, s: .12 + Math.random() * .2, p: i * 1.7 }));
      let x = -10; towers = []; while (x < W) { const w = 28 + Math.random() * 46; towers.push({ x, w, h: 40 + Math.random() * H * .32, win: Math.random() * 9 }); x += w + 4 + Math.random() * 10; }
    }
    function plan(p, t) {  // a rectangle with room walls and a door arc, like a floor plan
      const x = (p.x + t * p.s * 20) % (W + 200) - 100, y = p.y + Math.sin(t * .5 + p.p) * 8, a = .22 + .1 * Math.sin(t + p.p);
      g.strokeStyle = `rgba(${TURQ},${a})`; g.lineWidth = 1.2; g.strokeRect(x, y, p.w, p.h);
      g.beginPath(); g.moveTo(x + p.w * .4, y); g.lineTo(x + p.w * .4, y + p.h * .6); g.moveTo(x, y + p.h * .6); g.lineTo(x + p.w * .4, y + p.h * .6);
      g.moveTo(x + p.w * .4, y + p.h * .35); g.lineTo(x + p.w, y + p.h * .35); g.stroke();
      g.strokeStyle = `rgba(${GOLD},${a})`; g.beginPath(); g.arc(x + p.w * .4, y + p.h * .6, 14, -Math.PI / 2, 0); g.stroke();
    }
    function frame(ts) {
      const t = still() ? 3 : (ts - t0) / 1000; g.clearRect(0, 0, W, H);
      const off = (t * 6) % 40; g.lineWidth = 1;                                   // construction grid
      for (let x = -off; x < W; x += 40) { g.strokeStyle = `rgba(${TURQ},${x % 200 < 40 ? .12 : .06})`; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); }
      for (let y = off; y < H; y += 40) { g.strokeStyle = `rgba(${TURQ},.06)`; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
      plans.forEach(p => plan(p, t));
      const sx = ((t * 90) % (W + 300)) - 150, lg = g.createLinearGradient(sx - 120, 0, sx + 120, 0);   // scanning light
      lg.addColorStop(0, "rgba(46,196,182,0)"); lg.addColorStop(.5, "rgba(46,196,182,.10)"); lg.addColorStop(1, "rgba(46,196,182,0)"); g.fillStyle = lg; g.fillRect(sx - 120, 0, 240, H);
      towers.forEach((b, i) => {                                                   // skyline silhouettes with lit windows
        const y = H - b.h; g.fillStyle = `rgba(8,20,40,.78)`; g.fillRect(b.x, y, b.w, b.h); g.strokeStyle = `rgba(${TURQ},.35)`; g.strokeRect(b.x + .5, y + .5, b.w - 1, b.h - 1);
        for (let wy = y + 8; wy < H - 6; wy += 11) for (let wx = b.x + 6; wx < b.x + b.w - 6; wx += 9) {
          const on = Math.sin(wx * 12.9 + wy * 7.7 + b.win + Math.floor(t / 3 + i)) > .35; if (on) { g.fillStyle = `rgba(${(wx + wy) % 5 ? GOLD : ORANGE},.55)`; g.fillRect(wx, wy, 4, 5); }
        }
      });
      const cx = W * .78, ct = H - (towers.length ? 40 : 0);                       // crane
      g.strokeStyle = `rgba(${ORANGE},.7)`; g.lineWidth = 2; g.beginPath(); g.moveTo(cx, H); g.lineTo(cx, H * .42); g.lineTo(cx - 70, H * .42); g.lineTo(cx + 40, H * .42); g.stroke();
      g.beginPath(); g.moveTo(cx - 60, H * .42); g.lineTo(cx - 60, H * .42 + 40 + Math.sin(t) * 6); g.stroke();
      if (!still() && document.visibilityState === "visible") raf = requestAnimationFrame(frame);
    }
    size(); t0 = performance.now(); frame(t0);
    addEventListener("resize", () => { cancelAnimationFrame(raf); size(); frame(performance.now()); });
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && !still()) { cancelAnimationFrame(raf); raf = requestAnimationFrame(frame); } });
  }
  return { start };
})();
