# Changelog

All notable changes to this project will be documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
This project uses [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Changed
- **Enrichments we didn't finish are kept for the re-run.** When the API reports
  `retry_same_input`, `run.py enrich` puts the account in the rerun file and says to send the
  same domain again, instead of suggesting the domain is out of date. Accounts still running at
  the end of a run read "submitted, result not collected yet"; re-running checks on them for free.
  A run stops after 5 in a row that we didn't finish, so it doesn't keep using calls.
- **`enrich_bulk()` returns a `pending` list.** Requests still running, or whose result couldn't be
  read, moved there from `failed` (or from an exception), with their `request_id`. Each `failed`
  entry carries `retry_same_input` and the API's own message. `submit_bulk()` raises `SubmitUnknown`
  when it gets no clear reply, because the batch may already have counted.
- **Salesforce tags: top tags in the Text field, the full list in a new Long Text field.**
  `Grizz_Company_Tags__c` (Text 255) now gets the company's top tags, ending
  ", +N more" when some are left out (`company_tags_short`). The new
  `Grizz_Company_Tags_Full__c` ("Grizz Company Tags (Full)") holds the full list. Re-run
  `python run.py setup --crm salesforce` to create it, then map both as in
  `config.example.yaml`: `company_tags: Grizz_Company_Tags_Full__c`,
  `company_tags_short: Grizz_Company_Tags__c`, and `long_text_fields:
  [Grizz_Company_Tags_Full__c]`. A Salesforce run warns until you do. Salesforce can't filter
  on Long Text fields, so filter on Grizz Company Tags. HubSpot and Attio keep one tags field
  with the full list.
- **lookup: `match_via` value `fuzzy` is now `company_name`** (matched on company
  name and location). Enrichment failures report a plain retry message.
- **Clearer result labels.** Accounts without a usable company record are reported as
  `thin data` (outcome `thin_data`, previously `no_data` / `no match`), with the step
  that re-compiles them; companies outside your plan read "not in your current plan".
- **HubSpot and Salesforce contact sync is now client-side.** `people sync --crm
  hubspot|salesforce` writes from this machine with your own credentials, the same
  model as companies and Attio. Your CRM credentials are never sent to Grizz. The
  CLI reads each account's existing contacts, gets a write plan from Grizz
  (`prepare-writes`), and writes only what the plan says: Grizz fields on existing
  contacts, plus native name/email/phone/title on new ones, linked to the account.
  Created contacts are paired to their inputs by Grizz person id, never by
  position. Contacts whose company isn't in the CRM yet are skipped
  (`no_parent_match`), never created unlinked. Older CLI versions get a "retired"
  error from the old contact endpoint: `git pull` to upgrade.
- **`enrich` is gentler on the API.** Default concurrency is 4, and the run stops
  at the first server error, timeout or exhausted rate limit; unfinished accounts
  are written to `<input>_rerun.csv` for the re-run.
- **`enrich` re-runs no longer enrich an account twice.** The rerun file is written
  as the run goes (Ctrl-C, a closed terminal or an error still write it; a hard kill
  can leave it incomplete) and records where each account
  got to. Re-running it checks on accounts already submitted and only redoes the
  CRM write for accounts already enriched; neither counts as a new enrichment
  call. Accounts that can't be enriched, or are outside your plan, are left out.
  If an account's CRM domain changed since, it is enriched again (one new call);
  if its earlier request expired, it goes back in the rerun file for the next run.
- **`enrich` never re-sends, within a run, a submit that may have counted.** If a
  submit gets no reply, the run stops and the account goes in the rerun file,
  marked as not confirmed (re-running it may count it again). Status checks still retry through brief network trouble. A gateway
  error pauses every worker for a moment and allows one retry; any other server
  error stops the run at once, as do using up the monthly API call budget and a
  request that hasn't finished within 5 minutes.
- **`enrich` paces bulk runs.** Accounts go in batches of `--batch-size` (100) with
  a `--pause` (120 s) between them, submits are spaced across workers, and
  `--concurrency` is capped at 4 unless `--allow-high-concurrency` is given. A
  request now has 5 minutes to finish, up from 2. Set `GRIZZ_SUBMIT_TIMEOUT` to
  change how long a submit waits for its reply (default 90 s).
- **HubSpot rate limits.** Single-record reads and writes wait out HubSpot's rate
  limit; if your CRM keeps refusing, the run stops instead of enriching accounts
  it can't write.
- **`setup` records itself with Grizz.** After a successful setup, the org's field
  mappings are seeded and marked synced, so the dashboard's setup to-dos close.

### Removed
- The client wrappers for the retired server-side CRM endpoints (get/update/create
  CRM records, tech-gap, persona-gap, write-request polling).

### Fixed
- **`write` / `audience` dropped HQ location and NAICS from enrich payloads.**
  `_grizz_data` read only the lookup/audience keys (`hq_city`, `hq_region`,
  `hq_country`, `naics`), so an enrich result (`city`, `state_province_region`,
  `country`, `naics_code`) pushed through `write --companies` lost those four
  fields before `config.yaml` was applied. Both dialects are now accepted;
  lookup and audience output is unchanged.

### Added
- **Phone detail and email status on contacts; employee count and year
  founded on companies.** `setup` now provisions:
  - Contacts: email status; the best phone's confidence (0-100), connect rate
    and line type; and a mobile and a direct number, each with its own
    confidence and connect rate (`grizz_contact_*` on HubSpot,
    `Grizz_Contact_*__c` on Salesforce). Confidence is only present for
    numbers with confirmed ownership and connect rate only for active US/CA
    mobiles, so blanks are normal.
  - Companies: `grizz_employee_count` / `Grizz_Employee_Count__c` and
    `grizz_year_founded` / `Grizz_Year_Founded__c`.
  - Attio: mapped with their types in `config.example.yaml`.
  HubSpot phone properties are `text`, like `grizz_contact_phone`, because the
  `phonenumber` type rejects non-E.164 values and fails the whole batch.
  Re-running `setup` is safe — existing properties are skipped.
- **The CLI writes them.** Company pushes (`enrich`, `audience`, `write`) carry
  `employee_count` and `year_founded`, and the HubSpot / Salesforce examples
  in `config.example.yaml` now map them. `people discover` adds email, email
  status, the best phone with its scores, and mobile / direct numbers to
  `contacts_review.csv` and `contacts.json` (filled only for contacts you
  already hold); `people sync --crm attio` writes them, refreshing them from
  `--enrich-email` / `--enrich-phone`. HubSpot / Salesforce contact sync runs
  server-side and writes them once `setup` is re-run and field mappings are
  re-seeded. Add the new keys to your own `config.yaml` to turn them on.
- **`company_tags` on company payloads.** Behavioral company tags — a
  comma-separated list such as `"multi-trade, self-performing"` — now come back
  on every company record and sync to the CRM alongside the other `grizz_*`
  fields. `setup` provisions `Grizz_Company_Tags__c` (Salesforce) and
  `grizz_company_tags` (HubSpot); Attio's slug is mapped in
  `config.example.yaml`. As with every field, it only reaches the CRM if your
  `config.yaml` maps it, so an existing config keeps its current behavior until
  you add the line. Also added to the audience CSV.
- **`run.py lookup` — read-only DB lookup over a company list.** The cheap first
  pass over a large CRM backlog: it reports which companies Grizz already knows
  without using your monthly API call budget, so `enrich` is
  only spent on the genuine misses. Reads `.jsonl`, a CSV with a
  `domain`/`gid_company` column, or a plain one-per-line domain list; writes
  per-record results (`--out`) and matched company payloads (`--companies`).
  Deduplicates on the cascade key first, so a large backlog costs one call
  per 5,000 *distinct* companies rather than per row.

  The underlying `lookup_batch` was already reachable in the library, but only
  as an internal step inside `audience` — there was no command that exposed it.
- **`run.py write` — the sink for `lookup`.** Writes lookup hits back to the CRM
  records they came from, keyed by the `crm_record_id` each input row carried.
  `lookup` had no consumer: it printed a table and dropped two files that no
  command in the package could read, so the free matches it found could only be
  pushed by re-matching them fuzzily (`audience --gids`) or re-enriching them,
  one call from your monthly API call budget each (`enrich`). `write` is update-only — every row is a record that
  already exists, so it cannot create a duplicate — writes only `grizz_*` fields,
  and doesn't use your monthly API call budget. `--companies` is optional; without it the payloads are
  re-fetched from the same read-only endpoint `lookup` used. Matched rows with no
  `crm_record_id`, and rows with no company payload, are reported and skipped.

### Fixed
- **The CLI now stamps `last_sync` on company records.** `setup` has created the
  field since 2026-05-24 (`grizz_last_sync` / `Grizz_Last_Sync__c`), but no CLI
  write path ever filled it on Salesforce or HubSpot — neither adapter contained
  any timestamp code, and the company `field_mapping` had no key for it. So every
  record loaded through `enrich` or `audience` read as never-synced no matter how
  recently it landed, and any freshness view built on the field (never synced /
  stale / fresh) was wrong for CLI-loaded records. `enrich`, `audience` and
  `write` now all stamp it, once per run so a push reads as a single sync event.
  Config-driven like every other field: it reaches the CRM only if `config.yaml`
  maps `last_sync`, so nothing is written to a workspace that has no such
  attribute. Attio is unchanged by default — `setup --crm attio` does not create
  a last-sync attribute and writing an unknown slug 400s the whole record, so the
  example config leaves it commented out and the adapter's own
  `GRIZZ_STAMP_LAST_SYNC=1` stamp still applies.

  Records the CLI does not write are still not stamped — an `enrich` that finds
  no data does not touch the record, so "Grizz looked and had nothing to add"
  remains indistinguishable from "never synced" on this path.
- **`audience --gids` no longer silently discards a lookup JSONL.** `_read_gids`
  parsed every input with `csv.reader`, so a `lookup --out` file was split on the
  commas *inside* each JSON object: cell 0 came back as `{"record_id": ""`, the
  `gid_company` header probe missed, and the no-header branch then dropped the
  first row as a stray header. Three real matches in, zero companies out, one row
  discarded, exit code 0 — a push that reported nothing wrong and did nothing. It
  now reads JSONL as JSON, and raises on a line it cannot parse or a file with no
  Grizz gids in it instead of guessing. Values that aren't gids are reported, not
  passed downstream to reappear as `returned no data — skipped`.
- **Dirty domains no longer silently miss.** `POST /api/v1/companies/lookup-batch/`
  does not normalize its input, so a stored CRM domain of
  `https://www.example.com/` came back `matched:false` for a company Grizz
  knows. The adapters cleaned domains on the way out of a CRM, but
  `grizz_client._cascade_payload` did not — so CSV- and file-fed callers
  (`_resolve_gids`, and now `lookup`) sent raw values straight through.
  Normalization now happens in `_cascade_payload`, covering every cascade path
  at once. A small but real share of `domain` values in a typical CRM export are
  dirty; cleaning them recovers in-ICP matches that were previously invisible.

  Note for callers: the `input` echoed back by the endpoint now carries the
  **cleaned** domain, so results must be keyed on `clean_domain(...)`, not on
  the caller's raw value. `_resolve_gids` was keying on the raw value and has
  been corrected — it previously could not have matched a dirty domain anyway.

### Changed
- **One canonical `clean_domain`.** Extracted to `grizz_enrichment/domain_utils.py`
  and imported by all three adapters, which each carried a byte-identical private
  `_clean_domain` plus its own `_URL_PREFIXES`. Any caller that needs domain
  normalization should import it from the package rather than re-implement it.
- **`grizz_client.lookup_batch` chunks and retries internally.** Inputs over the
  5,000 server cap are split and concatenated automatically, and transient
  429/5xx go through `_request`'s jittered backoff instead of a bare
  `requests.post`. Callers no longer chunk themselves (`_companies_from_gids`
  and `_resolve_gids` simplified accordingly).

### Fixed
- **A failed bulk lookup no longer silently degrades into "create everything".**
  `run.py audience` caught any `find_accounts_bulk` failure, set the match map to
  `{}`, and carried on — so every company looked unmatched and a live push would
  re-create records that already exist (concurrent pushes reported zero matches against a full
  backlog -- the entire list queued for duplication). The run now
  aborts with a message naming the likely cause (a concurrent push tripping the
  rate limit) instead of proceeding on no match data.
- **HubSpot company search retries 429s.** `HubSpotAdapter._search` had no retry,
  unlike `_post_with_retry` — a single 429 failed the whole bulk lookup. It now
  retries up to 4 times honoring `Retry-After`, and raises if the retries are
  exhausted rather than returning an empty result set.

### Added
- **"Run one push at a time" (README).** Documents that concurrent pushes against
  the same CRM portal are unsafe and must be run strictly sequentially. The match
  step pages HubSpot's Search API with a 250 ms sleep sized for HubSpot's 4 req/s
  limit, which is **per portal, not per process** — so N concurrent runs issue
  ~4 × N req/s and take `429 Too Many Requests`. A failed bulk lookup currently
  degrades silently to an empty match map, so every company falls through to
  "unmatched" and a live push would re-create records that already exist. Four
  concurrent pushes reported `0 matched  the full list unmatched` on portals that already
  held those companies — a dry run caught it before ~the whole list duplicates were
  created. Also documents the dry-run-and-read-the-match-count check, and that
  `--yes` skips the unmatched-creation prompt that is the last guardrail against
  a degraded lookup.
- **Robust Attio contact dedup — reuses the server cascade.** `people sync --crm
  attio` no longer matches on just gid+email. It now runs the SAME dedup logic as
  the HubSpot/Salesforce paths: a global strong-key match (grizz_person_id, email)
  plus an ACCOUNT-SCOPED cascade via the server `people/prepare-writes/` endpoint
  (grizz_person_id → email → linkedin → decomposed fuzzy name — surname-exact +
  generational-suffix-equal + first-name ≥0.85, skipping already-stamped records).
  The client reads each parent company's existing Attio people and passes them in;
  Grizz does the matching (single source of truth, so Attio stays in lock-step
  with the other CRMs). Fuzzy matches below `--fuzzy-threshold` (default 0.9) are
  surfaced for manual review, never silently merged. Matching is scoped to the
  parent company, so people at different companies can't collide on a name.
- **`people sync --crm attio`** — client-side contact sync for Attio, mirroring the
  company `audience` flow instead of the server `/people/create-crm/` endpoint
  (which is HubSpot/Salesforce-only). Reads a `people discover` `contacts.json`,
  maps person fields via the new **`attio_contacts:`** section of `config.yaml`,
  and writes People through the local Attio REST adapter. Because it's the same
  client-side mapping the company path uses, it **collapses city/state/country
  into one object-typed location attribute** (e.g. `grizz_contact_location`) — the
  Attio-native shape — rather than three separate text fields. Matches each
  contact to an existing person by the Grizz person gid then native email
  (updates in place, never duplicates), links it to its parent Company record,
  and — per the Grizz write principle — writes **only** the `grizz_contact_*`
  attributes on an existing contact (`grizz_contact_email`, `grizz_contact_phone`,
  title, seniority, persona, `grizz_contact_job_function`, linkedin, the collapsed
  `grizz_contact_location`, `grizz_person_id`, and the parent company's
  `gid_company` as `grizz_contact_company_gid`). The native name/email/phone and
  the parent-company reference are seeded **only when creating a new person**, so
  Grizz never overwrites a native field on a record it didn't create.
  `--enrich-email`/`--enrich-phone` fetch fresh contact info first; `--dry-run`
  resolves + counts without writing.

### Changed
- **Attio attribute types are config-driven — nothing is hardcoded.** A new
  optional `field_types:` block in the `attio:` / `attio_contacts:` config sections
  declares any slug's Attio type (e.g. `grizz_contact_direct_phone: phone-number`),
  and both `setup` (attribute creation) and the write adapter (E.164 normalization)
  read it. Previously phone fields were gated by a hardcoded slug set, so a renamed
  or custom phone slug landed as plain text and wasn't cleansed — now the config
  controls it, no package edit needed. The built-in phone slugs remain as a
  backward-compatible default, and location stays typed by the dotted-slug syntax.
  (Useful when Attio blocks recreating an archived slug and you must map to a fresh
  name.)
- **`setup --crm attio` is now config-driven.** It reads the slugs you actually map
  in `config.yaml` (`attio:` for Companies, `attio_contacts:` for People) and
  creates exactly those — so it can't duplicate or clobber attributes you already
  built or renamed, and it only ever writes to the ONE object you ask for
  (`--object company` **or** `--object contacts`, never both). Dotted location
  sub-fields provision a single `location`-typed attribute; native attributes
  (`domains`, `name`, `email_addresses`, `phone_numbers`, `company`) are never
  (re)created. No longer needs `GRIZZ_API_KEY` — it no longer fetches the server
  catalog. (Previously it pulled the canonical catalog and provisioned both
  objects together, which created duplicate `grizz_*` fields next to any you'd
  renamed.)

### Changed
- `people sync` enrichment now runs in **chunks** (`--enrich-batch-size`, default
  50) and reports each chunk as complete **only once every contact has settled** —
  never mid-flight. A chunk that doesn't finish inside the poll window is called
  out as `pending`/`failed` (both recoverable) with a "re-run later" note, instead
  of printing "done" and tempting a re-run. (Re-running an already-enriched
  contact no longer re-charges, per the server-side billing-idempotency fix, but
  the CLI no longer invites the re-run in the first place.)

### Added
- `setup --object contacts` — provision the Grizz Contact fields on HubSpot /
  Salesforce Contact records (the company setup is `--object company`, the
  default). Ported from the MCP `setup_crm_contacts` tool with the identical
  property set, so CLI setup and MCP setup produce the same portal — and since
  `create-crm` writes these `grizz_contact_*` properties, they must exist before
  `people sync` (a missing property makes contacts/batch/create 400). Uses the
  same `HUBSPOT_API_KEY` / `SALESFORCE_*` env as the sync, so setup and sync
  always target the same portal. The interactive menu now asks Company vs
  Contact fields.
- `people sync` command — enrich (optional) + push discovered contacts to the
  CRM via the same server-side `/people/create-crm/` endpoint the MCP uses, which
  matches each contact against its parent account's existing CRM contacts
  (gid_person → email → linkedin → name) and UPDATES in place rather than
  duplicating. Takes a `people discover` `contacts.json` (or a CSV/txt of person
  gids), packages the customer CRM key from `.env` into the request-body
  `credentials` (`HUBSPOT_API_KEY` → `hubspot_key`; `SALESFORCE_SESSION_ID` +
  `SALESFORCE_INSTANCE_URL`), batches at 100, polls each write to completion, and
  reports created/updated/no_grizz_match/no_parent_match/parent_linked/errors.
  `--enrich-email`/`--enrich-phone` (off by default) spend credits; `--dry-run`
  resolves + counts without writing.
- `people discover` command — local path for contact (people) discovery over a
  company list, so discovery no longer has to run through MCP/chat (which timed
  out on large batches). Takes a CSV (`record_id` + `gid_company` and/or
  `domain`), keys discovery on each company's Grizz `gid_company` (domain-only
  rows are resolved to one first via a free cascade lookup, which also collapses
  franchise/redirect domains onto the canonical company), batches into people
  audiences (default 50/batch), polls to completion, and pages members back.
  Emits `contacts.json` (each contact joined back to its CRM `record_id`) +
  `checked.json` (a coverage roster of every company checked, found or not) plus
  a review CSV. Resumable (`--resume`) and persists after each batch. Discovery
  is free — email/phone enrichment stays a separate, paid step.
