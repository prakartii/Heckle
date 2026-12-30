# Design analysis

Studied on 2026-12-30 to learn principles, not to copy. No logo, text, image,
icon, code or layout from either site is used in Heckle.

**Method and its limits.** Claude in Chrome was not available, so this used the
T3 built-in browser at a 1440 x 900 viewport. Values below are computed styles
read from the live pages. Screenshots were viewport-only (no true full-page
capture), and on CreateOS they did not follow scripted scrolling, so lower
sections were assessed from the DOM and computed styles rather than by eye.

## Stripe (home and Billing)

| observed | value |
|---|---|
| display type | one family, weight 300; 56px at -1.4px tracking, 48px at -0.96px, 32px |
| text color | deep navy `rgb(6,27,49)`, secondary `rgb(100,116,141)`; not pure black |
| spacing | gaps of 4, 8, 16, 32, 64px dominate |
| radii | mostly 4px and 6px |
| shadows | rare, large and soft, with negative spread; only on floating product art |
| motion | 240ms color transitions; 800ms ease-out on product panels |
| structure | thin vertical rules frame the content column; sticky product sub-nav |

What makes it feel premium:

- Hierarchy comes from size and color, not heavy weights. A headline states the
  claim in dark ink and continues in grey.
- Whitespace is generous around a few things, while the product art inside is
  dense with real detail.
- The one vivid gradient is confined to a single brand gesture; the rest is
  nearly monochrome.
- Product art is animated UI that shows a state change (one screen turning into
  the next), not decoration.
- A visible grid makes alignment feel deliberate.

## CreateOS

| observed | value |
|---|---|
| display type | Inter 400; 56px at -2.24px, 44px at -1.76px, 32px at -1.28px |
| body | Inter 15 to 18px in mid grey; dense UI mockups at 12.5 to 13px |
| radii | pill buttons; 6, 8, 12px on panels |
| borders | hairline light grey; effectively no shadows |
| motion | 150ms `cubic-bezier(0.4,0,0.2,1)` on almost everything |
| code card | near-black, 12px radius, 13px system mono |

What makes it feel like developer infrastructure:

- A plain headline, one paragraph, two actions of clearly different weight, and
  then immediately the product.
- Mockups are the product's own screens: metric tiles, an activity list, tabs,
  an audit table, a terminal with output. They answer "what would I see?".
- The process is told as an ordered sequence, because order matters there.
- Flat surfaces separated by hairlines read as tooling, not advertising.

## Principles adopted for Heckle

1. **Show the product first.** The hero carries a working miniature of the run
   view fed by a recorded run.
2. **Size and tone make hierarchy.** Weights of 400 to 600, tight tracking on
   display sizes, secondary text in a tinted grey.
3. **Hairlines over shadows.** 1px borders everywhere; one soft shadow level,
   reserved for things that float (palette, hero mockup).
4. **One color means one thing.** The accent means "covered or reached"; red and
   amber mean severity and always carry a word.
5. **Dense inside, calm outside.** Panels are compact and data-rich; sections
   are far apart.
6. **Motion shows a change of state.** Lines lighting, a chart extending, text
   being struck out. Nothing moves just to move.
7. **A visible grid.** A single content column with shared left edges and
   ruled section boundaries.

## Heckle's own identity

- **Mark:** three bars of decreasing length, the last in the accent: an input
  being shrunk. Wordmark "heckle" in JetBrains Mono, lowercase.
- **Accent:** a deep teal-green, chosen to sit apart from both sites' blues and
  violets and to read as "lit" coverage.
- **Neutrals:** green-tinted ink on white; a near-black green-grey in dark mode.
- **Buttons:** 8px radius rectangles, not pills.
