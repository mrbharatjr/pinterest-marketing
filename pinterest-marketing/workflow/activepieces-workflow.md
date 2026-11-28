# Activepieces Workflow Design — Pinterest Content Prep & Reporting

Design based on the current Activepieces MCP (0.94.0), verified pieces, and current state.

## Current integration state (verified 2026-11-27)
- Activepieces MCP connected (46 tools). Project: "Maheshwari's Project".
- **0 connections** configured yet → the Pinterest and Google Sheets steps below require **authorizing connections first** (user action, not automated).
- **No AI providers configured** → "Ask AI" steps are NOT yet available. Content is prepared from the drafts by the agent; AI steps can be added later once a provider is configured.
- Pinterest piece verified: `createPin` (image URL or base64), `findBoardByName`, `listPins`, `getPinAnalytics`, `getUserAccountAnalytics`, `getTopPinsAnalytics`.
- Google Sheets piece verified: `insert_row`, `sheets_append_values`, `get-many-rows`, `find_spreadsheets`.

## Principle
No publishing is automated. The workflow **prepares and stages** content and **collects reporting data**. A human approval gate controls the actual pin creation in the run.

---

## Workflow A — Content Preparation & Staging (per batch)
Goal: turn a batch of pin drafts into a ready-to-review checklist in a Google Sheet.

Trigger: Manual (button) — run when a new weekly batch is ready.

Steps:
1. **Manual trigger** → "Run for batch N".
2. **Google Sheets — find or create worksheet** ("Pin Queue") in the tracking spreadsheet; create headers: `Date`, `Pin#`, `Title`, `Description`, `Image file`, `Image URL`, `Board`, `Status`, `Gumroad URL`.
3. **CODE step** (or agent-prepared input): load the 7 pin drafts from the approved batch (from `calendar/weekly-batches.md` and `titles-descriptions.md`); fill rows with title/description/image file/board = "Meal Prep & Planning".
4. **Google Sheets — append rows**: write the batch into the Pin Queue.
5. **Result**: the Pin Queue becomes the review list. Status defaults to `DRAFT`.

Approval gate: the user reviews the Pin Queue in the sheet and sets `Status = APPROVED` (manually) before anything is published.

---

## Workflow B — Publishing (APPROVAL-GATED, not automated)
This is a **design only** — it is not enabled until explicit approval and connections exist.

Trigger: Manual run, only for rows where `Status = APPROVED`.

Steps:
1. **Manual trigger** → fetch `APPROVED` rows from Pin Queue (Google Sheets `find_rows`).
2. **Google Sheets — get rows** for approved pins.
3. **Pinterest — findBoardByName** = "Meal Prep & Planning" (or create board).
4. **Pinterest — createPin** for each approved row:
   - image_source = hosted image URL of the pin draft (must be a public URL; drafts are SVG → would need rasterization + hosting, e.g. the live product/preview PNG URL or a storage URL).
   - board_id = resolved board.
   - title/description from the row.
   - link = `[GUMROAD_URL]` (real URL after publish).
5. **Google Sheets — update row**: set `Status = POSTED`, record date.

> Because this creates real public posts, it requires **explicit approval** and a connected Pinterest account. It is documented, not executed.

---

## Workflow C — Weekly Reporting
Goal: pull real Pinterest analytics into the tracking sheet weekly; no fake data.

Trigger: Cron, weekly (e.g. Monday 08:00).

Steps:
1. **Pinterest — getUserAccountAnalytics** (account-level: impressions, saves, clicks).
2. **Pinterest — getTopPinsAnalytics** (top pins by metric) → gives per-pin impressions/saves/clicks.
3. **Google Sheets — append rows** into the "Pinterest Analytics" worksheet (mirroring `tracking/pinterest-tracking-sheet.md` columns).
4. **Google Sheets — update** matching rows in the Tracking sheet.
5. (Optional, later) **AI step** to summarize the week — only once an AI provider is configured.

