# Animation guide: how a scene is drawn with this engine

> **What this is:** the craft and the reference of the painted-2D engine (`canvas-2d`), for whoever writes a scene, a character or a thing. Look things up by name; nobody reads it from end to end.
> **What wins over it:** the storyboard (what is shown, and when), the rule pages in `plan/production/`, the kit's own manual (every call of the season's kit, with its options and measured sizes). How the engine is started and how a file is finished: `plan/production/runbook.md`.
> Names in capitals and in `<…>` below stand for what the kit's manual gives: the calls of a kit are its own, and no page of the recipe names them.
> The engine and this guide come from the MIT-licensed Claude Animation Base (`LICENSE`).

## The three goals
- **Handmade.** It looks as if somebody painted it by hand, picture by picture: brush strokes, ink lines that boil, flat 2D, no lettering.
- **Alive.** Something is always moving and something is always happening. Faces act instead of snapping, and the character is big enough to feel.
- **One piece.** One short film, not a pile of clips. It is planned before it is drawn, and every scene is linked to the next.

Underneath all three: the viewer has to be able to follow it. Timing (rule 4) is what goes wrong most often.

## The rules

### 1. The medium is solid: brush strokes, flat 2D, boil
- **Paint everything with `paint()` and `inkLine()`.** Characters and things get flat `wash` colour and an ink outline. Grounds may get soft watercolour `fill` shapes, usually with a thin outline or none. Never plain p5 shapes (`rect`, `ellipse`, `fill()`).
- **The linework boils.** `jit()` and `random()` are seeded anew 12 times a second (`BOIL`), so every drawing wobbles a little. That is the look. What must stay put from picture to picture (the place of a star, the height of a blade of grass) uses `hash(i)`. Every separate element gets its own seed with `boilSeed(key)`, or one moving thing makes everything after it jitter.
- **Everything is flat 2D.** No box turned in perspective, no `rotateY`, no WEBGL 3D. A character turns through **drawn views** (front, three quarters, side, back), like a model sheet; a view the kit does not have is a design job (`plan/production/hero-drawing.md`). Depth comes from overlap, size and colour (farther is smaller, bluer, paler).
- **Light is the one exception.** The brush library mixes colour like pigment: a yellow glow painted over blue turns green. `glow()` adds real light under the paper's grain.
- **Soft colours, no pure black or white.** The colours are the kit's (`BRAND`, `PAL`): a scene holds none of its own. The character stands off the ground it is on.

### 2. No text in a picture
Every word on the screen is a caption the storyboard planned; it is burned in afterwards (`runbook.md` §5). No sign, no label, no word on a thing, no letters for a sound. What a character feels is a painted mark (`emote()`): `!`, `?`, zzz, sweat, hearts, a cloud. A sign that repeats the story is the classic failure.

### 3. Something happens in every scene
- **Every shot has an event:** something is different between its first picture and its last. He wants, finds, tries, fails, reacts, gets it.
- **One action at a time,** with a clear outline and nothing that competes with it.
- **Cause, then reaction.** The reaction is often the funniest part: give it time.
- **Pay it off.** What a shot sets up is resolved on the screen, there or later.

### 4. Timing: think of the viewer
The viewer sees it once, at full speed, for the first time. **For every moment: what must be understood, and how long does that take?**
- **Write the reads:** for each shot, in order, what the viewer has to understand. A read needs time for the eye to find it, time to understand it, and a moment to register. Small, far, fast or faint things take longer.
- **One read at a time.** A cause and its reaction stand one after the other, never on top of each other.
- **Fast actions, slow meanings.** A move can be very quick when it is announced; what it means needs held time. One constant speed, fast or slow, is flat.
- **Lead the eye:** to what moves, what is bright, what is big, what is looked at. Before an important read, bring the eye there.
- **The reads set the length.** A shot is as long as its reads need, the last one too.

### 5. Alive
- **Nothing is ever still:** breath, what trails him, a slow push of the camera, the lines that boil. A frozen picture reads as a fault.
- **Faces act, they never snap:** every control of a face goes through `kf()` with an easing, the eyes first, the brows a moment later.
- **He is big enough:** the size comes from the storyboard's framing; tiny only in a wide picture that opens a place, and never for a whole film.

