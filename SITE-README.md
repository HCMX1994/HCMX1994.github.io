# Complete personal website

The redesigned website is now a complete static site. GitHub Pages publishes `_site`; local preview serves the same public build and adds the owner's local BD-RIS notes in memory. The notes are never written to `_site`. No page relies on the old live website for its own content.

## Build and check

```sh
python -m pip install -r scripts/requirements-site.txt
python scripts/build_site.py
python scripts/check_site.py
node scripts/preview.cjs
```

Open http://127.0.0.1:4173/. If Python is not on PATH, set `SITE_PYTHON` to its executable path before starting the Node preview. This workspace also supports dependencies installed under `.build-deps`.

## Edit content

- `_includes/academic-home.html`: homepage text, project entries, selected research and navigation.
- `_layouts/academic-home.html`: shared document shell.
- `assets/css/academic-home.css`: shared homepage, archive and article styles.
- `assets/js/bd-ris-model.js`: pure eight-element, lossless near/far illumination and S-parameter comparison model. Reflection compares diagonal R with fully connected reciprocal unitary R. Transmission compares diagonal T with non-diagonal unitary T; both are lifted to reciprocal 16-port S matrices. Both designs optimise the same target-power / mean-sidelobe-region objective. The separate paired example has eight independent two-port groups and R/T/hybrid steering. Run `node scripts/test_bd_ris.cjs` after changes.
- `assets/js/bd-ris-demo.js`: compact browser controls, common-scale beam plots, matrix displays and direction markers. Both scripts are fingerprinted by the builder and have no external dependencies or API requests.
- `local/bd-ris-method.html`: the owner's expandable **Assumptions, method & references** notes. The existing `local/` Git ignore rule keeps this file out of source commits. Only `scripts/preview.cjs`, bound to `127.0.0.1`, inserts it into the local homepage response; the public build, page source and deployment artifact omit it. Keep a private backup when moving to another computer. There is no online owner login: even the owner must use local preview to open this section. The public demo code and its short illustrative-model notice remain public.
- `_posts/*.md`: complete news originals, dates, local URLs and images.
- `_publications/*.md`: retained source reference only; not built or published. The complete publication list is on Google Scholar.
- `_portfolio/*.md`: research prototype images and details.
- `_teaching/*.md`: course records.
- `images/` and `files/`: public original media and downloads.

The existing Markdown/front-matter format is retained. New date values may be `YYYY`, `YYYY-MM` or `YYYY-MM-DD`; precision is preserved in the display. News, portfolio and teaching permalinks are preserved. Homepage selected papers link to their external sources, and the full publication list links to Google Scholar. The former `/publications/` index redirects to Google Scholar; separate local publication records are no longer generated.

The old Jekyll templates remain in the source for reference, but the production workflow uses the Python static builder. Demo CV/talk/template content is not published as personal content. Only public collections and explicitly selected asset directories are copied; local source archives, scratch files, the supplied full CV PDF, scripts and dependency folders are excluded.

The opening section shows the portrait and a short introduction on the right. The four-university overview leads directly into About, followed by News, Research, Projects and Publications. The BD-RIS demonstration follows Publications, before the detailed experience and academic service sections, with controls and plots side by side on desktop and stacked on smaller screens. The local BD-RIS preview opens with **Near field**, **Reflection**, and **Sidelobe suppression**. Near/far illumination is shared across both tabs. Every illumination supports reflection and transmission beam steering. The primary tab overlays phase-only and joint amplitude–phase solutions under the same aperture, captured input power, target, guard sector and objective. **Target power** removes the sidelobe penalty; **Sidelobe suppression** trades target power against mean power outside a fixed guard, rather than imposing a taper. D uses multi-start phase optimisation, not a fixed phase-aligned comparator. A suppression optimum may shift its actual peak slightly; the green ray marks the requested target. The **Back-to-back pairs** tab retains independent R/T steering and the split control. Source position, numerical readouts, full S matrices and methods are folded by default. The default panel explicitly identifies the model as illustrative.

After changing the BD-RIS model or its assumptions, also run `node scripts/audit_bd_ris.cjs`. The current audit sweeps all 111 target-angle settings in every illumination / operation / objective combination, near-source distance steps and source-angle boundaries, and all suppression weights at centre/edge targets (1,194 comparison states), plus 666 paired states. Unit checks cover the spherical-to-plane-wave limit, analytic array factors and coherent bounds, phase-only optimisation, the Hermitian eigensolver, reciprocal synthesis, common objectives, and both-sided power conservation. Numerical consistency is not full-wave or hardware validation. Earlier four-port model files and tests are retained only as local backups under `tmp/bd-ris-before-near-far/`.

