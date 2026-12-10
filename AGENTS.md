# AGENTS.md

You are an expert in Astro, TypeScript, Tailwind CSS, and static web development. You write maintainable, performant, and accessible code.

## Project Overview

This is a static personal profile site built with Astro. The project uses:

- **Build Tool / Framework**: Astro (static output, no client-side framework runtime)
- **Styling**: Tailwind CSS v4 (via `@tailwindcss/vite`), plus a small set of CSS custom properties for theme tokens
- **Internationalization**: hand-rolled, path-based (`/zh-CN/`, `/zh-TW/`, `/en-US/`), content lives in `src/data/index.ts`
- **Type Safety**: TypeScript with Astro's strict tsconfig preset

## Architecture

### Project Structure

- `src/data/index.ts` - all page content for every locale (tagline, bio, contact, tags, languages, visited regions); edit here for copy changes
- `src/data/ticket-outlines.ts` - generated (do not edit): Source Han Serif outlines of every Chinese string on the visited-region tickets plus the circled 售. Re-run `python3 scripts/outline-tickets.py` (needs `fonttools`, Node, and Source Han Serif's `SourceHanSerif.ttc` installed locally) after changing any region name or ticket station; `Tickets.astro` throws at build time if an outline is missing
- `src/utils/rainbow.ts` - the pride-flag colors shared by the `<rainbow>` tag and the `@handle` burst
- `src/utils/richText.ts` - parses the small inline-tag syntax (`<b>`, `<code>`, `<a href="…">`, `<rainbow>`) used inside `bio.template` and tag strings
- `src/icons.ts` - three icon registries: `ICONS` (neutral lucide-derived stroke icons, tinted via `currentColor`), `BRAND_ICONS` (self-colored brand marks: X/Twitter, LinkedIn) and `MATERIAL_ICONS` (Material Symbols Outlined path data, filled, used for the per-tag icons)
- `src/layouts/Base.astro` - HTML shell: head/meta (SEO, Open Graph/Twitter, hreflang), `ClientRouter` for view-transition page swaps, theme-flash-prevention script, page container
- `src/components/Profile.astro` - renders the whole profile page body for a given locale
- `src/components/RichText.astro` - renders one `parseRichText` token stream (bold/code/rainbow/link) as markup
- `src/components/Icon.astro` - renders one icon from either registry in `src/icons.ts`
- `src/components/ThemeToggle.astro` - client-side theme cycle (auto/light/dark), persisted to `localStorage`, crossfades via the View Transitions API
- `src/components/LangToggle.astro` - locale switcher (native `<details>`, links to the other locale routes)
- `src/pages/zh-CN/index.astro`, `src/pages/zh-TW/index.astro`, `src/pages/en-US/index.astro` - one static page per locale
- `src/pages/index.astro` - `/` root: client-side redirect to the browser's preferred locale, with a no-JS link fallback (used locally and whenever the Worker doesn't run, e.g. `npm run preview`)
- `src/worker.ts` - Cloudflare Worker in front of the static assets (`wrangler.jsonc`, `run_worker_first`): legacy-host redirects, `/` (and `/en`, `/zh`) to the best-matching locale by `Accept-Language` (the primary path in production; `src/pages/index.astro` is the fallback), and trimming the 404 page to the matching language. Deploys on push to `main`
- `src/components/ConsoleEasterEgg.astro` - logs a styled message to the browser console
- `src/styles/global.css` - Tailwind entrypoint + theme CSS variables (`--bg`, `--fg`, etc.) switched via `[data-theme]` / `prefers-color-scheme`, plus the `.rich-link` hover effect and the dropdown open/close animation (`.dropdown-panel`; the close half is driven by `LangToggle.astro`'s script)

### Key Features

- Multi-language support (English, Simplified Chinese, Traditional Chinese) via static per-locale routes, with an edge-side `Accept-Language` redirect at `/`
- Client-side navigation between locale/pages via Astro's `ClientRouter` (View Transitions), falling back to a normal full navigation without JS
- Theme mode: auto (follows system) / light / dark, no flash-of-wrong-theme on load, crossfades on toggle
- No client-side framework or hydration — every page is static HTML; the only JS is the toggle scripts and the outside-click-to-close handler

## Commands

- `npm run dev` - start the Astro dev server
- `npm run build` - build the static site to `dist/`
- `npm run preview` - preview the production build locally (static files only — does not run `src/worker.ts`)
- `npm run preview:worker` - build, then preview through the actual Cloudflare Worker (`wrangler dev`) — needed to test anything in `src/worker.ts` (host redirects, locale redirects, 404 handling)
- `npm run lint` - lint with ESLint (`eslint-plugin-astro` + `typescript-eslint`)
- `npm run format` - format with Prettier

## Development Guidelines

### Code Style

- Prefer plain Astro components (`.astro`) over client-side JS; only reach for a `<script>` block when the interaction genuinely needs to run in the browser (theme/locale toggles)
- Style with Tailwind utility classes; use the semantic color tokens (`bg`, `bg-muted`, `fg`, `fg-muted`, `fg-subtle`, `border`, `border-strong`, `ring`) defined in `src/styles/global.css` instead of raw hex values, so light/dark stay in sync
- Keep content (copy, contact info, visited regions) in `src/data/index.ts`, not hardcoded in components
- For copy that needs inline bold/link/code/rainbow styling, use the `<b>`/`<a href="…">`/`<code>`/`<rainbow>` tags supported by `parseRichText`, not ad hoc markup in the component
- Follow ESLint and Prettier configurations

### Astro view transitions

- `Base.astro` includes `<ClientRouter fallback="swap" />`, so any inline `<script>` whose content is byte-identical across pages (which is every per-component script here, since they're not templated per-locale) only ever executes once — see the comments in `ThemeToggle.astro` and `LangToggle.astro`. New per-page scripts must re-query the DOM at call time (not cache element references) and bind listeners on `document`/`window` (which persist across transitions) rather than on the element itself
- Transition swaps also reset any runtime-set `<html>`/`<body>` attribute that isn't part of the incoming page's static markup (e.g. `data-theme`) — reapply such state on the `astro:after-swap` event

### Internationalization

- All three locales (`zh-CN`, `zh-TW`, `en-US`) are entries in the single `profile` record in `src/data/index.ts` — when adding a field, add it for all three locales in the same edit
- zh-TW is written for a Taiwan-reading audience, not a straight simplified→traditional character conversion — mainland-specific terms and phrasing get re-localized (e.g. the major name), while real proper nouns (place names, the university's actual name) are just script-converted
- Locale routing is static/path-based; there is no runtime language switch, only navigation between `/zh-CN/`, `/zh-TW/`, `/en-US/`

### Design constraints (Material-flavored redesign)

- Loosely Material 3 in look, not in spec: large-radius `bg-surface` containers with true round corners for the hero and the segmented list (44px over 28px padding on phones, 56px over 40px from `sm`, so their content lines up), so the handle pill, contact chips, theme toggle and corner tickets all sit concentric in them, pill chips for every list item, round icon buttons, and the `.state-layer` hover wash instead of background-color swaps
- Tonal palette derived from the brand blue `#3a5e78` (see the comment atop `global.css`); `primary` (dark: `#92bdde`) is the single accent, used for section titles, inline links and the focus ring. Contact links, the section icons, the current item in the language menu and the non-home tickets use the `tonal` colors, home tickets the pink `ticket` tokens; everything else stays neutral
- No gradients/glows, no emoji, no elevation shadows on containers (only the dropdown panel floats)
- Body text font stack leads with `'Google Sans Flex'` but with no `@font-face`/webfont backing it at all — no url() src, no file, no Google Fonts link. It's there only for visitors who happen to have it installed locally; everyone else falls through immediately to the system stack (`-apple-system`/`BlinkMacSystemFont`/`Segoe UI`, per-locale PingFang SC/TC / Microsoft YaHei/JhengHei UI for CJK). A self-hosted webfont (even base64-inlined, with `font-display` tuned every which way) reliably still reflowed text once/if it swapped in — visibly shifting the tagline's line wrap and the contact-row icons — so there is deliberately no async font load of any kind to avoid at all; system monospace stack for eyebrows/labels, same reasoning
- Languages / tags / visited regions form one Material "segmented list" below the hero card: one item per group (leading tonal icon, headline, then the entries), 2px gaps, round outer corners. Languages and tags are neutral `surface-high` chips (text selectable); visited regions are tiny China Railway tickets (`Tickets.astro`): top right the issuing-station mark (a station actually visited, from `BEENTO_TICKETS` in `src/data/index.ts`, one record per region holding its name in every locale, then a circled 售), the Chinese name in Song type over the en-US name (all the Song type is pre-outlined Source Han Serif; screen readers get only each region's name, once, in the page's language, and every other ticket detail is aria-hidden; transparent real-text layers under the outlines keep find-in-page working), and as a big faint bottom-right backdrop that station's 12306 telegraph code (`code`), and a conductor's punch notch clipped out of the bottom edge; home regions are pink red tickets (`ticket`/`ticket-ink`/`on-ticket` tokens), the rest blue tickets in the tonal colors; 3 per row on phones, 4 from `sm`, 6 from `md`, the list running under the section icon so the English names fit; the last row stretches to fill so the tickets in the section's bottom corners get a 16px outer corner, concentric with the section
- Easter egg: clicking the `@handle` pill (`Handle.astro`) bursts rainbow copies of it that fall and pile up in the hero card's `.handle-pit` layer (behind the content, clipped to the card) with a small hand-rolled capsule rigid-body sim; pills resting fully above the card are culled. Sleepers wake on a hit, when a body touching them moves off, and when the card resizes; nothing stays awake past `MAX_AWAKE`, so the loop always ends
- Every interactive pill/button carries `.state-layer` (hover wash, no text selection) and gets a ripple from `src/components/Ripple.astro`
- Dark mode keeps `-webkit-font-smoothing: auto` and drops small (≤14px) `font-medium` text to 400; light uses `antialiased` (same as toursline.cn / lczblog)

### File Operations

- **NEVER use `rm` command** - It permanently deletes files without recovery
- Use `trash` command on macOS to move files to Trash (install via `brew install trash`)
- Alternative: Use `mv` to move files to a safe location before deletion
- For safe file removal: `trash <file>` instead of `rm <file>`

## Docs

- Astro: <https://docs.astro.build/>
- Tailwind CSS: <https://tailwindcss.com/docs>
