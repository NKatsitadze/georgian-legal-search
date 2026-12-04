# Datasheet: Georgian laws dataset (v0)

Thirteen Georgian laws from the official legislative database, matsne.gov.ge, split into articles and search
chunks. Every article keeps its status (in force, repealed, or not yet in force), the version it came
from, and a link to that exact version on matsne.

**Status:** v0, built 2026-11-24/25, not yet published. Before publishing (Phase 7): confirm the
license for our additions and ask the Legislative Herald for a written OK (see "Legal status").
**Quality:** all 10 quality checks pass for all 17 laws; see [quality/REPORT.md](quality/REPORT.md). The first 7
laws are v0 (2026-11-24/25); batch 1 (Constitution, State Pensions, Funded Pensions, Road Traffic, Aliens,
Enforcement) was added on 2026-12-01; batch 2 (the big codes, one at a time) added the Criminal Code and the
Criminal Procedure Code on 2026-12-02 and the Civil Procedure Code and the
General Administrative Code on 2026-12-04.

> **matsne.gov.ge is the authoritative source.** This dataset is a copy made for search and research.
> It is not legal advice, and it can be behind the official text. For anything that matters, read the law
> on matsne.

## 1. Why it exists

No open, article-level dataset of Georgian laws existed (a Hugging Face search on 2026-11-24 found none).
This one is the base for three things:
- an open **retrieval benchmark** for Georgian legal search (built from a frozen snapshot of this data);
- a **reference assistant** that explains what these laws say, with citations to the exact article;
- anyone else's Georgian legal search, question answering or language research.

A non-commercial open project.

## 2. What is in it

| law | Georgian title | matsne ID | version | consolidated on | articles | in force | repealed | future only | chunks |
|---|---|---|---|---|---|---|---|---|---|
| constitution | საქართველოს კონსტიტუცია | 30346 | 36 | 29/06/2020 | 78 | 78 | 0 | 0 | 87 |
| labor-code | საქართველოს შრომის კოდექსი | 1155567 | 29 | 16/09/2026 | 93 | 88 | 5 | 0 | 111 |
| tax-code | საქართველოს საგადასახადო კოდექსი | 1043717 | 248 | 28/10/2026 | 368 | 305 | 63 | 0 | 637 |
| civil-code | საქართველოს სამოქალაქო კოდექსი | 31702 | 140 | 25/06/2026 | 1,598 | 1,413 | 185 | 0 | 1,467 |
| admin-offences-code | საქართველოს ადმინისტრაციულ სამართალდარღვევათა კოდექსი | 28216 | 643 | 25/11/2026 | 853 | 653 | 181 | 19 | 1,031 |
| consumer-rights | მომხმარებლის უფლებების დაცვის შესახებ | 5420598 | 3 | 15/12/2023 | 39 | 39 | 0 | 0 | 64 |
| personal-data | პერსონალურ მონაცემთა დაცვის შესახებ | 5827307 | 9 | 10/06/2026 | 90 | 82 | 8 | 0 | 134 |
| entrepreneurs | მეწარმეთა შესახებ | 5230186 | 13 | 26/11/2025 | 256 | 256 | 0 | 0 | 323 |
| state-pensions | სახელმწიფო პენსიის შესახებ | 27946 | 30 | 28/04/2026 | 30 | 22 | 8 | 0 | 25 |
| funded-pensions | დაგროვებითი პენსიის შესახებ | 4280127 | 13 | 16/09/2026 | 60 | 50 | 9 | 1 | 111 |
| road-traffic | საგზაო მოძრაობის შესახებ | 2169396 | 36 | 25/06/2026 | 69 | 69 | 0 | 0 | 201 |
| aliens | უცხოელთა და მოქალაქეობის არმქონე პირთა სამართლებრივი მდგომარეობის შესახებ | 2278806 | 23 | 25/06/2026 | 98 | 97 | 1 | 0 | 153 |
| enforcement | სააღსრულებო წარმოებათა შესახებ | 18442 | 134 | 10/11/2026 | 230 | 164 | 66 | 0 | 243 |
| criminal-code | საქართველოს სისხლის სამართლის კოდექსი | 16426 | 296 | 25/06/2026 | 580 | 528 | 52 | 0 | 603 |
| criminal-procedure | საქართველოს სისხლის სამართლის საპროცესო კოდექსი | 90034 | 179 | 28/10/2026 | 382 | 358 | 24 | 0 | 508 |
| civil-procedure | საქართველოს სამოქალაქო საპროცესო კოდექსი | 29962 | 178 | 24/06/2026 | 644 | 586 | 58 | 0 | 697 |
| general-admin-code | საქართველოს ზოგადი ადმინისტრაციული კოდექსი | 16270 | 45 | 17/12/2025 | 235 | 185 | 50 | 0 | 192 |
| **total** | | | | | **5,703** | **4,973** | **710** | **20** | **6,587** |

