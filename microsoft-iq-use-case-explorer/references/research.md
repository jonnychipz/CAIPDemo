# Researching the company: public sources only

Microsoft internal (field-facing). Read this in full before step 2 of the workflow. The explorer is only as good as its
research: every priority, focus area and resonance cites a public source with its title, URL and retrieval date.

## 1. What to find

| Find | Where it usually is | Goes into |
|---|---|---|
| What the company does, how it is organized (segments, businesses, regions) | Annual report or annual filing (for example the 10-K, Item 1), investor overview | `company.summary`, `company.industry`, `company.hq` |
| Strategy and priorities | Annual report letter, strategy or "our approach" pages, investor day, latest earnings release | `company.priorities` |
| Recent news: launches, approvals, acquisitions, separations, partnerships, incidents | The newsroom and press releases, regulator announcements | Priorities, focus areas, `resonance` |
| Departments and their focus areas | Careers pages (job families and role descriptions show the org structure and what each function is working on), early-career programs, annual report sections, sustainability report | `departments[]`, `focusAreas` |
| Regulated activity | Regulator databases and announcements (for example FDA, EMA, SEC, FCA, energy or public-sector regulators) | Quality, regulatory and compliance rooms |
| Brand | The public home page | `brand` (through `brand_kit.py`, section 5) |

## 2. How to search

- Use web search and fetch, or Web IQ grounding where the host offers it. Search in plain language, one topic at a
  time ("<company> annual report 2025 strategy priorities", "<company> careers job areas", "<company> newsroom
  <current year>", "<company> sustainability plan goals", "<company> <product> FDA approval").
- Prefer primary sources: the company's own annual report and filings, investor releases, newsroom, careers and
  sustainability pages, and regulator pages. Use reputable trade or financial press only to add context a primary source
  does not give, and say so in the title ("… (Zacks, 24 June 2026)").
- Open what you cite. A search snippet is a pointer: cite the page it came from, with the title as the page shows it.
- Check dates. Prefer the latest annual report and the last two quarters of news; a stale strategy is worse than none.
- Ten to twenty-five sources are typical. Two or three per department are enough when they are the right ones.

## 3. Find the departments and their focus areas

1. Start from the starter taxonomy (section 6, and `assets/departments.json`): the cross-industry core rooms plus the
   industry rooms that match the company.
2. Keep only the rooms the research supports, and rename them in the company's own words ("Customer and Technical
   Support", "Quality and Regulatory", "Legal, Ethics and Compliance"). Merge rooms that the company runs as one.
3. Careers pages are the best map of the org structure: job families (Sales, Manufacturing, Quality, IT, Finance), role
   titles ("Territory Manager", "Field Service Engineer") and what each role describes as its work. Cite them for focus
   areas and for persona roles.
4. Tie each focus area to something public and current: a priority in the annual report, a launch, an approval, a
   program, a sustainability goal, a regulator action.
5. Spread 4 to 12 rooms over two to four floors: Customer-facing, Operations and Corporate are the usual three.

## 4. Cite every claim

- Each source in `research.sources` has an `id` you cite, the `title` as published, the `url`, the `retrieved` date
  (the day you read it, `YYYY-MM-DD`) and its `kind`.
- Cite by id in every `priorities[].sources`, `focusAreas[].sources` and `resonance.sources`; add `value.sources` or
  `positioning.sources` only when that text carries a number.
- Paraphrase; quote at most a short phrase. Facts with numbers ("about 16,000 employees", "30% from a 2018 baseline")
  stay in cited fields.
- If you cannot find a public source for something, leave it out. Never fill a gap with a guess.

**Never**

- Invented facts, figures or quotes, or internal data of any kind: no Work IQ reads, no MSX or other Microsoft sales
  data, no account notes, no tenant content. This skill is public research only. (The internal build can show where the
  seller's own account brief shows activity, as a marker and a count, from a file the seller passes; see SKILL.md.)
- Named employees, except public executives named in public sources, and only where it matters. Personas are roles.
- Customer-confidential information, even if you know it from elsewhere: no non-public deals, plans, figures or
  incidents, and nothing that implies a relationship that is not public.
- Sources behind a login or paywall you did not read, forums, or AI-generated summaries as sources.
- Speculation about the company's plans beyond what it has said publicly. For sensitive public events (recalls,
  litigation, layoffs, separations), state the public fact neutrally and position on readiness, never on blame.

## 5. The brand step

`assets/brand_kit.py` is copied byte for byte from `shared/brand_kit.py` in the Microsoft IQ Experience Builder
repository (30 November 2026). It reads the company's public home page and a few of its stylesheets, and the
Wikipedia infobox logo when `--name` is given and the site has no usable logo. It makes only plain GET requests to public
pages.

```
python -X utf8 assets/brand_kit.py --url https://www.<company>.com --name "<Company name>" --out <folder>/brand
```

It prints and writes `<folder>/brand/brand.json` (`palette` with `primary`, `primaryDark`, `accent` and their
white-text contrast, `brandArg`, `logo` path, `logoSource`, color `candidates` and `notes`) and saves the logo (SVG,
PNG, JPEG or WebP; SVG is sanitized). Review it: the palette must look like the brand. Then build with
`--brand-kit <folder>/brand`, or pass `--brand "#primary,#primaryDark,#accent"` and `--logo <file>` yourself. No logo
found means the header shows a monogram. Use only the company's own public logo; for external use, ask the company's
brand team for an approved file.

## 6. Starter taxonomy

A start, not an answer (the same list is in `assets/departments.json`, with focus cues, plugin ideas and typical IQs).

**Cross-industry core rooms:** Finance; Human Resources; Sales; Marketing; Customer Service; Operations and Supply Chain;
Procurement; IT; Legal and Compliance; R&D and Product.

**Industry rooms:**

| Industry | Rooms |
|---|---|
| Health (providers, payers, life sciences, medical technology) | Clinical Operations; Care Management; Claims or Revenue Cycle |
| Manufacturing | Plant Operations; Quality; Field Service |
| Retail and consumer goods | Merchandising; Store Operations |
| Financial services | Risk; Underwriting; Advisory |
| Energy and utilities | Asset Operations; Health, Safety and Environment |
| Public sector | Case Management; Citizen Services |

## 7. Research checklist

- [ ] The latest annual report or filing, the latest earnings or investor release, the newsroom for the last two
      quarters, careers pages for the org structure, and the sustainability or strategy page
- [ ] 4 to 12 rooms, each with 2 to 6 cited focus areas, in the company's own words
- [ ] Every source opened, titled as published, dated with the day you read it
- [ ] No internal data, no named employees beyond public executives, nothing confidential
- [ ] The brand kit reviewed (or the defaults kept, and said so)
