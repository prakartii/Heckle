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

## Remaining

- [ ] Hover states and focus rings, reviewed by eye.
- [ ] Contrast measurement in both themes.
- [ ] Side-by-side polish comparison with the sites in `DESIGN_ANALYSIS.md`.
- [ ] GIF of the main flow.
- [ ] Deployed GitHub Pages site.
