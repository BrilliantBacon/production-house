// seen.js: can one SEE an actor in the finished picture? FOR MEASURING ONLY, like shapes.js: no page loads this file by itself;
// render.mjs --see puts it into a page of its own (src/prod/seecheck.py), after the scene.
//
// The probe (core.js probeAt) measures bodies: rain, light and weather are left out of it on purpose, so every claim about him
// can hold while a cactus stands in front of his face, or while he is as green as the meadow behind him. This one
// asks the finished picture:
//   SEE.at(t, name, face)  → { t, tall, wide, box, edge, seen, face: { tall, hidden, over, light: [L, a, b] }, outline: { share, off, sides } }
//     tall, wide  px of the frame his whole shape takes; edge: part of it is outside the frame; seen: the share no other body hides
//     face        hidden: the share of his face another body stands before. over: the share something THIN or small lies across that is
//                 not his own paint (rain, drops, a line). light: how far the light and the weather move his colours (L*: + brighter)
//     outline     share: how much of his outline has a ground behind it that is another colour than he is just inside of it (a
//                 distance of APART or more); off: the middle distance; sides: the share by side (left, right, top, bottom)
// How: he is painted twice more at the same second, alone: once in the probe's flat colour (his shape), once in his own colours
// (PROBE.clean) with no light and no weather. What differs over his face is what lies on it.
(() => {
  const SEE = window.SEE = {}, { abs, min, max, hypot, sqrt, round, floor } = Math;
  const APART = 20;                       // the distance of two colours (CIE76) from which one stands off the other at a glance
  const ON_HIM = 12;                      // a point of his face this far from the same colour of his round it has something on it
  const lin = Float64Array.from({ length: 256 }, (_, v) => (v /= 255) <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)), q = v => v > .008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116;
  const lab = (d, i, out) => { const R = lin[d[i]], G = lin[d[i + 1]], B = lin[d[i + 2]], y = q(.2126 * R + .7152 * G + .0722 * B);
    out[0] = 116 * y - 16; out[1] = 500 * (q((.4124 * R + .3576 * G + .1805 * B) / .95047) - y); out[2] = 200 * (y - q((.0193 * R + .1192 * G + .9505 * B) / 1.08883)); return out; };
  const pixels = async (t, probe) => { PROBE = probe; try { await drawAt(t); composite(t); return outX.getImageData(0, 0, W, H).data; } finally { PROBE = null; } };
  const flat = async (t, name, solo) => { PROBE = { name, solo }; try { await drawAt(t); composite(t); return keyed(); } finally { PROBE = null; } };
  const box = m => { let n = 0, x0 = W, y0 = H, x1 = -1, y1 = -1; for (let y = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, j++) if (m[j]) { n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } return n ? { n, x0, y0, x1: x1 + 1, y1: y1 + 1 } : null; };
  const middle = a => { a.sort((p, r) => p - r); return a.length ? a[a.length >> 1] : 0; };

  SEE.at = async (t, name, face = null) => {
    const S = await flat(t, name, true), b = box(S); if (!b) return { t, tall: 0 };
    const V = await flat(t, name, false), film = await pixels(t, null); let seen = 0;
    for (let j = 0; j < S.length; j++) { V[j] &= S[j]; seen += V[j]; }
    const out = { t, tall: b.y1 - b.y0, wide: b.x1 - b.x0, box: [b.x0, b.y0, b.x1, b.y1], edge: b.x0 === 0 || b.y0 === 0 || b.x1 === W || b.y1 === H, seen: +(seen / b.n).toFixed(3) };
    const p = [0, 0, 0], r = [0, 0, 0];

    // his face: what lies on it
    const F = face ? await flat(t, face, true) : null, f = F && box(F);
    if (f && f.n > 400) {
      const clean = await pixels(t, { name, solo: true, clean: true }), w = f.x1 - f.x0, h = f.y1 - f.y0, own = new Int32Array(w * h).fill(-1), count = new Map(), L = [[], [], []]; let open = 0;
      for (let y = 0, k = 0; y < h; y++) for (let x = 0; x < w; x++, k++) {
        const j = (y + f.y0) * W + x + f.x0; if (!F[j] || !V[j]) continue; open++;
        own[k] = (clean[4 * j] >> 5) << 6 | (clean[4 * j + 1] >> 5) << 3 | clean[4 * j + 2] >> 5; count.set(own[k], (count.get(own[k]) || 0) + 1);
        if (k % 7 === 0) { lab(film, 4 * j, p); lab(clean, 4 * j, r); for (let c = 0; c < 3; c++) L[c].push(p[c] - r[c]); }
      }
      // light and shade go softly over a face; rain and drops do not. So every colour of his own (his body, a mark on it, an eye) is held against
      // the same colour round it: a mean over a square of a seventh of his face. Where two of his colours meet (his lines), nothing is asked
      const R = max(6, round(h / 14)), n = w + 1, sum = [0, 1, 2, 3].map(() => new Float64Array(n * (h + 1))), P = new Float32Array(w * h * 3); let over = 0, asked = 0;
      const same = (x, y, q) => { for (const [u, v] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) { const X = x + u, Y = y + v; if (X < 0 || Y < 0 || X >= w || Y >= h || own[Y * w + X] !== q) return false; } return true; };
      for (const [q, many] of count) {
        if (many < .02 * open) continue;
        for (let y = 0; y < h; y++) { const row = [0, 0, 0, 0]; for (let x = 0; x < w; x++) { const k = y * w + x; if (own[k] === q) { lab(film, 4 * ((y + f.y0) * W + x + f.x0), p); for (let c = 0; c < 3; c++) row[c] += P[3 * k + c] = p[c]; row[3]++; } for (let c = 0; c < 4; c++) sum[c][(y + 1) * n + x + 1] = sum[c][y * n + x + 1] + row[c]; } }
        for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
          const k = y * w + x; if (own[k] !== q || !same(x, y, q)) continue; asked++;
          const X0 = max(0, x - R), X1 = min(w, x + R + 1), Y0 = max(0, y - R) * n, Y1 = min(h, y + R + 1) * n, of = s => s[Y1 + X1] - s[Y0 + X1] - s[Y1 + X0] + s[Y0 + X0], m = of(sum[3]);
          if (hypot(P[3 * k] - of(sum[0]) / m, P[3 * k + 1] - of(sum[1]) / m, P[3 * k + 2] - of(sum[2]) / m) > ON_HIM) { over++; if (SEE.mark) SEE.mark.push(x + f.x0, y + f.y0); }
        }
      }
      out.face = { tall: h, hidden: +(1 - open / f.n).toFixed(3), over: +(over / max(1, asked)).toFixed(3), light: L.map(a => round(middle(a))) };
    }

    // his outline: what he is just inside of it (past his own line) against what is just outside
    const at = (x, y) => x >= 0 && y >= 0 && x < W && y < H ? S[y * W + x] : 0, reach = max(5, min(16, round(out.tall / 28))), sides = { left: [0, 0], right: [0, 0], top: [0, 0], bottom: [0, 0] }, all = []; let good = 0, asked = 0;
    const mean = (x, y, dx, dy, k0, k1, want) => { const a = [[], [], []]; for (let k = k0; k <= k1; k++) { const X = round(x + dx * k), Y = round(y + dy * k); if (X < 0 || Y < 0 || X >= W || Y >= H) continue; const j = Y * W + X; if (want ? !V[j] : S[j]) continue; lab(film, 4 * j, p); for (let c = 0; c < 3; c++) a[c].push(p[c]); } return a[0].length >= 3 ? a.map(middle) : null; };
    const step = max(3, round(out.tall / 120));
    for (let y = b.y0 + (b.y0 % step ? step - b.y0 % step : 0); y < b.y1; y += step) for (let x = b.x0; x < b.x1; x++) {
      const j = y * W + x; if (!S[j] || (at(x - 1, y) && at(x + 1, y) && at(x, y - 1) && at(x, y + 1)) || (x + y) % step || !V[j]) continue;      // a point of his outline that is seen
      let dx = 0, dy = 0; for (let v = -4; v <= 4; v++) for (let u = -4; u <= 4; u++) if (at(x + u, y + v)) { dx -= u; dy -= v; }                 // away from him
      const l = hypot(dx, dy); if (l < 6) continue; dx /= l; dy /= l;
      const inside = mean(x, y, -dx, -dy, reach * .6, reach * 1.6, true), ground = mean(x, y, dx, dy, reach * .4, reach * 1.4, false); if (!inside || !ground) continue;
      const d = hypot(inside[0] - ground[0], inside[1] - ground[1], inside[2] - ground[2]), s = sides[abs(dx) > abs(dy) ? (dx < 0 ? 'left' : 'right') : dy < 0 ? 'top' : 'bottom'];
      asked++; s[1]++; all.push(d); if (d >= APART) { good++; s[0]++; }
    }
    out.outline = asked < 12 ? null : { share: +(good / asked).toFixed(2), off: round(middle(all)), sides: Object.fromEntries(Object.entries(sides).filter(([, s]) => s[1] >= 6).map(([k, s]) => [k, +(s[0] / s[1]).toFixed(2)])) };
    return out;
  };
})();