### 6. Every seam is made
The storyboard names each one. A plain cut is right on an action, or as a joke. Others: a match cut (the same shape or motion on both sides), a camera move that carries through, an iris or a shaped iris, a brush wipe, a whip with a smear. The first picture is never empty. A thing arrives and leaves on an arc; it never pops in or out.

### 7. One piece
One world (the kit's place and colours), one thread, an end that rhymes with the beginning, a screen direction that stays the same across the cuts.

## The principles of animation
Motion written as code comes out mechanical, because code moves every part at once, on one curve, by the same amount. These mend it.
- **Anticipation:** before a big move, a small one the other way. It says that something comes, and where. `jump()` and `take()` have it built in.
- **Squash and stretch:** squash at the landing, stretch in the speed, the same volume (`sq`).
- **Slow in, slow out:** almost nothing moves at one speed. A plain `lerp` over time looks like a machine: `ease`, `easeIn`, `easeOut`, `backOut`.
- **Weight:** heavy things take long to start and to stop, and hardly bounce. Light things snap, bounce, flutter.
- **Arcs:** living things move on arcs (`arcPt`).
- **Overlap and follow-through:** the eyes lead, the body follows, what hangs on it drags, overshoots and settles last (`spring`, `ring`, `backOut`). Each part a little later than the one it hangs on.
- **No twins:** both arms at one angle, both eyes at one moment, a crowd in step: give each its own time, size and seed.
- **Exaggeration:** push the pose, the take, the lean further than feels natural; on a phone the subtle reads as nothing.
- **Strong key poses:** a pose that tells the story reads as a still, by its outline alone. If it does not, no motion mends it.
- **Show the thought:** he sees, thinks, then acts. The eyes move first.
- **Secondary action** supports the main one and never competes with it.

The project's own craft page goes further: `plan/production/editing-guide.md`.

## Building a scene
A piece's scene is `scene.js` in its folder, wrapped in a function of its own, and ends with `shots([...])` (a video in segments: one part file per segment, `plan/production/storyboard-long.md`). The page loads it by the content ID; nothing is registered anywhere. The length is `render.duration_s` of `piece.md`.

1. Copy the storyboard's reads, with their seconds, into the comment at the top.
2. Block the key poses, one after the other, and look at them as stills. Only when they read does motion go between them.

```js
// Reads (from the storyboard):
//   A 0.00–3.00  wide, a slow push
//      0.00–1.20  <who and where he is>
//      1.20–2.50  <he sees it: the eyes first, then the brow>
(() => {
  function shotA(t, lt, dur) {                            // t = the film's second, lt = the second in this shot, dur = its length
    <CAMERA>('wide', { push: .035 * ease(lt / dur) });    // a named camera of the kit, and a slow push: it is never dead
    <PLACE>(t);                                           // the place first
    const look = kf(t, [[1.2, 0], [1.38, 1]], ease);      // the eyes lead …
    const brow = kf(t, [[1.32, 0], [1.56, 1]], backOut);  // … the brow follows and overshoots
    <HERO>(HOME.x, HOME.y, HOME.s, {                      // where he stands is data of the season's home layout
      lookX: look * .95, browR: brow, headRot: -.07 * look,
      breathe: .012 * wob(t, .7),                         // he breathes on his own time
    });
    camEnd();
  }
  shots([[0, shotA] /*, [3.0, shotB], … */]);
})();
```

- **The first picture** shows what the format's rule for frame 0 asks. An iris that opens is centred on his middle (a point the kit gives) and starts wide, never from 0: at the format's `first_frame.min_iris_radius_px` or at the radius that holds him whole in that framing, whichever is larger.

## Looking at it
Motion can't be seen by reading code. `python3 src/prod/render.py` draws a sheet, a strip, a part enlarged (`runbook.md` §2). Open each and look:
- **The read:** is the event clear from the sheet alone? Is he big enough, and does he stand off the ground?
- **The timing:** a shot at a fixed step (every .1 to .15 s), read in order. At each picture: where is the viewer looking, and do they understand it yet? Count the pictures each read gets (24 a second).
- **The motion:** in a strip: an announcement and a follow-through? Any pop, jump or snap? Do the parts move at different times? Anything at one speed, or mirrored?
- **The boil:** two pictures that share a boil drawing are the same but for what moves. Something still that changes in every picture needs its own `boilSeed()`.
- **The contacts:** feet on the ground, held things in the hand, thrown things from the hand. Of every blow and catch, the picture at its second and the one before: is there one where the two touch?
- **The seams:** the first and the last half second of every shot.

**At least** one sheet per shot, a strip for every key motion and every seam that is not a plain cut, and an enlarged picture of every face that carries the story.

## The engine

### Files
| File | What is in it |
|---|---|
| `src/anim/src/config.js` | `PROJECT`: the page's settings, read from its address (here only the defaults) |
| `src/anim/src/core.js` | the canvas, the palette, the helpers of time and motion, `paint()`, the camera, full-frame effects, `glow()`, the paper, what the render and the probe call |
| `src/anim/src/fx.js` | the painted marks (`emote()`, `EMOTE_TOP`), `heartPts()` |
| `src/anim/src/shapes.js`, `src/anim/src/seen.js` | shapes that come out whole; what one can see of a thing in the finished picture |
| `src/anim/src/timeline.js` | `shots()`, `LOOPS`, `brushWipe()` |
| `components/brands/<code>/rig/` | the kit's drawings: `brand.js` (the palette; `wholeLines`), the character, the things, the places, the named cameras |
| `content/<season>/<episode>/<content_id>/` | a piece: `piece.md`, `scene.js` (a photo: `still.js`), `sound.py` |
| `studio.html` | the page that is rendered; `--url` prints its address for a piece |
| `render.mjs` | the renderer (every flag is described at its top); started only through `python3 src/prod/render.py` |

### A picture is a pure function of time
- **Pictures are drawn side by side and out of order.** A shot is `fn(t, lt, dur)` and draws the same picture for the same `t`, every time: no state kept from picture to picture, no counter, no `Math.random()`, no physics added up step by step. Everything is worked out from `t`.
- **Chance:** `hash(i)` for a value that stays with a thing; `jit(a)` and `random()` for the boil.
- **Seeds:** a boil drawing holds for two pictures, so what does not move must draw the same in both. A moving thing uses another amount of chance in each picture and shifts it for everything after it. `boilSeed(key)` starts it again, from a key that is the same in every picture and used once in it. Call it before each layer, thing and effect. A character of a kit seeds itself and starts the stream again when it is done.
- **Each shot paints the whole picture,** the ground too. The paper lies under everything, the grain over it.
- **The canvas** comes from the piece (`render.canvas`). The origin is at the top left, y goes down.
- `LOOPS.name = t => {…}; LOOPS.name.len = 4;` makes a loop of its own (a model sheet, a test), drawn with `--loop=name`.

### Painting
`paint(pts, o)` paints one shape from a list of points `[[x, y], …]`:

| Option | Meaning |
|---|---|
| `wash, washOp` | flat colour (0 to 255, default 255): characters, things, anything solid |
| `fill, fillOp, bleed, tex, border` | watercolour with bleeding edges and grain: skies, shades. `bleed` about .05 to .3, `tex` about .3 to .9 |
| `hatch: { d, a, o, b, c, w }` | hatching: distance, angle, `{rand, gradient}`, brush, colour, weight. Sparingly |
| `ink, sw, br` | the outline's colour (default `PAL.ink`), weight (about .4 to 2), brush. **`ink: null`: no outline** |
| `curv` | 0 to 1: the outline is smoothed through the points |
| `body` | `true`: a see-through part (glass, steam) that the probe is to measure like solid paint |

- **Lines:** `inkLine(pts, sw, colour, brush = 'ink', curvature)`. The engine's brushes: `'ink'`, `'inkfine'`, `'dry'` (bristly); the library's own: `'2B'`, `'HB'`, `'charcoal'`, `'marker'`, `'pen'`, `'cpencil'`, `'rotring'`, `'spray'`.
- **Every outline whole: `BRAND.wholeLines = true`** in the kit's `brand.js`. Without it the brush library stops the outline of a long shape with straight corners and draws nothing of a two-point line with a curve. A new kit starts with it. An older kit turns it on with its next round of drawings, because old pictures change; until then a long shape gets a small `curv` (.05) and a two-point line a `0` as its last value.
- **Shapes:** `rectPts(x, y, w, h, jitter)`, `ellPts(cx, cy, rx, ry, n, jitter, rot)`, `rrPts(x, y, w, h, r, jitter)` (rounded), `starPts(cx, cy, r, inner, n, rot)`, `heartPts(cx, cy, r)`, `through(P)` (a smooth curve through points), `ribbon(P, w0, w1)` (a band along a path that grows thinner, as one outline: a scarf, a trail, a vine, a soft arm).
- **One shape, one outline.** Build a creature or a thing from as few outlines as you can, or it looks glued together: a scarf is one `ribbon`, not five circles.
- **Light:** `glow(x, y, r, colour, a)` adds light. It stays warm on a dark ground and hardly shows on a pale one. Draw it before what stands in front of the light.
- **Colours:** `PAL` and the kit's `BRAND`; `mixCol(a, b, k)` mixes two.
- **What the brush library does, and what to do about it:**
  - Colours mix like pigment. Light over dark: a `wash` at full strength, or `glow()`.
  - Under a strong zoom, an outline far from the origin falls together to a dot. `paint()` and `inkLine()` draw each shape around its own middle, which avoids it. A shape much larger than the canvas can still lose its outline: draw a long edge as `inkLine`s no longer than the canvas.
  - The weight of an outline is in the world's units: it grows with the zoom. A small shape in a close picture needs a smaller `sw`.
  - A NaN in a list of points throws `Failed to construct 'OffscreenCanvas': Value is not of type 'unsigned long'`. Look at the geometry that can fall apart (`Math.acos` of more than 1).
  - `push()`, `pop()`, `translate()`, `rotate()`, `scale()` work with every brush call.
  - The cost is the number of `fill` shapes and strokes: hundreds are fine, thousands are not.

### Time and motion (all pure functions of t)
- **Progress and keys:** `seg(t, a, b)` (0 to 1 through a stretch), `kf(t, [[t0, v0], [t1, v1], …], ease)` (values may be lists), `lerp`, `clamp`, `frac`, `wob(t, freq, phase)`, `TAU`.
- **Easing:** `ease`, `easeIn`, `easeOut`, `backOut` (overshoots), `elasticOut`.
- **A blow:** the picture shows only its own seconds. A thing struck at t, between two pictures, is already gone in the first one that shows the blow, and the eye sees a miss: **it leaves from `shownAt(t)`,** the second of the first picture that shows t, and the hand that strikes stands at its place there. The sound keeps t.
- **A shared pulse:** `BEAT`, `bpOf(t)`, `beatN(t)`, `pulse(t, k)`, `pulse2(t, k)`: 1 on each beat, then falling.
- **Acting:**
  - `jump(t, t0, t1, h)`: crouch, stretch, arc, landing. Returns `{dy, sq}`.
  - `take(t, t0, amt)`: a start. Returns `{sq, dy}`.
  - `spring(t, t0, k, w)`: a wobble that dies away after an event. `ring(t, [t0, t1, …])`: one after each of several.
  - `arcPt(p0, p1, h, k)`: a point on a thrown arc.
  - `onTwos(t)`: holds each drawing for two pictures.
- **The camera:** the kit's named cameras, closed with `camEnd()`. Below them: `camBegin(cx, cy, zoom, rot)` … `camEnd()`: the world point lands in the middle of the screen; one level only, always in pairs. `toScreen(x, y)`: from the world to the screen while a camera is open. `shakeXY(t, amount)`: added to the camera at an impact.
- **Over the whole picture** (after `camEnd()`): `brushWipe(p, [c1, c2])` (strokes cover the picture up to p = .5, then drag off: cut under the full cover; its two calls are in the comment in `timeline.js`), `iris(cx, cy, r, colour)`, `irisShape(pts, colour)`, `flash(k, colour)`.
- **Marks:** `emote(kind, x, y, s, k, age)`: `!` `?` `!!` `!?` zzz, sweat, spark, heart, hearts, anger, steam, bulb, dots, scribble, music, swirl, stars, cloud. `k` is the pop (0 to 1), `age` drives those that go on.

## What makes a video look made by a machine
- words painted into the picture
- he stands and smiles while nothing happens
- everything at one brisk speed, events on top of each other, no holds
- a moment that is over before it is understood
- a tiny character in a big empty place for the whole film
- a face that snaps from one expression to another
- motion on a straight line at one speed, every part at once, both arms or several characters in step
- timid poses
- still things that boil in every picture
- hard cuts everywhere, or a film that just starts and stops
- perspective boxes and turns in space