The active visual theme is **Modern Collegiate**: a deep teal navigation bar, a pale warm-grey academic-journey strip with official university logos, serif headings, a portrait on the right, and three research columns on desktop. The journey summarises four universities: Lancaster, Imperial, Kent and Xidian. Xidian includes both bachelor's and master's study; the complete experience timeline retains both Lancaster appointments, including the postdoctoral role. Local SVG and PNG identity assets are documented in `images/institutions/SOURCES.md`. The final `.collegiate-site` rules in `assets/css/academic-home.css` apply consistently to the homepage and the complete archive/detail pages. All content, the embedded BD-RIS lab, Scholar refresh and MapMyVisitors integration are retained; older news and projects remain expandable.

O

## Publish

The homepage photo is `images/xuekang-liu-airport.jpg`, retaining the supplied original's full 5273 × 3515 resolution with light JPEG compression (quality 98). Its 4:3 landscape crop is defined only by `.hero-portrait-window` and the image positioning in the stylesheet; no face retouching is applied. The desktop profile panel is capped at 437 px wide. Keep the full-resolution original separately when changing the crop later.

The root file `85d24de9d58fae23945a5d596cb929cc.txt` is the public WeChat website verification file. The builder explicitly copies it to the published root on every deployment, including scheduled Scholar updates. Keep its filename and contents unchanged while the verification is in use.

After reviewing the site, publish the source to the repository's default branch and set GitHub Pages **Source = GitHub Actions**. `.github/workflows/pages.yml` installs the pinned build packages, refreshes the Scholar snapshot, builds and validates the complete site, and deploys `_site`.

Scholar refreshing is best effort: requests can be challenged, in which case the last verified snapshot and its original date remain. The page displays the last verified date. Check the workflow status in GitHub Actions after publishing; the site builder and link checker run before deployment.

### Google Scholar automatic updates

The updater supports the SerpApi Google Scholar Author API. Create a free account at https://serpapi.com/users/sign_up?plan=free, then add its API key as a repository Actions secret named `SERPAPI_API_KEY` (Settings > Secrets and variables > Actions > New repository secret). Never put the key in a source file, a commit, or browser JavaScript.

With this secret present, the workflow requests the author profile once through SerpApi on each run, validates the author ID and all three lifetime metrics, then saves the snapshot and deploys it. It is scheduled six times per day, every four hours at 00:23, 04:23, 08:23, 12:23, 16:23 and 20:23 UTC. Website updates and manual runs also trigger a refresh. Without the secret it falls back to a direct public-profile request, which Google may block. Errors preserve the last successful numbers and their original date. A successful website deployment does not by itself mean that the metrics refreshed: check the `Refresh Scholar snapshot` log for its outcome. To verify setup immediately, run this workflow manually from Actions > Publish website and preserve statistics > Run workflow.

The free plan currently includes 250 requests per month (checked 6 October 2026); six scheduled requests per day use at most 186 in a 31-day month, leaving 64 for website updates or manual runs if this is the account's only API usage. Only successful, uncached requests count toward the quota. Check https://serpapi.com/pricing for current limits. No paid plan is required for this site's expected usage.

### WoS editor records and local daily sync (2026-12-06)

- `scripts/update_wos.py` now also reads the exact `Verified editor records` row from the public WoS profile and stores it as the optional field `verified_editor_records` in `assets/data/wos.json`. Peer reviews stay required (with the zero-drop guard); an unreadable or suspicious editor count keeps the last good value. Snapshots without the field still validate and render a single metric.
- The service block shows both metrics side by side (234 · 2), one "Last verified" line under them, and Editorial service on its own row below. CSS: `WoS editor records 2026-12-06` block at the end of `assets/css/academic-home.css`. Tests: `scripts/test_update_wos.py` (7 tests).
- The count is refreshed daily on the owner's PC by the Windows task `Homepage WoS review sync` (`G:\Codex\自动任务\WoS审稿同步\`), which pushes only `assets/data/wos.json` from its own clone of master. It picks up the editor-records logic now that these script changes are on master.
- Preview screenshots are deleted after review and are not kept on disk.

### Compact mobile header with a Menu button (2026-12-07)

- On screens up to 760px the dark header is now one row: `XL / Xuekang Liu` on the left and a `Menu` button on the right. Tapping it drops down a two-column panel with the eight section links and a full-width `Get in touch`; it closes on a link tap, an outside tap, Escape or the `Close` button. Desktop and tablet layouts (above 760px) are unchanged; the button is `display:none` there.
- Markup: `<button class="nav-toggle">` plus `id="site-nav"` on the main `<nav>` in `_includes/academic-home.html` (shared by every page). Script: small IIFE appended to `assets/js/profile-stats.js` (loaded on all pages); it adds `.nav-ready` to the header, so without JavaScript the links simply stay visible below the name. Styles: the `Mobile header 2026-12-07` block at the end of `assets/css/academic-home.css`.
- Revert: remove that CSS block, the JS IIFE and the button/id. Originals are in `local/mobile-header-20261207/`.
