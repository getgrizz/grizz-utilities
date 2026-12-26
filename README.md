# Grizz CRM Enrichment Tool

Enrich your CRM account records with Grizz construction company data — firmographics, NAICS codes, addresses, and more.

**Supported CRMs:** Salesforce, HubSpot, Attio
**Coming soon:** Pipedrive, Zoho

All three CRMs work the same way — same `setup`, `enrich`, and `audience`
commands, same `config.yaml` mapping. Attio has only a couple of small,
design-forced differences (its `setup` also needs your Grizz key, and it
deduplicates on the native `domains` attribute); see [Attio](#attio) for the
specifics.

---

## How it works

**Enrich existing accounts**

1. You provide a CSV of CRM account IDs
2. The tool fetches each account's domain from your CRM
3. The domain is submitted to the [Grizz Enrichment API](https://getgrizz.com/docs/enrichment-api/)
4. Results are mapped to your CRM fields and written back automatically

**Audience builder → CRM**

1. You provide a Grizz audience ID (or a prompt to create one)
2. The tool fetches all companies in the audience and saves them to `csv_out/Audience <id>.csv`
3. Each company is matched to an existing CRM account by Grizz company ID or domain
4. Unmatched companies can be created as new Account records in bulk

---

## Prerequisites

- Python 3.9 or higher
- A [Grizz API key](https://getgrizz.com/dashboard)
- Credentials for your CRM (see [Salesforce](#salesforce-api-credentials) or [HubSpot](#hubspot-api-credentials) below)

---

## Setup

**1. Install Python**

If you're not sure whether Python is installed, open a terminal and run:

```bash
python3 --version
```

If you see a version number (e.g. `Python 3.11.4`), you're good — skip to step 2.

If not:

- **Mac:** Download and run the installer from [python.org/downloads](https://www.python.org/downloads/). After installing, close and reopen your terminal.
- **Windows:** Download and run the installer from [python.org/downloads](https://www.python.org/downloads/). On the first screen of the installer, **check the box that says "Add Python to PATH"** before clicking Install.

Any version 3.9 or higher will work.

**2. Clone the repo**

```bash
git clone https://github.com/getgrizz/grizz-utilities.git
cd grizz-utilities
```

**3. Create and activate a virtual environment**

A virtual environment keeps this tool's dependencies isolated from the rest of your system. You only need to do this once.

On Mac or Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

You'll see `(.venv)` appear at the start of your terminal prompt when it's active. You'll need to run the activate command each time you open a new terminal window before using the tool.

**4. Install dependencies**

```bash
pip install -r requirements.txt
```

**5. Configure credentials**

```bash
cp .env.example .env
```

Open `.env` and fill in your Grizz API key and the credentials for your CRM. See [Salesforce API credentials](#salesforce-api-credentials) or [HubSpot API credentials](#hubspot-api-credentials) below for step-by-step instructions.

**6. Configure field mappings**

```bash
cp config.example.yaml config.yaml
```

Open `config.yaml` and map Grizz fields to your CRM's field names. The file contains sections for each supported CRM — fill in only the section for your CRM. See [Field Reference](#field-reference) below.

---

## Usage

### Interactive (recommended for first-time use)

```bash
python run.py
```

You'll be guided through CRM selection, file input, and options.

### Headless (for scripting and automation)

**Create Grizz custom fields in your CRM:**

```bash
# Salesforce
python run.py setup --crm salesforce

# HubSpot
python run.py setup --crm hubspot
```

This creates all recommended Grizz custom fields/properties on your Account (Salesforce) or Company (HubSpot) object. Safe to run multiple times — existing fields are skipped.

**Enrich accounts from a CSV:**

```bash
python run.py enrich --crm salesforce --input accounts.csv
python run.py enrich --crm hubspot --input companies.csv
```

| Flag | Description |
|---|---|
| `--crm` | CRM to use: `salesforce`, `hubspot`, or `attio` |
| `--input` | Path to CSV file with an `Id` or `Account ID` column |
| `--config` | Path to config file (default: `config.yaml`) |
| `--dry-run` | Preview changes without writing to the CRM |
| `--concurrency` | Parallel workers (default and maximum 4; `--allow-high-concurrency` to go higher) |
| `--batch-size` / `--pause` | Accounts per batch (default 100) and seconds between batches (default 120; `0` for none) |

If the run stops early (a server error, your monthly API call budget used up, Ctrl-C), the accounts still to do are in `<input>_rerun.csv`, written as the run goes. Re-run with `--input <input>_rerun.csv`: accounts already submitted are checked on and written to the CRM, not enriched again (an account whose enrichment failed on our side is enriched again and uses a new call, and so is one whose CRM domain changed; one still running is only checked on, for free; one whose earlier request expired goes back in the rerun file; one whose last submit got no reply is sent again and may count a second time). A dry run writes `<input>_rerun.dry-run.csv` instead, so it never replaces a real rerun file.

**Export a Grizz company list to CSV (no CRM needed):**

```bash
python run.py export --audience-id <uuid>
python run.py export --prompt "Mid-market US roofing contractors"
python run.py export --gids selection.csv
```

Writes `csv_out/Audience <id>.csv` (`csv_out/Audience gid-selection.csv` for `--gids`). Needs only `GRIZZ_API_KEY` in `.env`; no CRM key or `config.yaml`.

**Push a Grizz company list to CRM:**

```bash
# Use an existing audience
python run.py audience --crm salesforce --audience-id <uuid>

# Or create a new audience from a prompt
python run.py audience --crm hubspot --prompt "Mid-market US roofing contractors"

# Or load an explicit list of companies (e.g. a filtered selection from the Grizz MCP)
python run.py audience --crm attio --gids selection.csv
```

Provide exactly one source: `--audience-id`, `--prompt`, or `--gids`.

| Flag | Description |
|---|---|
| `--audience-id` | ID of an existing Grizz audience (loads the whole audience) |
| `--prompt` | Natural language prompt to create a new audience |
| `--gids` | File of `gid_company` values — one per line, a CSV with a `gid_company` column, or the JSONL `lookup --out` writes — to load exactly that set |
| `--crm` | CRM to use: `salesforce`, `hubspot`, or `attio` |
| `--config` | Path to config file (default: `config.yaml`) |
| `--batch-size` | Records per API call when creating accounts (default: `200`, max: `200`) |
| `--dry-run` | Preview changes without writing to the CRM |

The command saves a full copy of the resolved companies to `csv_out/` before touching your CRM. If any companies cannot be matched to an existing account by Grizz company ID or domain, you will be prompted before any new records are created.

**Filtered hand-off from the Grizz MCP.** Build and refine a company list in the
Grizz MCP (e.g. "biggest 50 in New Jersey"), export the selected `gid_company`
values to a CSV, and load exactly that set with `--gids`. Grizz resolves the gids
to full company data (free: doesn't use your monthly API call budget), then runs the normal match → update →
create flow — so discovery/refinement stays in the MCP and the bulk write runs
here, out of any model context.

**Load an existing CRM backlog — `lookup` then `write`:**

```bash
# 1. Which of these does Grizz already know?  Read-only and free.
python run.py lookup --input backlog.jsonl --out hits.jsonl --companies payloads.json

# 2. Write those hits back onto the same CRM records, keyed by record id.
python run.py write --crm hubspot --results hits.jsonl --companies payloads.json --dry-run
python run.py write --crm hubspot --results hits.jsonl --companies payloads.json
```

`lookup --input` takes a `.jsonl` of `{"domain": ..., "crm_record_id": ...}` rows, a
CSV with a `domain`/`gid_company` column, or a plain one-per-line domain list. Give
each row its `crm_record_id` and that id round-trips into `--out`, so `write` can
update **exactly** the record you looked up.

| Flag (`write`) | Description |
|---|---|
| `--results` | The per-record JSONL `lookup --out` wrote (required) |
| `--companies` | The payloads `lookup --companies` wrote. Omit it and they are re-fetched from Grizz (read-only, free) |
| `--crm` | CRM to write to: `salesforce`, `hubspot`, or `attio` |
| `--config` | Path to config file (default: `config.yaml`) |
| `--batch-size` | Records per CRM batch write (default: `200`, max: `200`) |
| `--dry-run` | Preview without writing to the CRM |

`write` is **update-only**: every row is a record that already exists in your CRM, so
this path cannot create a duplicate, and it only writes `grizz_*` fields — native
fields are never touched. Matched rows with no `crm_record_id`, and rows with no
company payload, are reported and skipped rather than guessed at.

Use `write` rather than `audience --gids` whenever the list came from `lookup`:
`--gids` re-matches by domain search, which can miss a record your CRM stores as
`www.foo.com` when Grizz holds `foo.com`. Writing by record id cannot miss.

### Run one push at a time

> **Never run two pushes against the same CRM portal concurrently.** Not two
> `audience` runs, not `audience` alongside `people sync`, not one terminal tab
> per batch. Split a large job into batches if you like — but run the batches
> **strictly sequentially**.

Every push starts by matching your list against records already in the CRM, and
that match step is read-heavy: the HubSpot adapter pages the Search API in
batches of 50 with a 250 ms sleep between calls, sized to sit just under
HubSpot's Search API limit of 4 requests/second **per portal**. That limit is
per portal, not per process — so N concurrent runs issue roughly 4 × N req/s and
all of them start getting `429 Too Many Requests`.

A failed bulk lookup currently degrades silently: the run prints
`Bulk lookup failed: 429 Client Error: Too Many Requests`, treats the match map
as empty, and every company falls through to "unmatched". The push then looks
like a clean first-time load when it is in fact about to re-create records that
already exist.

This is not hypothetical. Four concurrent pushes produced:

```
Bulk lookup failed: 429 Client Error: Too Many Requests
  0 matched  the full list unmatched
```

on portals where nearly all of those companies already existed. A dry run caught
it; a real run would have created roughly the whole list duplicate companies.

Sequentially, in one shell — each batch waits for the last to exit:

```bash
python run.py audience --crm hubspot --gids g1.csv && \
python run.py audience --crm hubspot --gids g2.csv && \
python run.py audience --crm hubspot --gids g3.csv
```

**Always dry-run first and read the match count.** `0 matched` — or any matched
count far below what you expect for a portal that already holds these
records — means the lookup degraded, not that the records are missing. Abort,
wait for the rate limit to clear, and re-run that batch on its own before doing
a live push.

Note that `--yes` / `-y` (also auto-enabled when stdin is not a TTY, e.g. in CI
or an agent hand-off) creates unmatched companies without prompting — that
prompt is the last guardrail that would catch a degraded lookup. Only reach for
`--yes` on a batch whose dry run already reported a sane match count.

The same rule applies to Salesforce and Attio. The 429 above came from HubSpot's
Search API, but every adapter shares one API quota per portal/workspace, and
concurrent writes to the same object contend regardless of CRM.

### CSV format

The `enrich` command requires a CSV with one column named `Id` or `Account ID` containing CRM record IDs:

```
Id
0011a00000XyzAbcAAE
0011a00000XyzDefAAE
```

Additional columns are ignored.

Audience results are saved automatically to `csv_out/Audience <id>.csv` with company name, domain, location, firmographics, and tech stack columns.

---

## Field Reference

These Grizz fields are available for mapping in `config.yaml`:

| Grizz Field | Description |
|---|---|
| `grizz_id` | Grizz internal company ID |
| `gid_company` | Grizz canonical company ID (the stable driving key) |
| `grizz_url` | Link to the company's profile on getgrizz.com |
| `company_name` | Official company name |
| `domain` | Company domain |
| `linkedin_url` | LinkedIn company page URL |
| `company_description` | AI-generated company description (≤1000 characters) |
| `phone` | Primary phone number |
| `email` | Primary email address |
| `city` | City |
| `state_province_region` | State or province |
| `country` | Country |
| `employee_range` | Employee count range, e.g. `"50-200"` |
| `revenue_range` | Revenue range, e.g. `"$1M-$10M"` |
| `naics_code` | NAICS industry code (e.g. `236115`) |
| `grizz_activity` | Grizz construction activity classification |
| `company_tags` | The company's Grizz tags, comma-separated. Written even when empty, so tags Grizz no longer reports are cleared (config `write_empty`) |
| `company_tags_short` | The top tags, at most 255 characters, ending "+N more" when there are more; for 255-character CRM fields. Written even when empty, like `company_tags` |
| `grizz_construction` | `true` if Grizz has confirmed this is a construction company |
| `erp_tech_stack` | ERP software detected in use (e.g. `"Viewpoint Vista"`); `null` if none detected |
| `erp_match_type` | How the ERP signal was identified |
| `erp_keyword_usage` | Keyword evidence for the ERP signal |
| `ats_tech_stack` | ATS/HR software detected in use; `null` if none detected |
| `ats_match_type` | How the ATS signal was identified |
| `ats_keyword_usage` | Keyword evidence for the ATS signal |
| `other_tech_signals` | Comma-separated list of other detected software |

---

## Salesforce API credentials

The integration connects with your **username, password, and security token**. Here's how to get each:

**Security token**

1. Log into Salesforce
2. Click your profile picture (top right) → *Settings*
3. In the left sidebar go to *My Personal Information → Reset My Security Token*
4. Click **Reset Security Token** — Salesforce will email it to you
5. Add it to your `.env` as `SALESFORCE_SECURITY_TOKEN`

**Other required values**

| `.env` key | Where to find it |
|---|---|
| `SALESFORCE_USERNAME` | Your Salesforce login email |
| `SALESFORCE_PASSWORD` | Your Salesforce password |
| `SALESFORCE_DOMAIN` | Use `login` for production, `test` for sandbox |

**Other notes**

- SOAP API login must be enabled in your org: *Setup → User Interface → Enable SOAP API login*. This is off by default in Developer Edition orgs created after Spring '23.
- Run `python run.py setup --crm salesforce` once to create all Grizz custom fields on the Account object.

**Adding Grizz fields to your Lightning record page:**

The setup command adds fields to the classic page layout. If your org uses Lightning record pages (most do), add the fields manually once:

1. Go to *Setup → Object Manager → Account → Lightning Record Pages*
2. Click **Edit** on your Account record page
3. Add a new section and drag the `Grizz_*` fields into it
4. Save and activate

---

## HubSpot API credentials

The integration uses a **Legacy App access token**. Here's how to create one:

1. Log into your HubSpot developer account at [developers.hubspot.com](https://developers.hubspot.com)
2. Go to *Developer Settings → Legacy Apps*
3. Click **Create a new app**
4. Give it a name (e.g. "Grizz Enrichment")
5. Assign the following scopes:
   - `crm.objects.companies.read`
   - `crm.objects.companies.write`
   - `crm.schemas.companies.read`
   - `crm.schemas.companies.write`
   - `crm.objects.contacts.read`, `crm.objects.contacts.write`,
     `crm.schemas.contacts.read`, `crm.schemas.contacts.write` (for contact sync)
6. Save the app
7. Copy the **Access token** from the app detail page
8. Add it to your `.env` as `HUBSPOT_API_KEY`

**Other notes**

- Run `python run.py setup --crm hubspot` once to create the Grizz property group and all custom properties on Company records.
- Properties are created in a **Grizz** group but won't appear on Company records automatically. To add them to the record view:
  1. Open any Company record in HubSpot
  2. Scroll to the bottom of the properties panel and click *Manage properties*
  3. Search for "Grizz" and add the fields you want
  4. On Enterprise, set a default layout for all users at: *Settings → Data Management → Record Customization*

---

## Contacts (HubSpot / Salesforce)

Contacts sync client-side, like companies: your credentials stay in `.env` on
this machine and are never sent to Grizz. Grizz returns a write plan; the CLI
writes it.

```bash
python run.py setup --crm hubspot --object contacts      # once: the grizz_contact_* properties
python run.py people discover --input companies.csv --out-dir people_out
python run.py people sync --crm hubspot --contacts people_out/contacts.json --dry-run
python run.py people sync --crm hubspot --contacts people_out/contacts.json --enrich-email
```

Each contact is matched against its account's existing contacts (Grizz person id
→ email → LinkedIn → name). Matches are updated with Grizz fields only. New
contacts are created with their name, email, phone and title, and linked to the
account. A contact whose company isn't in your CRM yet is skipped and counted as
`no_parent_match`: sync the companies first (`run.py audience` or `run.py write`),
then re-run. A contact that already carries its Grizz person id anywhere in the CRM
is updated, not created again. Fuzzy name matches below `--fuzzy-threshold` are listed for review, never
merged. In HubSpot, a contact whose email already exists anywhere in the portal is
updated rather than duplicated, unless that contact already belongs to a different
Grizz person, in which case it is listed for review. A CRM contact that two Grizz
people match is never written; both are listed for review.

## Attio

Attio uses the **same `setup` / `enrich` / `audience` flow** as Salesforce and
HubSpot — same `config.yaml` mapping, same matching (by Grizz company ID, then
domain), same create/update behavior. There are only two design-forced
differences, and the tool handles both for you:

- **`setup --crm attio` is config-driven.** It reads the slugs you map in
  `config.yaml` and creates only those, so it never duplicates or clobbers
  attributes you already built or renamed — and `--object company` / `--object
  contacts` each provision just that one object. (No `GRIZZ_API_KEY` needed for
  setup.)
- **Dedup is on the native `domains` attribute.** Attio has no Grizz domain field;
  the company's domain is written to native `domains` only when creating a record.
- **Location is one object-typed attribute.** Attio holds city + region + country
  in a single location attribute, so `config.yaml` maps them as dotted sub-fields
  (`grizz_location.locality` / `.region` / `.country_code`) that the tool
  collapses into one value on write (country normalized to ISO alpha-2).

**Credentials** — add both to your `.env`:

| `.env` key | Where to find it |
|---|---|
| `GRIZZ_API_KEY` | [getgrizz.com/dashboard](https://getgrizz.com/dashboard) |
| `ATTIO_API_KEY` | Attio → *Workspace settings → Developers → API keys → Create*. Grant read/write on **Objects → Companies** (records + attributes). |

**1. Create the Grizz attributes** (once per workspace — idempotent, skips any that
already exist):

```bash
python run.py setup --crm attio
python run.py setup --crm attio --dry-run   # preview what would be created
```

The Attio API (not its MCP) is the only way to create custom attributes, so this
step runs over REST.

**2. Enrich existing Attio companies from a CSV**, or **push a Grizz audience** —
exactly like the other CRMs:

```bash
python run.py enrich   --crm attio --input company_record_ids.csv
python run.py audience --crm attio --audience-id <uuid>
python run.py audience --crm attio --prompt "Mid-market US roofing contractors"
```

The `audience` flow matches each company to an existing Attio record (by
`grizz_company_id`, then `domains`), updates the matches, and offers to create the
rest as new companies. The `attio:` section of `config.yaml` is pre-filled with the
canonical `grizz_*` slugs — **edit it to match whatever you named your attributes**
(setup and sync both read these slugs, so if you built `grizz_hq_phone` rather than
`grizz_phone`, point the mapping there and setup will see it already exists).

**3. Sync contacts (People)** — contacts sync **client-side**, the same model as
companies, with your own Attio key:

```bash
python run.py setup   --crm attio --object contacts     # create the People grizz_contact_* attributes
python run.py people discover --input companies.csv --out-dir people_out
python run.py people sync --crm attio --contacts people_out/contacts.json --enrich-email
```

The `attio_contacts:` section of `config.yaml` maps person fields to your Attio
People attributes. Deduplication reuses the **same cascade as HubSpot/Salesforce**:
a global strong-key match (grizz_person_id, email) plus an **account-scoped**
`grizz_person_id → email → linkedin → fuzzy-name` match: the CLI reads each parent
company's existing people and sends them to Grizz's `prepare-writes` endpoint,
which returns the write plan, so the matching logic lives in one place. Matching is
scoped to the parent company, so two people with the same name at different
companies never collide; fuzzy name matches below `--fuzzy-threshold` (default 0.9)
are surfaced for review rather than merged. Following the Grizz write principle, it
writes **only the
`grizz_contact_*` attributes** on an existing contact (including
`grizz_contact_email`/`grizz_contact_phone`); the native name/email/phone and the
parent-company link are seeded **only when creating a new person**, so Grizz never
overwrites a native field on a record it didn't create. City/state/country are
collapsed into one location attribute, just like companies.

> **Attio People scope.** For contacts, grant the `ATTIO_API_KEY` read/write on
> **Objects → People** (records + attributes) in addition to Companies.

> **Bulk loads are for domain admins.** A full-tier sync reads and writes many CRM
> records; treat this script as an operator/admin tool, not something every AE or
> BDR runs against the workspace.

---

## Versioning

This project follows [Semantic Versioning](https://semver.org/). See [CHANGELOG.md](CHANGELOG.md) for release history.

---

## Support

For issues with this tool, open a GitHub issue.
For questions about Grizz data or your API key, contact [support@getgrizz.com](mailto:support@getgrizz.com).