- `grizz_client`: `create_people_audience`, `get_people_audience`, and
  `get_people_audience_members` wrap the `/api/v1/people/audiences/` submit →
  poll → members cycle (pair of the `build_people_audience` MCP tool).

### Fixed
- HubSpot setup: dropped `hasUniqueValue` from the `grizz_company_id` company
  property (and the "Unique" wording in its description). HubSpot enforces
  `hasUniqueValue` at write time, but client CRMs hold duplicate company records
  that legitimately resolve to one Grizz company, so many records share a
  `grizz_company_id`. The unique constraint 409'd every write after the first in
  a duplicate cluster and — because record writes are atomic — that failure also
  blocked the record's other `grizz_*` fields, breaking enrichment of exactly the
  duplicate population we care about. Uniqueness isn't needed for matching.
  (Salesforce uses `externalId` without a `unique` flag and Attio creates every
  attribute `is_unique=False`, so neither is affected.)
- Attio adapter resilience: a read timeout or connection drop on a single write no
  longer fails the whole batch. Writes (and reads) now retry transient failures —
  timeout, connection drop, 429 (honoring Retry-After), and 5xx — with backoff,
  and per-record errors are isolated (one bad record never aborts the rest). The
  write timeout was also raised from 15s to 60s (Attio writes can be slow under
  load).