- **Version** is matsne's number for the consolidated version (0 = oldest). Each law is the newest
  consolidated version available when downloaded (2026-11-24 for the first 7, 2026-12-01 for batch 1, 2026-12-02 for the Criminal Code and Criminal Procedure Code, 2026-12-04 for the Civil Procedure and General Administrative Codes); the daily
  job keeps them current.
- **Repealed** articles are kept, with an empty text and status `repealed`, so the numbering stays
  complete and a citation to a repealed article can be recognized.
- **Future only**: articles that exist only as text not yet in force (e.g. Administrative Offences
  165¹²–165²³, from 2030). Besides these, 61 blocks of future text are attached to articles in force.
- Language: Georgian (Mkhedruli script), official text only. No translations.
- Not included: subordinate acts (decrees, orders; their consolidated versions are a paid matsne service),
  court decisions, Constitutional Court rulings, commentary, older versions of the laws.

## 3. Files and fields

```
data/processed/<law_id>/v<version>/
  law.json             one law
  articles.jsonl       one article per line
  chunks.jsonl         one search chunk per line (an article, or part of a long one)
  embeddings.npy       chunk vectors (georgian-e5-small, 384 numbers each, same order as chunks.jsonl)
  embeddings.ids.json  the chunk_id of each vector
  report.json / .md    this law's quality checks
```

**law.json**

| field | meaning |
|---|---|
| `law_id` | our ID, e.g. `labor-code` |
| `matsne_id`, `number`, `title`, `doc_type`, `adopted`, `registration_code` | as shown on matsne |
| `publication_index`, `publication_date`, `versions_count` | which consolidated version this is, its date, how many exist |
| `fetched_at`, `raw_html`, `raw_html_sha256`, `raw_pdf`, `raw_pdf_sha256` | when downloaded, and fingerprints of the exact files used |
| `title_lines`, `closing_lines` | the heading above the first article, and the signature block at the end |
| `parser_version`, `embedding_model` | the code and model that produced the files |

**articles.jsonl**

| field | meaning |
|---|---|
| `article_id` | `<law_id>:<number>`, inserted articles with a dot: Art. 54¹ → `labor-code:54.1` |
| `number_display`, `sort_key` | "54¹" as printed; `[54, 1]` for sorting |
| `title`, `hierarchy` | article title; the book / part / chapter headings above it |
| `status` | `in_force`, `repealed`, or `pending` (exists only as future text) |
| `text` | the text in force, one numbered part or item per line; footnotes and removed parts are kept out |
| `pending` | future text: `[{text, effective_from (YYYY-MM-DD), replaces_article}]`. `replaces_article: true` means the whole article will be replaced |
| `removed_parts` | lines like "3. (ამოღებულია - 11.12.2015, №4625)." for parts that were removed |
| `amendment_refs` | matsne's footnotes naming the laws that amended this article (all formats, from Soviet-era decrees to today's) |
| `court_notes` | Constitutional Court notes matsne adds to the text in brackets (e.g. a part declared unconstitutional); not law text, but important when reading the article |
| `annotations` | matsne's "#" links to related material (e.g. EU case law): `[{label, url}]` |
| `publication_index`, `publication_date`, `first_seen_publication`, `last_seen_publication` | which version the text comes from, and the range of versions in our history where it appears (one version so far) |
| `text_sha256`, `source_url` | fingerprint of `text`; link to this version on matsne |

Superscripts are written as Unicode superscript digits (54¹). Tables are flattened: one row per line,
cells separated by ` | `.

**chunks.jsonl**

| field | meaning |
|---|---|
| `chunk_id` | the article ID, plus `#n` when a long article is split (`civil-code:18#2`), or `~pendingN` for future text (`admin-offences-code:38~pending1`) |
| `article_id`, `law_id` | where it comes from |
| `header` | law title, hierarchy, article number and title; meant to be embedded together with `text` |
| `text` | the chunk text |
| `status`, `effective_from` | `in_force` or `pending` (with its date) |
| `token_count` | header + text in the search model's tokenizer; always ≤ 512 |

Long articles are split at numbered parts, then at lettered items, so a chunk never cuts a sentence.
Repealed articles have no chunks.

## 4. How it was made

