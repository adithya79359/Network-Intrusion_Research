# MJST template execution contract

## Reference and evidence

- Retained DOCX: `D:/3MIT/ids_research/mjst/MJST_Submission_Template_2026.docx`.
- SHA-256: `3e0fde9a6923c2299d5f8cdbc4ed63a9fc05a6d231b3feccfae3d6c685816523`.
- Source: official MJST author-guide link to Google document `1i4MRRArPztO6_vjNCJCO_EzCvJsj0V5XXwYUvwZXlig`, public DOCX export, obtained 12 December 2026.
- One section. Official Google Docs PDF export: `template-reference.pdf`, five pages, 432 × 648 pt. Every page was rendered at 100 dpi in `template-reference-render/page-1.png` through `page-5.png` and visually inspected. These are the authoritative available visual references; the local Word rendering helper failed because `soffice.exe` is unavailable. This is a reference-PDF inspection, not a successful local DOCX render.
- Structural evidence: `template-structure-evidence.json` (all 122 top-level paragraphs, table XML, header/footer and relationship XML), `template-style-evidence.json`, `template-package-inventory.json` (all 21 package entries, sizes and SHA-256), and reproducible extractor `distill_template.py`.
- Packaged section/style/heading/image/content-control audits completed. Field audit identified two PAGE fields but its final console reminder hit a Windows encoding error; direct XML verified both. No controls, comments or footnotes. A single bookmark exists in the body. One mailto hyperlink occurs in the correspondence slot. Eight drawing elements are four Choice/Fallback alternatives, not eight independent visible objects.

## Page system

Preserve the single final `word/document.xml:/w:document/w:body/w:sectPr` and its references. Values in twips: page width **8641**, height **12962**, portrait; left **1440**, right **1009**, top **1151**, bottom **1009**, header **720**, footer **431**. Effective content width is **6192 twips = 4.30 in**. One column (no explicit columns element), page-number start 1. No interior section break.

First-page header enabled (`w:titlePg=1`); odd/even headers enabled in `word/settings.xml`. Header mapping: default `rId8 → header2.xml`, first `rId9 → header3.xml`, even `rId10 → header1.xml`. Footer mapping: default `rId11 → footer2.xml`, even `rId12 → footer1.xml`. First-page footer absent, so the first page displays no page number. Later pages show a 9-point PAGE field at the left on even pages and right on odd pages. Page 1 is nonetheless counted. Header/footer distance and alignment must not be changed silently.

Official render patterns: page 1 title/front matter, ruled abstract and beginning of Introduction; page 2 continued text, Methodology and equation example; page 3 Results and Discussion with table/figure patterns; page 4 conclusion, acknowledgements and references; page 5 continued references and removable instructions. These are flow outcomes, not fixed content capacities.

## Typography and source locators

Locators below use `word/document.xml:/w:document/w:body/w:p[N]`, counting only direct paragraph children; table children do not increment N. All roles use the source's `Normal` paragraph style plus direct properties. The template does **not** use semantic Heading styles. Preserve source `w:pPr` and each appropriate `w:rPr`; copying only visible text loses formatting.

| Role / locator | Actual formatting and allowed reuse |
|---|---|
| Title p1 | Centered, **14-point Bodoni bold**, black, single spacing (240), zero after. Font embedded in four variants. Rewrite title, preferably 2–4 lines maximum at this width; do not reduce font to force a fit. |
| Authors p3 | Centered Times New Roman; names render **11 pt**, inherited from document defaults because runs omit size. Affiliation superscripts remain superscript. Remove p3–p14 for blind version; use only verified author data for identified version. |
| Affiliations p4–p11 | Centered TNR **9 pt**, single spacing, no after-space. p8 is intentional blank separating affiliations. Remove entire block in blind copy. |
| Correspondence p12 | Centered TNR **9 pt italic**, star superscript, `rId6` mailto hyperlink. Remove in blind version, never invent an email. |
| Editorial dates p15–p16 | Left TNR **9 pt**, single, keep-next true. Editor-owned date fields: may remove from review copy or retain labels with empty values, never invent dates. |
| Abstract label p18 | TNR bold; visible run has no explicit size and renders **11 pt** (paragraph-mark size is 10 pt, which is not the visible run size). Single spacing; justified. Preserve actual run pattern. |
| Abstract p20 | TNR **9 pt italic**, justified, 1.15 spacing (276), zero after. One paragraph, ≤250 words. Rewrite from measured results. |
| Keywords p22 | TNR **9 pt**, single; label bold italic, colon italic, list regular. Left=907 twips, hanging=907; continuation aligns after label. ≤5 alphabetized keywords. |
| Main headings p25,37,58,79,85,91 | TNR bold **11 pt actual**, single, justified, native decimal numId1 level0; indent left360/hanging360. Text is unnumbered in w:t; numbering supplies 1.,2.,etc. Do not duplicate numbers in text. Heading labels are editable. Add keep-next only to prevent stranded headings. |
| Body p27,39,60,81,87 | TNR **10 pt**, regular black, justified, 1.15 spacing (276), zero after, no first-line indent. Source uses blank paragraphs between text blocks. Clone these complete paragraphs for more body text. |
| Subheading p41,45,49,62,70 | TNR **10 pt italic**, single, justified, no native numbering. Subsection number is literal content (e.g. 2.1). Clone and rewrite number/text. Keep with following paragraph. |
| Sub-subheading p57,78 | TNR **10 pt regular**, single, justified, literal hierarchical number. Optional instructional suffix italic; remove suffix in final. |
| Table caption p66 | TNR **9 pt**, centered, single, zero after. Above table. Clone for Tables1–7 etc.; keep-next. |
| Table note p68 | TNR **7 pt**, justified, single; optional suffix italic. Clone only needed notes; keep with table. Do not shrink below source size. |
| Figure caption p75–p76 | TNR **9 pt**, centered, single, below figure. Optional italic component suffix. Clone a clean caption pattern; combine into a flowing paragraph if content fits. |
| References p95,98,101,104,106,109,112,115 | TNR **9 pt**, justified, single, zero after; blank 9-point paragraphs between entries. Author–year/alphabetical convention, no numbered bibliography. Clone p95 preserving all run properties; replace with verified references and links. |

