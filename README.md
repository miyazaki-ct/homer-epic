# Homer · Iliad & Odyssey — A Chinese Retranslation with Facing English

[中文说明](README.zh-CN.md)

A static, framework-free bilingual reading site for the **48 books** of Homer's *Iliad* and *Odyssey*: a prose Chinese retranslation laid out paragraph by paragraph against the public-domain English of A. T. Murray (Loeb Classical Library), with one shared glossary governing every proper name.

**Live site:** deployed as a Cloudflare Workers static-asset site (the address is omitted here so the repository does not publish the hosting account identifier).

![Homepage — 48 books, 491,533 Chinese characters](docs/screenshots/home.png)

![Reading view — Odyssey Book 12 with archived line range](docs/screenshots/reader.png)

## What this is

- **1,724 paragraphs / 491,533 Chinese characters**, covering all 24 books of the *Iliad* and all 24 books of the *Odyssey*.
- **1,178 glossary terms + 24 epithets.** One canonical form per name, with deprecated variants recorded and enforced at build time, so a name cannot drift between books.
- **Facing English.** Every paragraph carries its Murray source text; the reader toggles the English column without leaving the page.
- **Line references preserved.** Each book records its Murray line range and its paragraph count.
- **Nothing to install to read it.** Plain HTML, CSS and JavaScript; hash routing; no framework, no bundler, no runtime dependency, no analytics.

## Why it exists

Murray's Loeb translations (1919 for the *Odyssey*, 1924 for the *Iliad*) are in the public domain, but they are awkward to read alongside a modern Chinese version — and the established Chinese translations (Luo Niansheng, Wang Huansheng, Chen Zhongmei) remain under copyright. This project retranslates **from Murray's English only**, so the Chinese text is a new work derived from a public-domain source, and any sentence can be checked against the facing English. It is a reading and study aid, not a substitute for a scholarly edition.

## Repository layout

```
content/{iliad,odyssey}/NN.json     Translator output — the single source of truth
sources/{iliad,odyssey}/NN.json     OCR witness text from the Murray scans (coverage checking)
data/site.json                      Site name, style notes, per-epic metadata
data/glossary.json                  Canonical name forms and banned variants
data/books.json, data/books/*.json  Generated site data (build output, committed for convenience)
scripts/                            Fetch, extract, unit-split, compile, build, audit, preview
assets/                             Stylesheet and renderer
docs/screenshots/                   README images (captured from the live site)
```

## Build and verify

```bash
# Validate content and regenerate data/books/*.json (exits non-zero on failure)
python3 scripts/build.py

# Independent audit: quote balance, stray Latin, duplicated punctuation, ratio outliers
python3 scripts/audit.py

# Bundle a single-file preview at dist/homer-preview.html
python3 scripts/build_preview.py

# Local preview
python3 -m http.server 8901 --bind 127.0.0.1
```

`build.py` enforces the glossary: a banned variant anywhere in a translation — including a book's summary and translator's note — fails the build. `audit.py` separates hard findings from soft hints (length ratios, upstream OCR artifacts), so a clean run means no hard findings.

## Deployment

Static assets only: no server-side code, no database, no KV, no object storage. Static requests are served without invoking a Worker script and do not consume Worker request quota.

```bash
# Stage a whitelist publish directory (index.html, assets/, data/ only)
python3 - <<'PY'
import shutil
from pathlib import Path
out = Path('site-dist')
if out.exists():
    shutil.rmtree(out)
out.mkdir()
shutil.copy2('index.html', out / 'index.html')
shutil.copytree('assets', out / 'assets')
(out / 'data').mkdir()
shutil.copy2('data/site.json', out / 'data/site.json')
shutil.copy2('data/books.json', out / 'data/books.json')
shutil.copytree('data/books', out / 'data/books')
PY

# Deploy; wrangler.toml sets assets.directory = ./site-dist
npx wrangler@4 deploy
```

`wrangler.toml` sets `upload_source_maps = false` and disables `observability`, so no source maps are published and no request metadata is logged. Security headers (CSP, `nosniff`, frame denial, referrer policy) plus `no-transform` come from the staged `_headers` file, which also stops the CDN from injecting its analytics beacon.

Credentials are never stored in the repository; the deploy reads them from `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` in the environment.

## Source, copyright and attribution

- The Greek text and A. T. Murray's Loeb translations (*Iliad* 1924, *Odyssey* 1919) are in the **public domain** and may be used freely.
- The base text is the original Murray Loeb scans held by the Internet Archive and the Perseus Digital Library. Later twentieth-century revisions (Dimock/Wyatt) carry separate editorial rights and were deliberately avoided.
- The English under `sources/` is OCR output from those scans, kept for coverage checking. OCR artifacts in it are not translation defects.
- **The Chinese translation is a new work**, produced with AI assistance and reviewed paragraph by paragraph against Murray's English. It is released under CC BY 4.0. It is not derived from any copyrighted Chinese translation.
- Line numbers refer to Murray's Loeb text, not to the Greek.

## Licence

- **Code** (scripts, stylesheet, renderer): MIT — see [LICENSE](LICENSE).
- **Chinese translation** (`content/`, `data/books*.json`): CC BY 4.0 — see [LICENSE-CONTENT](LICENSE-CONTENT).
- **Murray's English**: public domain.

## Known limitations

- A **reading and study aid**, not a critical edition: no apparatus, no variant readings, no facing Greek.
- Prose translation, not verse. Murray's line breaks and enjambment are not reproduced.
- Where a Murray paragraph ends mid-sentence — the Loeb volumes break paragraphs across page turns — the Chinese paragraph ends the same way and the sentence continues in the next paragraph.
- OCR gaps in the 1920s scans are documented per book in [ROADMAP.md](ROADMAP.md); a few books open with a bridging summary where the scan was illegible.
- The build still reports one soft warning (`odyssey` book 1, witness similarity 0.801). It does not affect the hard checks.

## Progress and errata

Book-by-book status, the fixes applied during the read-through, and the audit trail live in [ROADMAP.md](ROADMAP.md).