1. **Download** (`src/legal_ai/matsne.py`): for each law, its HTML page and the PDF of the same version.
   One request every 12 seconds (matsne's robots.txt asks for 10), no search pages. Each file is archived
   with its SHA-256 in `data/raw/manifest.jsonl`.
2. **Two independent readers.** The HTML reader (`parse_html.py`) handles both of matsne's markup
   systems: older codes use heading links, newer laws use structured anchors. The PDF reader
   (`parse_pdf.py`) reads the same version by text position, including superscripts and page breaks. The
   two results are compared article by article (check 2).
3. **Cleaning.** Footnotes, removed parts and "#" link marks are moved out of the text into their own
   fields. Future text (matsne shows it in brackets, highlighted, ending with "(ამოქმედდეს <date>)") is
   moved to `pending`, with its date. Unicode NFC; zero-width characters and soft hyphens removed. Spaces
   that the HTML leaves unclear are decided by the PDF (`spacing.py`).
4. **Kept as published.** Errors in the official text are not corrected; they are listed in
   `quality/source-typos.json` (one Latin letter in a Georgian word, five odd spaces, all in
   Administrative Offences).
5. **Chunks and vectors.** Chunks are counted with the tokenizer of the search model,
   [georgian-e5-small](https://huggingface.co/nkatsitadze/georgian-e5-small) (MIT, 512-token limit), and
   embedded with it.
6. **Checks** (`checks.py`), run on every build; any failure blocks a release:

   | # | check |
   |---|---|
   | 1 | the right document (the current law, not a repealed predecessor) |
   | 2 | HTML and PDF readers agree on every article's letters and digits |
   | 3 | no gaps in numbering; every gap explained by a repealed article |
   | 4 | nothing lost: every line of the body ends up in exactly one field |
   | 5 | status markers counted: repealed, removed parts, future text with a readable date |
   | 6 | footnotes and removed items separated from the text |
   | 7 | clean characters: NFC, no control characters, no mixed scripts, only expected punctuation, no stray spaces next to punctuation |
   | 8 | every chunk fits the search model's 512 tokens |
   | 9 | changes since the previous version listed (from the first update on) |
   | 10 | a person compared sample articles with matsne: 80 articles over the first 7 laws, 60 over batch 1, 10 each for the four codes of batch 2 |

Rebuild one law with `uv run python -m legal_ai.build <law_id>`, and the overall report with
`uv run python -m legal_ai.quality_report`.

## 5. Known limitations

- **Dates are per version of the whole law**, not per article. matsne publishes consolidated versions of
  the whole law and does not give an effective date for each article. `effective_from` exists only where
  matsne states a future date.
- **Consolidation delay.** A consolidated version can appear some time after the amending law is
  published, so the dataset can lag behind the law in force.
- **Spacing** follows the PDF where it can be decided and the web page elsewhere. Letters and digits are
  checked against the PDF; spacing is checked only by rules.
- **Eye check depth varies.** For Consumer Rights, Entrepreneurs and Personal Data the review was quick
  (about 1–3 seconds per article), and the batch-1 laws and Admin Offences v643 got a quick look too (about
  9 seconds per article, side by side with matsne's text on the review page, 2026-12-01); for those laws the
  automatic checks (HTML vs PDF, and the pattern checks for mistakes both copies share) are the main evidence.
- **Cross-references** between articles are not extracted yet.
- **Inserted article numbers and vector search:** the search model's tokenizer reads "3¹" as "31".
  Use `article_id` (or keyword search) to look up an article by number.
- Only 17 laws, no bylaws or court practice. Questions about anything else are out of scope.

## 6. Intended use

**Good uses:** search and question answering over these laws, with citations; retrieval benchmarks;
studying Georgian legal language; tracking how the laws change (from Phase 5 on).

**Not for:**
- **legal advice about a person's own situation.** Explaining what a law says is fine. Applying it to
  someone's case needs a lawyer, and Anthropic's usage policy requires a qualified person to review such
  answers when they come from Claude;
- **treating this copy as the official text.** Cite matsne (`source_url`) in anything that matters;
- **assuming the text is current** without checking `publication_date` against matsne.

## 7. Legal status

- **The law texts are not protected by copyright.** Georgia's Law on Copyright and Neighbouring Rights,
  Art. 8(1)(a), excludes official documents such as laws.
- **matsne holds a database right** (same law, Art. 54–56) against copying all or a substantial part of
  its database. A lawful user may extract and re-use insubstantial parts for any purpose (Art. 55(1)).
  17 laws out of matsne's large collection, downloaded once at the requested crawl rate, is an
  insubstantial part in our reading. This is our reading, not legal advice. A written confirmation from
  the Legislative Herald will be requested before publishing.
- **Our additions** (structure, IDs, metadata, chunks, vectors, quality reports): license to be decided
  before publishing; CC BY 4.0 is proposed.
- The search model georgian-e5-small is MIT-licensed.
- The raw HTML and PDF files are archived for reproducibility. Whether they are published is decided in
  Phase 7.

## 8. Maintenance

- Planned (Phase 5): a daily check of matsne for new versions. A changed law is rebuilt, re-checked
  (all 10 checks, including the list of changed articles), and released as a new versioned snapshot with
  a changelog. Future text is switched on when its date arrives.
- The benchmark uses a frozen snapshot, so its scores stay comparable while the live dataset updates.
- Errors: to be reported through the project's repository (link added on publication).