Body spacing pattern: clone blank p28 (10 pt single) between paragraphs; clone p34/p35 (10 pt, 1.15) to provide the source's larger gap before major sections. Do not accumulate extra blank paragraphs when removing optional blocks. No paragraph rules in body; source explicitly sets paragraph border values nil. Black text except a noncontent blank p23 mark (color 1d1b11). No generic blue headings, shading or decorative panels.

The source's `Normal` style has no explicit font/size; document defaults are Calibri11. Direct formatting overrides it for visible roles. Never replace carefully formatted text by a plain run that inherits Calibri. The official guide says 10-point TNR throughout but the linked template demonstrably has exceptions above; preserve the actual retained template unless an explicit manuscript decision changes the exception and records it.

## Lists, tables and figures

`word/numbering.xml` is preserve-only. numId1 points to abstractNum1. Main headings level0: decimal `%1.`, start1, left360/hanging360. Levels1–8 define alternating letters/Roman/decimal; not used in the final research prose unless required. Do not convert bibliography to this numbering.

Table source `word/document.xml:/w:document/w:body/w:tbl[1]`, after p66/p67. Fixed width6192 twips, three equal grid columns2064. StyleTable1, left aligned. Black0.75pt top/bottom borders; left/right/inside borders nil. Header row bottom0.75pt makes the third horizontal rule. Table1 style sets single spacing, zero paragraph after, cell padding top/bottom0, left/right108twips. Cells centered TNR9pt; no fill. Four original rows: header plus three blank data rows, no fixed row heights. Original row `cantSplit=0`, `tblHeader=0`.

For measured tables, clone source table/rows and adjust column count/grid and cell widths to sum **6192**. Allow left-aligned descriptors and right-aligned numeric cells, preserving font and rule system. Repeat header if any table spans a page. For user-requested Tables4 and7 specifically, set rows `cantSplit=1`, caption and all table paragraphs except final row `keepNext=1`; move whole block to next page if required. A justified page-break before these blocks is permitted to fulfill the user's explicit one-page requirement. Do not use landscape sections or smaller type as a silent shortcut. If wider schema cannot fit, split into logical panels with retained source typography.

Frontmatter rules are anchored drawing alternatives in p17 and p23, 3895725×19050 EMU = 4.2604×0.02083 in, nearly full text width. Preserve their shape/Choice-Fallback structure and supporting image part; relocating the paragraph with the abstract is allowed. The p73 illustration is placeholder content (box with a/b labels), not a logo: two anchored alternatives, with extents3954145×1109980 and3935067×244475 EMU. Remove/replace the illustration block and its sample labels with actual PR/ROC figures. Clone caption pattern; keep figure and caption together. New figure relationships/media are allowed. Preserve the old media part if still used by the frontmatter rules. Prefer editable vector figure assets with TNR text and retain source plotting code, even if Word embeds a raster preview.

## Header/footer and metadata slots

Headers' first paragraph text is editable while properties remain. First-header p1: journal/volume placeholders; default/even header p1: author placeholder plus journal/volume placeholders. Visible header text renders **7 pt TNR italic**, centered; paragraph-mark properties differ (8ptTNR or6ptCalibri) so retain the existing visible runs. For the blind manuscript, remove the surname portion and avoid fabricated publication volume/page details. A neutral short title or “Blind manuscript” may replace editorial placeholder text as an anonymity/content edit. Preserve header relationship mapping and first/odd/even behavior.

