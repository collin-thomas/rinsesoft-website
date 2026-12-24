# Pictures

Every picture on the site except the portrait is rendered from code with
[Blender](https://www.blender.org) (5.3 or later, Cycles) and converted with `cwebp`
(`brew install webp`).

```sh
render/render.sh              # every scene
render/render.sh hero stage0  # only these
```

`scenes.py` holds the materials, the small building blocks, and one block per scene.
`render.sh` holds each scene's size, sample count, and WebP widths. PNGs go to
`render/png/` (not committed); WebPs go to `src/pages/img/scenes/`. Set `BLENDER` when
Blender is not in `/Applications`. The script uses the Mac's GPU through Metal.

Walnut marks the part Rinsesoft builds. The rest is aluminium on black leather. The joint is a
true dovetail; its shape is `TAILS` in `scenes.py`.

| Scenes | Where |
| --- | --- |
| `hero`, `hero-tall` | Homepage hero, and the social cards |
| `fifth` | AI section: one stack in five has fallen |
| `stage0` to `stage3` | How we work; `stage1` is also on the homepage |
| `guide-*` | One idea per guide: its header and its card on Resources; `guide-gap` is also the 404 page, and `guide-seam` is About |
| `knurl` | Behind interior page headings |
| `joint` | Services: the walnut part above its sockets |
| `leather` | Closing call to action |
