# UI verification

What was checked, how, and what remains. Claude in Chrome was not available, so
manual checks used the built-in preview browser of the editor, and repeatable
checks use headless Chromium through Playwright (`cd web && npm run build &&
npm test`).

## Phases 5 to 8: shell, run view, bug detail, compare, try-it

Checked in the preview browser against `heckle serve`, at 1440 px unless noted:

- [x] Recorded run plays, pauses and reaches execution 5000; code lines and bug
      cards appear as it plays.
- [x] All four bug cards open; the shrinker plays and steps back.
- [x] Fixed-agent run shows no bugs and an empty bug detail.
- [x] Live mode: a guided run with seed 1 and 5000 executions streamed and
      finished with the same totals as the recorded run.
- [x] Try-it, live: a clean input and an injected input that calls `delete_file`.
- [x] Command palette opens with Ctrl+K and toggles the theme with Enter.
- [x] Header link lands the section heading below the sticky playbar.
- [x] Dark theme (run view), and 390 px width without horizontal page scroll.

Checked by Playwright on the static build:

- [x] Replay loads without a live server; a run plays to the end.
- [x] Bug card, shrinker step, fixed-agent empty state.
- [x] Theme toggle persists across reload; palette by keyboard.
- [x] Reduced motion shows the finished state.
- [x] No horizontal page scroll at 1440, 820 and 390 px; full-page screenshots
      at 820 and 390 px were reviewed.
- [x] No console errors, warnings or failed requests in any test. The CI badge is
      stubbed in tests, so its real loading is not covered there.

## Phase 9: polish, accessibility, deployment

- [x] axe-core finds no violations on the replay page in light or dark theme
      (contrast included). It does not check every state, such as hover.
- [x] Tabbing shows the skip link and a solid focus ring.
- [x] First screen at 1440 px compared side by side with stripe.com and
      createos.sh.
- [x] GIF of the main flow (`images/demo.gif`), recorded with Playwright.

The keyboard palette test failed once locally and once in CI: Ctrl+K could
arrive after the page was visible but before its key listener was attached. The
listener is now attached before the first paint.

## First-time visitor pass

- [x] Plain-language labels, a "test your own agent" guide, and a new page order.
      Full-page screenshots at 1440 and 390 px reviewed; all browser tests pass.
- [x] The example agent shown in the guide was run with the command shown: it
      reports one bug and exits with status 1.
- [ ] Not tried with real first-time users. The install commands, without the
      activation line, were run from a fresh clone on Windows only.

## Remaining

- [ ] Hover states, reviewed by eye.
- [ ] Live mode has no automated browser test.
- [ ] Interactions in browsers other than Chromium (Firefox and WebKit were only
      checked to load the page).

The deployed site, <https://prakartii.github.io/Heckle/>, was checked with
headless Chromium: it played a run to execution 5000, opened a bug card and
toggled the theme, with no console errors or failed requests.
