# Pictures

Every picture on the site except the portrait is rendered from code with
[Blender](https://www.blender.org) (5.3 or later, Cycles) and converted with `cwebp`
(`brew install webp`).

```sh
render/render.sh              # every scene
render/render.sh road stage0  # only these
```

`scenes.py` holds the materials, the small building blocks, and one block per scene.
`render.sh` holds each scene's size, sample count, and WebP widths. PNGs go to
`render/png/` (not committed); WebPs go to `src/pages/img/scenes/`. Set `BLENDER` when
Blender is not in `/Applications`. The script uses the Mac's GPU through Metal.

The pictures share one set of materials: brushed metal, walnut, and leather, under the same studio light. Each picture
uses them the way a good designer would, not as a code the visitor has to work out, so never single out one part in a
different material unless the words beside it say why. Vary the subject from page to page: a road
through a landscape for where the business is going, joinery for fit, buildings for
the client's business, arches for strength, a table for the partnership.

The joint is a true dovetail that would hold in use: the tails stop it pulling apart, a ledge under each tail carries the
walnut, and screws up through the ledge would stop it lifting out, unseen. See `TAILS` and `LEDGE` in `scenes.py`.

| Scenes | Where |
| --- | --- |
| `road`, `road-tall` | Homepage hero, and the social cards |
| `blend-*` | Homepage AI section. Here metal stands for rules and walnut for AI |
| `stage0` to `stage3` | How we work; `stage2` is also on the thank-you page |
| `guide-*` | One idea per guide: its header and its card on Resources; `guide-gap` is also the 404 page |
| `guide-group` | The acquisition guide: the homepage model from the other side |
| `guide-portion` | The guide on software people avoid: a few pieces set out from the many behind them |
| `guide-train` | The guide on growing without hiring at the same pace: one engine and a longer train |
| `knurl` | Behind interior page headings |
| `business-*` | Homepage: the kinds of business, as models on walnut bases |
| `bridge` | Homepage: the first small piece |
| `joint` | Services |
| `arches` | How we work, beside the terms |
| `table` | About |
| `leather` | Closing call to action |
