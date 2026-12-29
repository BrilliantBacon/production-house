// config.js: page settings. Defaults only: nothing here changes per episode.
// The page takes its settings from its URL. render.mjs builds that URL; for a content piece it copies them from the
// piece's piece.md header ("render": {"brand": "ab", "canvas": [1080, 1920], "fps": 24, "duration_s": 12.0}).
//   piece=<content_id | path>  a content piece: content/<series>/<episode>/<content_id>/ (a path is relative to
//                              studio.html). Loads its scene.js (still.js for a photo piece; script=<file> overrides).
//   scene=<name>               a test scene that is not a content piece: src/scenes/<name>.js, with brand= and dur=. The
//                              engine holds none of its own: a series' old test clips are that series' files.
//   brand=<id>                 the brand module to load: components/brands/<id>/rig/.
//   project=<path>             the project's folder, seen from studio.html: where content/ and components/ lie (render.mjs gives it;
//                              without it: two folders up, a copy of a project that holds the engine too).
//   format=<short|long|photo>  the piece's format (render.mjs passes it; a content_id carries it anyway).
//   w, h                       canvas size in px.   dur   length in seconds.   fps   frame rate (the scrub step).
//   loop=<name>                play a standalone loop (LOOPS, e.g. a brand's model sheet) instead of the video.
//   t=<s>                      the dev page starts at this time.   render   headless mode (no dev UI): render.mjs.
//   bpm, offset                the rhythm that bounces, dances and pulse() follow (a song's tempo and first downbeat).
// For a person: node render.mjs --piece=<content_id> --url prints the full dev-page URL with the piece's settings.
const DEFAULTS = { w: 1080, h: 1920, fps: 24, duration: 10, bpm: 120, offset: 0 };
const FORMAT_CANVAS = { short: [1080, 1920], long: [1920, 1080], photo: [1080, 1920] };   // photo: 9:16, then crop
// Content IDs: never assume a fixed digit width (the same pattern as src/common/header.py; digits [0-9]).
const ID_RE = /^(?<series>(?<brand>[a-z]{2,4})-s[0-9]+)e(?<ep>[0-9]+)-(?<format>short|long|photo)-(?:sb(?<sb>[0-9]+)|v(?<v>[0-9]+))$/;

const PROJECT = (() => {
  const q = new URLSearchParams(location.search), num = k => (q.has(k) && q.get(k) !== '' ? +q.get(k) : undefined);
  const safe = (s, what) => { if (!/^[\w./:%-]*$/.test(s)) throw new Error(`${what} "${s}": only letters, digits and _ . / : % - are allowed`); return s; };
  const p = { ...DEFAULTS, scene: '', piece: '', format: '', sceneSrc: '', brand: '', notes: [] };
  const home = safe(q.get('project') || '../..', 'project').replace(/\/+$/, '');
  const piece = q.get('piece'), scene = piece ? '' : (q.get('scene') || '');
  if (piece) {
    const m = piece.match(ID_RE);
    if (m) {
      p.piece = `${home}/content/${m.groups.series}/${m.groups.series}e${m.groups.ep}/${piece}`;
      p.format = m.groups.format; p.brand = m.groups.brand; [p.w, p.h] = FORMAT_CANVAS[p.format];
    } else p.piece = safe(piece, 'piece').replace(/\/+$/, '');
    p.sceneSrc = `${p.piece}/${safe(q.get('script') || (p.format === 'photo' ? 'still.js' : 'scene.js'), 'script')}`;
    if (!q.has('dur')) p.notes.push('length not given: using 10 s. Open the URL printed by: node render.mjs --piece=<id> --url');
  } else if (scene) {
    p.scene = safe(scene, 'scene'); p.sceneSrc = `src/scenes/${p.scene}.js`;
  } else if (!q.get('loop')) p.notes.push('nothing to draw: give piece=<content_id>, or brand=<id> and loop=<name>');
  if (q.get('format')) { p.format = q.get('format'); if (!FORMAT_CANVAS[p.format]) throw new Error(`format "${p.format}": short, long or photo`); }
  if (q.get('brand')) p.brand = q.get('brand');
  if (p.brand && !/^[a-z]{2,4}$/.test(p.brand)) throw new Error(`brand "${p.brand}": a brand id is 2-4 lowercase letters`);
  p.brandDir = p.brand ? `${home}/components/brands/${p.brand}` : '';
  p.w = num('w') ?? p.w; p.h = num('h') ?? p.h; p.duration = num('dur') ?? p.duration; p.fps = num('fps') ?? p.fps;
  p.bpm = num('bpm') ?? p.bpm; p.offset = num('offset') ?? p.offset;
  return p;
})();