- Attio adapter now stamps `grizz_last_sync` on every write. It was dropped in the
  headless→adapter conversion, so freshness/coverage counts never moved even though
  the data synced.
- Attio matching is now driven by `gid_company` (the canonical id),
  with a native `domains` fallback for records that don't carry a gid yet — fixing
  both the wrong driving key and the duplicate-creation risk for pre-gid records.
- A 429 `Retry-After` returned as an HTTP-date (Attio's form) no longer crashes
  with a `ValueError` that failed the whole batch — it's parsed as integer-seconds
  OR HTTP-date, and capped.
- A phone value Attio rejects (invalid for its phone-number type) no longer fails
  the whole record — the phone is dropped and the write retried so every other
  field still lands.

### Performance
- Attio writes run concurrently (Attio has no batch-write API), bounded to stay
  under Attio's 25 writes/sec limit, with 429 backoff. Single records are still
  seconds each server-side, so large tier syncs are best run as a background job.

### Changed
- `audience` runs non-interactively when `--yes/-y` is passed or stdout/stdin is
  not a TTY (e.g. an agent/MCP hand-off or CI): unmatched companies are created
  and failed batches retried once without prompting, so a run never blocks waiting
  on a terminal that isn't there.

### Added
- `audience --gids <file>` — push an explicit list of `gid_company` values (one
  per line, or a CSV with a `gid_company` column) instead of a whole audience.
  Resolves the gids to full company data via the free, read-only
  lookup-batch endpoint, then runs the same match → update → create flow. Works
  for every CRM. Intended for handing a filtered selection off from the Grizz MCP
  (discover/refine in the MCP, load the bulk write here, out of model context).
- **Attio support** as a first-class CRM adapter — it works the same way as the
  Salesforce/HubSpot adapters: same `setup` / `enrich` / `audience` commands, the
  same client-side `config.yaml` mapping, the same find-then-update/create flow,
  and it appears in the interactive menu. New `AttioAdapter` in
  `grizz_enrichment/adapters/`, registered in `ADAPTERS`.
- `attio:` section added to `config.example.yaml`, pre-filled with the canonical
  `grizz_*` attribute slugs.
- `ATTIO_API_KEY` added to `.env.example`.

### Notes — Attio's two design-forced differences (handled by the adapter)
- `setup --crm attio` also needs `GRIZZ_API_KEY`: the attribute catalog is fetched
  from Grizz at runtime (not hardcoded) so it stays in lock-step with the Grizz
  schema, and is created over the Attio REST API (its MCP cannot create attributes).
- Dedup/match uses the native `domains` attribute (Attio has no Grizz domain field);
  domain is written to native `domains` on create only. Matching is by
  `grizz_company_id` then `domains`. Phone values are normalized to E.164 (Attio
  rejects records with malformed phone numbers).

---

## [0.5.0] — 2026-05-28

### Added
- `grizz_client.tech_gap(api_key, crm, credentials, ...)` — wraps
  `POST /api/v1/companies/tech-gap/`.  Server-side orchestration returns
  the combined tech-gap list (in_crm + not_in_crm) with per-signal status.
- `grizz_client.create_in_crm(api_key, crm, credentials, records, ...)` —
  wraps `POST /api/v1/companies/create-crm/`.  Universal Step 4 of the
  company-resolution flow: creates new CRM accounts from Grizz data.
- `grizz_client.get_crm(api_key, crm, credentials, filter, ...)` — wraps
  `POST /api/v1/companies/get-crm/`.  Paginated CRM detail rows with
  per-account Grizz status (filter: awaiting / stale / all).
- `grizz_client.update_crm(api_key, crm, credentials, records, ...)` —
  wraps `POST /api/v1/companies/update-crm/`.  Rewrites Grizz_* fields
  on existing CRM accounts.

All four are paired 1:1 with their MCP tools (`get_tech_gap_companies`,
`create_crm_companies`, `get_crm_companies`, `update_crm_companies`) for
parallel naming end-to-end.  The whole company surface is now
server-side orchestrated — the MCP holds no CRM read/write logic.

---

## [0.4.0] — 2026-05-27

### Added
- `grizz_client.lookup_batch(api_key, lookups)` — read-only batch
  cascade lookup against `POST /api/v1/companies/lookup-batch/`.  Up to
  5000 inputs per call, free (doesn't use your monthly API call budget), returns Grizz's structured
  view per record.  Used by upcoming MCP `get_crm_companies` and
  `update_crm_companies` tools to compose per-account status without
  using your monthly API call budget.

### Changed
- **BREAKING — endpoint renames (no redirects).**  All `/api/v1/*` paths
  brought into line with the canonical noun convention in the Grizz API docs.
  Customers calling the API directly must update their URLs:

      /api/v1/enrichment/             → /api/v1/companies/enrich/
      /api/v1/enrichment/bulk/        → /api/v1/companies/enrich-bulk/
      /api/v1/enrichment/budget/      → /api/v1/companies/enrich/budget/
      /api/v1/enrichment/<id>/        → /api/v1/companies/enrich/<id>/
      /api/v1/enrichment/<id>/results/ → /api/v1/companies/enrich/<id>/results/
      /api/v1/admin/crm-coverage-reports/ → /api/v1/admin/crm-coverage/
      /api/v1/admin/crm-mappings/     → /api/v1/admin/crm-field-mappings/

  Old paths return 404.  See the Grizz API docs (Tool ↔ Endpoint Mapping)
  for the full table.

---

## [0.3.0] — 2026-05-27

### Added
- `grizz_client.enrich()` accepts the full canonical cascade input
  (`gid_company`, `grizz_id`, `domain`, `company_name`, `hq_city`,
  `hq_state`, `hq_country`, `hq_phone`).  `domain` may still be passed
  positionally.
- `grizz_client.submit_bulk()` and `grizz_client.enrich_bulk()` —
  submit up to 200 companies in one round-trip via
  `POST /api/v1/enrichment/bulk/`.  Soft-caps to the org monthly API call budget.
- `grizz_client.get_budget()` — wraps `GET /api/v1/enrichment/budget/`.
- Each entry in `enrich_bulk()`'s `matched` / `no_match` / `low_conf` /
  `failed` lists now carries the original `input` dict so callers can
  correlate results to inputs.

### Changed
- **BREAKING — MCP `field_mapping` canonical key rename**: the legacy
  key `grizz_id` (mapping to the `Grizz_Company_ID__c` /
  `grizz_company_id` CRM column) has been hard-cut renamed to
  `gid_company`.  Customers using the
  `x-salesforce-field-mapping` / `x-hubspot-field-mapping` headers to
  override field mappings must update their override JSON to use
  `gid_company`.  The CRM column itself is unchanged.

---

## [0.2.0] — 2026-04-16

### Added
- HubSpot adapter — full support for enriching Company records via the HubSpot API
- `setup --crm hubspot` command to create all Grizz custom properties on HubSpot Company records
- `audience` and `enrich` commands now support `--crm hubspot`
- `revenue_range` and `grizz_activity` fields added to Salesforce setup and config
- Interactive menu now asks for CRM selection on all actions (including setup)
- `HUBSPOT_API_KEY` added to `.env.example`
- `hubspot.config.yml` added to `.gitignore`

### Changed
- Interactive menu renamed "Set up Salesforce fields" → "Set up CRM fields"
- `config.example.yaml` HubSpot section uncommented and completed with all property names
- README updated with step-by-step credential instructions for both Salesforce and HubSpot

---

## [0.1.0] — 2026-03-24

### Added
- Initial release
- `enrich` command: enrich Salesforce Account records from a CSV of Account IDs
- Interactive menu via `python run.py` (no arguments)
- Dry-run mode (`--dry-run`) to preview changes before writing to CRM
- YAML-based field mapping config (`config.yaml`)
- Salesforce adapter using `simple-salesforce`
- Grizz Enrichment API client with automatic polling
- HubSpot adapter stub (coming soon)
