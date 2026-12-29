<!-- Style sheet (Video production's input 20). The technical look, for production only; the Story writer is not given it. -->

# Style sheet: painted 2D (`painted-2d`)

```json
{
  "type": "style",
  "id": "painted-2d",
  "version": "1.0",
  "look": "storybook-paint",
  "engine": "canvas-2d",
  "dimensions": 2
}
```

> **What a style sheet is:** how a look is built, in technical terms, for any brand. It names the look card it builds and the engine that draws it. The brand's own colours, drawings and letters in this style are in the brand's **kit** (`components/kits/<kit>/kit.md`).

## 1. The medium
- A flat wash with **boiling ink lines** (p5.brush): the line is drawn again every few frames, so it lives while nothing moves.
- Paper texture and a fine grain over everything.
- Flat shapes, one dark ink colour for every outline. No gradients except light (the beam of a lighthouse, a glow).

## 2. The movement
- 24 frames a second in the file; a strong pose, a fast change, a strong pose. The craft: `plan/production/editing-guide.md` and `src/anim/ANIMATION_GUIDE.md`.
- Nothing on screen is ever fully still: the ink boils, he breathes.

## 3. Space and camera
- A flat stage seen from the front. Depth comes from size, overlap and layers, and from lines that run together (a pier that runs out into a lake).
- The named framings and where a face sits in them are measured per kit (the kit's manual).

## 4. Light
- Light is drawn: a colour for the whole place (moonlight, fog, a campfire), and shapes of light on top. There is no light set-up as in 3D.

## 5. The picture's edges
- Frame 0, the safe box, the text zones and the file come from the format (`components/formats/<format>.md`).

## Changelog
- 1.0: the first version.