`footer1.xml` and `footer2.xml` have real PAGE complex fields; preserve field instructions and 9ptTNR run properties. The second blank footer paragraph is intentional. Set `w:updateFields=true` in settings if Word refresh unavailable; do not overwrite cached fields with guessed page counts. If consistent visible numbering on page1 is chosen to follow guide literally, it requires a recorded deviation and an added first-footer relationship; preserve current layout by default.

No text boxes, comments, footnotes, endnotes or content controls require filling. Body contains an example math equation; replace with actual methods equation only if relevant, retaining editable Word equation form, or remove p51/p53/p55 instructional example entirely. The equation variable definitions must not leak into the final IDS manuscript.

## Editable slot map and content flow

1. p1 title; p3–16 author/editor fields (blind removal allowed as above); p17–23 abstract/keywords/rules.
2. p25–36 Introduction: replace all instructional prose with problem, verified related work, contribution and objectives. Clone body patterns as required.
3. p37–57 Methodology: sampling/provenance, filtering, features, capture/day grouping, seeds/models, source threshold, scores and timing. Remove inapplicable ethics/equipment examples, replace rather than retaining template instructional text.
4. p58–78 Results and Discussion: insert genuine five-seed results, threshold-vs-ranking evidence, conflict/day sensitivities and six-feature cost; clone table/figure/source text patterns for necessary exhibits. Table4/Table7 keep blocks are explicit user requirements.
5. p79–84 conclusion; p85–90 acknowledgements. No invented funding or human review claim. A nonidentifying AI-assistance description can occupy acknowledgement content, subject to truthful author review.
6. p91–116 references: replace guidance/examples with only verified works cited. Remove reference-type labels, absent examples and all instructional prose.
7. p117–122 helper advice/reminder: remove from final manuscript, including otherwise trailing blank paragraphs.

All visible source text is a placeholder or instructional slot, except section-role labels which are retained/updated and the journal design patterns. The source need not retain its five-page count; target manuscript ≤30 pages. No fixed word capacity beyond abstract250/keywords5. Shorten prose or add cloned patterns rather than silently changing geometry or typography.

## Package preservation and permitted changes

The exact package inventory is `template-package-inventory.json`; hashes there are the baseline. Preserve byte-for-byte all unedited parts, particularly `word/styles.xml`, `word/numbering.xml`, `word/theme/theme1.xml`, `word/fontTable.xml`, its relationships, all four `word/fonts/Bodoni-*.ttf`, `docProps/custom.xml`, `_rels/.rels` and `word/media/image4.png` (unless separately proven unused; no need to delete). There are no customXml data parts or comments. The docProps custom part is not author content; do not strip it casually.

Editable parts: `word/document.xml` for scoped content/pattern cloning; `word/header*.xml` for anonymous text only; `word/footer*.xml` only if updating field caches, with fields and layout retained; `word/settings.xml` only updateFields; `word/_rels/document.xml.rels` to remove author mailto/add actual figures and reference links while preserving unchanged relationships; `[Content_Types].xml` only for genuinely new media/parts. New core metadata may be added without author identity, but no existing core/app part exists. Added figure parts are permitted. Do not let python-docx rewrite opaque unchanged parts: use a package patch or transplant only specifically edited XML parts into an untouched ZIP copy and compare preserve-only hashes.

## Fidelity gates

- Verify retained DOCX SHA before and after; never save over it.
- Compare all preserve-only part hashes, relationship targets and geometry; one section, same margins/headers/footers unless documented explicit user requirement.
- All placeholder teaching text, example names/email, false publication dates and example references gone; no author identity in blind body/header/metadata.
- Actual role fonts/spaces match this template, including italic spans, source blank paragraph rhythm and table rules. Parent may choose standing-guide typography only as a documented exception; do not describe altered layout as exact template reproduction.
- Render final DOCX through a working Word renderer and inspect **every** page for clipping, overlap, font substitution, anchored-rule movement, figure legibility, table wrapping and PAGE fields. The report's separate PDF render cannot establish DOCX pagination. Reference-PDF comparison is available even though the bundled Word renderer is missing.
- Tables4 and7 each wholly on one page with caption and sufficient notes; no orphan headings; title/abstract/keywords present; ≤30 pages and ≤250-word abstract.
- If Word field refresh unavailable, settings updateFields=true and disclose deferred refresh. No claim of final visual DOCX verification until a render exists.

Runtime used for read-only audits: `C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1210-742-0_26.1210.742.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe`. Skill helper root: `C:/Users/nayak/.codex/plugins/cache/openai-primary-runtime/documents/26.1210.11222/skills/documents`. Both are available; no bundled Windows LibreOffice executable was found.