Gumroad visits/sales remain from the Gumroad dashboard (no Gumroad piece verified in this project; manually record or add a webhook later).

---

## What needs to happen before any flow runs
- [ ] Authorize a **Pinterest connection** (OAuth) — user action in Activepieces.
- [ ] Authorize a **Google Sheets connection** — user action.
- [ ] Decide on **hosted image URLs** for pin images (SVG drafts must be rasterized to PNG and hosted at a public URL for `createPin`).
- [ ] **Create a tracking spreadsheet** in Google Sheets.
- [ ] Publish the Gumroad product to get the real URL (replace `[GUMROAD_URL]`).
- [ ] **Explicit user approval** to enable Workflow B.

## Placeholder / not-yet-available
- AI/text-generation steps: blocked until an AI provider is configured in Activepieces Settings.
- Gumroad-sourced metrics: manual for now.

## Safety rules
- No automated publishing without approval.
- No fake engagement, impressions, or traffic.
- No ad purchases.
- Only real dashboard numbers enter the tracking sheet.

---

# PHASE 4 UPDATE (2026-11-27)

> Backed-up prior version as `activepieces-workflow.md.bak-phase3`.
> Full automation plan: see `phase4-automation-plan.md`. Nothing connected/published yet.

## Integration availability (verified)
- **Pinterest**: official Activepieces piece (`@activepieces/piece-pinterest`); OAuth 2.0 required.
- **Gumroad**: no dedicated piece → use **Custom API Call** to `https://api.gumroad.com/v2` with access token (OAuth). Endpoints: `GET /v2/products`, `GET /v2/products/:id`, `GET /v2/sales`.
- **Google Sheets**: piece available (OAuth).
- **Telegram**: Nanobot message tool (already authorized) OR Telegram Bot piece (needs bot token).

## Workflow map (modular)
- **W1 Product Info** (Gumroad): read product → store `{id,title,description,price,destinationUrl,status}` in Products table.
- **W2 Pin Preparation**: read pin metadata + PNG → attach destinationUrl → host image URL → fill Pin Queue (status=DRAFT). Publishing (W2B) is **disabled** until approval + Pinterest connection + real product URL.
- **W3 Tracking/Reporting**: Pinterest analytics + Gumroad sales → update Tracking table (only real numbers; blanks stay blank) → weekly Telegram summary.
- **W4 Telegram Status/Errors**: success + error notifications (reused across W1–W3).

## Key rules (unchanged, reinforced)
- Never invent metrics; blank ≠ 0.
- No automated publishing without explicit approval.
- Secrets only in Activepieces encrypted connections/secret store; none in files/logs.
- Test mode (`TEST=1`) skips all external writes.

---

# PHASE 4 BUILD STATUS (2026-11-27, test mode)

## Flows built (all draft + DISABLED, connection-free, CODE-only)
- W1 Product Manager (Gumroad) `GcgYiZbaKnN9G1WRz3SIt`
- W2 Pinterest Pin Manager `nPHqNo5NaF6R4WlQK0V1K`
- W3 Tracking Manager `KzVPGyCEA8OgiQziNHyn3`
- W4 Telegram Reporting `IjUpOSkKage1hjaljOboZ`
- All tested with sample data → SUCCEEDED. Report: `w1-w4-test-report.md`.

## PNG hosting — LIVE
- Public base URL: `https://tale-markers-parliamentary-pizza.trycloudflare.com` (all 20 PNGs).
- W2 now emits real `imageUrl` (host + filename); publishing still DISABLED.
- Watchdog: `tunnel/pins-host/watchdog.sh`. ⚠️ URL changes on tunnel restart → update W2.

## Still blocked on user actions
- Pinterest OAuth connection (dev app).
- Gumroad access token (AP secret).
- Publish Gumroad product → real `short_url` (replaces `[GUMROAD_URL]`).
- Then: live W1 read, single gated test pin publish, real reporting.
