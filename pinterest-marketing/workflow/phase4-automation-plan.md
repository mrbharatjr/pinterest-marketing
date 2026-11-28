# Phase 4 — Automation Plan (Pinterest + Gumroad + Activepieces)

Project: `ai-digital-income/pinterest-marketing/`
Status: **AUDIT + PLAN COMPLETE — no accounts connected, no pins published, no purchases made.**

---

## Part A — AUDIT RESULTS

### A.1 Project assets (verified 2026-11-27)
| Asset | Path | Count / state |
|---|---|---|
| Pin PNGs | `pins/images-png/pin-01.png … pin-20.png` | 20, all 1000×1500 RGB |
| Pin SVG drafts | `pins/images-drafts/pin-01.svg …` | 20 preserved |
| Titles + descriptions | `pins/titles-descriptions.md` | 20 entries |
| Keyword research | `research/keywords.md` | 7 clusters |
| Calendar | `calendar/30-day-calendar.md` | 30-day, 4 weeks |
| Weekly batches | `calendar/weekly-batches.md` | 4 batches |
| Tracking CSV | `tracking/pinterest-tracking.csv` | 30 blank rows, 10 cols |
| Current workflow design | `workflow/activepieces-workflow.md` | backdrop backup: `activepieces-workflow.md.bak-phase3` |

### A.2 Infrastructure status (verified live)
- **Activepieces**: Docker CE, image `ghcr.io/activepieces/activepieces:0.94.0`. Containers healthy: `activepieces_app`, `activepieces_worker`, `activepieces_postgres`, `activepieces_redis`. API health at `http://localhost:8080` → HTTP 200.
- **Activepieces MCP**: connected, URL `https://based-endif-genre-sandy.trycloudflare.com/mcp/platform` (OAuth). Project context: **"Maheshwari's Project"** (`GhDepCrTnHMN5yS84iMZH`).
- **Project contents (Activepieces)**: currently **0 connections, 0 flows, 0 tables**.
- **Nanobot gateway**: systemd user service `nanobot-gateway.service` → active (running). Port 18790 → HTTP 200. WebUI on 8765 → HTTP 200.
- **Telegram channel**: configured for Nanobot (message tool → channel `telegram`), approved user `7758709221|MrBharat001`.
- **Resources**: RAM 7.8 GiB total (~5.5 GiB free), swap 4 GiB; disk `/data` 15 GiB free, `/` ~6.1 GiB free.

### A.3 Integration options

**Pinterest (official API)** — available as an **Activepieces piece** (`@activepieces/piece-pinterest`):
- Actions verified: `createPin` / `createPinFromMedia` (image URL or base64), `findBoardByName`, `listBoards`, `createNewBoard`, `getPinAnalytics`, `getUserAccountAnalytics`, `getTopPinsAnalytics`, `getPin`, `listPins`, `savePin`, `deletePinById`.
- Triggers: `newPinOnBoard`, `newBoard`, `newFollower`.
- Auth: **OAuth 2.0** (Pinterest business account). Requires a **Pinterest app** (client id/secret + redirect URI) and user authorization. `createPin`/`createNewBoard` require the standard OAuth token.

**Gumroad (official API v2)** — **no dedicated Activepieces piece**:
- Reach via **Custom API Call** (HTTP) against `https://api.gumroad.com/v2/...`.
- Auth: **OAuth access token** (generate on the Gumroad application page; can be account-scoped) passed as `access_token` param or `Authorization: Bearer`.
- Verified endpoints: `GET /v2/products`, `GET /v2/products/:id`, `POST /v2/products`, `PUT /v2/products/:id`, `PUT /v2/products/:id/enable`, plus sales endpoints (`GET /v2/sales`).
- Product destination URL: `short_url` field (e.g. `https://<seller>.gumroad.com/l/<product>`).

**Google Sheets** — piece `@activepieces/piece-google-sheets` (OAuth) for the queue/reporting table (in addition to local CSV).

**Telegram (status reports)** — two options:
1. **Nanobot message tool** (already authorized) → send status/errors to approved chat. Simplest, no new credentials.
2. **Activepieces Telegram Bot piece** (`@activepieces/piece-telegram-bot`, `send_text_message`) — needs a **bot token** connection.

### A.4 Authentication requirements
| Service | Auth type | What is needed | Who provides |
|---|---|---|---|
| Pinterest | OAuth 2.0 | Pinterest developer app (client id/secret, redirect), business account | You |
| Gumroad | OAuth access token | Generate access token (account scope) | You |
| Google Sheets | OAuth 2.0 | Google account authorization | You |
| Telegram (via AP) | Bot token | Create bot via @BotFather, get token | You |
| Telegram (via Nanobot) | Already configured | None new | Existing |

### A.5 API limitations
**Pinterest** (official v5):
- Rate limits: Trial **1000 requests/day** (all), Standard **100 req/s**. Write category `org_write`: **300/day (Trial)** or **100/min (Standard)**.
- `createPin`/`createPinFromMedia`: image must be a **hosted public URL** (Pinterest fetches it) or base64. Local PNGs must be uploaded/hosted.
- Analytics: `getPinAnalytics` requires start/end dates; range ≤90 days, start not older than 90 days. Video metrics return 0 on image pins.
- Board/section creation is **not idempotent** (duplicate names create duplicates).
- OAuth app must exist; only official Pinterest API is used (no third-party).

**Gumroad** (v2):
- Rate limit: **1500 requests/min per token**; 429 with `Retry-After`.
- `POST /v2/products` publishes immediately unless `draft=true`/`published=false`. Publishing blocked until email confirmed + payout method set (product saved as draft with warning).
- Scopes: read product info = `view_profile`; sales counts = `view_sales`/`account`; write product = `edit_products`/`account`.

**Google Sheets**: default API quotas (write ~, per-minute quota; fine for 30 rows).

---

## Part B — AUTOMATION PLAN

### Principle
All workflows are built on the existing Activepieces install. **Publishing to Pinterest is approval-gated and disabled by default.** Links/testing/reporting are the enabled, safe parts. No credentials are invented; secrets are stored only in Activepieces encrypted connection stores (never in logs/plans).

## Modular workflow design (4 workflows)

### W1 — Product Info (Gumroad)
- Trigger: Manual (button) or on schedule.
- Steps:
  1. **Custom API Call** → `GET https://api.gumroad.com/v2/products` (Bearer token).
  2. Filter to our product by name/id; extract `name`, `description`, `price`, `short_url`, `published`, `sales_count` (if scope allows).
  3. **CODE/format step**: build a normalized record `{productId, title, description, price, destinationUrl, status}`.
  4. Store in a **"Products" table** (Activepieces Table or Google Sheet) + optionally send to Telegram via Nanobot message tool.
- Product status: `published` (true/false) tracked per row; `destinationUrl` = Gumroad `short_url` (replaces `[GUMROAD_URL]` once published).

### W2 — Pinterest Pin Preparation (approval-gated)
- Trigger: Manual (run for a chosen batch / pin index).
- Steps:
  1. Read pin metadata from `pins/pin-concepts.md` + `pins/titles-descriptions.md` (title/description/keyword) — or from the "Pin Queue" table.
  2. Select PNG from `pins/images-png/pin-NN.png`.
  3. Attach `destinationUrl` from W1 (Gumroad `short_url`); if not published yet, keep `[GUMROAD_URL]` placeholder and block publishing.
  4. Host the PNG at a public URL (see Hosting note below) — required by Pinterest `createPin`.
  5. Load into a **"Pin Queue" table** (status=`DRAFT`).
- **Publishing gate (W2B, DISABLED)**: only run when:
  - user has app the Pinterest OAuth connection, AND
  - product published (real URL), AND
  - queue rows set to `APPROVED` by user.
  Then: `findBoardByName` → `createPin` (image URL, board, title/description/link) → mark `POSTED` with date + pin_id.
- Also prior: `createNewBoard` "Meal Prep & Planning" once.

### W3 — Tracking/Reporting
- Trigger: Cron (e.g. Monday 08:00) + after each post.
- Steps:
  1. **Pinterest**: `getUserAccountAnalytics` and `getTopPinsAnalytics` (or per-pin `getPinAnalytics` for posted pins) → impressions, saves, outbound clicks.
  2. **Gumroad**: `GET /v2/sales` (or product sales_count) → visits/sales where available.
  3. Update **Tracking table** (mirrors `tracking/pinterest-tracking.csv`) — write only real measured numbers; leave blanks when unavailable. **Never invent metrics; blank ≠ 0.**
  4. Send weekly summary to Telegram (via Nanobot message tool).

### W4 — Telegram Status & Error Notifications
- Reusable/notifier steps used by W1–W3:
  - Success: `✅ W3 weekly report done`, etc.
  - Failure: catch step errors (continue-on-failure) → send `❌ <workflow> failed: <error message>` to Telegram.
- Channels: prefer Nanobot message tool (no new credentials). Optionally the Telegram Bot piece if user provides a bot token.

### Error handling, duplicate prevention, test mode
- **Error handling**: each piece step sets `continueOnFailure=true` where safe; report branch sends the error to Telegram; no silent failures.
- **Duplicate prevention**: before `createPin`, check queue row status is `APPROVED` and not already `POSTED`; mark `POSTED` after success. For products, key row by Gumroad product id and update in place. For board creation, search existing board by name first.
- **Test mode**: 
  - `TEST=1` input flag on workflows → steps log to console/Telegram and **skip any external write** (no pin create, no sales write, no sheets write). Used for validation without side effects.
  - Dry-run of W2 prints the exact payload that would be sent (title, description, image URL, link, board) without calling Pinterest.

## Hosting note (requirement)
Pinterest `createPin` needs a public image URL. Options (choose with user approval):
- Host PNGs on a static file host from the existing public tunnel behind (e.g. serve from the nanobot gateway/WebUI static dir, or Gumroad media library `thumbnail_url`).
- Or use `createPin`'s base64 image input if supported by the piece (verify) — avoids hosting.

## Secrets handling
- All OAuth/bot tokens live only in **Activepieces encrypted connections** (Pinterest, Google Sheets, Telegram Bot). Gumroad access token stored in an Activepieces **secret** / env variable, referenced by the Custom API Call; never written into markdown/plans/reports.
- No credentials are invented; none exist yet — they must be added by the user in Activepieces Connections.

## Estimated storage / RAM
- Workflows: negligible (small JSON payloads). 
- Activepieces app already running (~358 MB gateway memory is Nanobot; AP containers are separate). No meaningful new RAM/storage beyond the ~877 KB of PNGs already present and a small table.
- Google Sheet/Table storage: trivial.
- Total added footprint: well under 1 MB; no new daemons required.

## Next actions (needs approval, in order)
1. [ ] **Approve** building W1–W4 in Activepieces (no connections yet).
2. [ ] **You**: create a Pinterest developer app → provide client id/secret + add redirect → authorize OAuth in Activepieces Connections.
3. [ ] **You**: generate Gumroad access token (account scope) → store as Activepieces secret.
4. [ ] (Optional) **You**: Google Sheets OAuth + Telegram bot token if using those pieces.
5. [ ] Publish the Gumroad product (real `short_url`) to replace `[GUMROAD_URL]`.
6. [ ] Decide hosting for PNGs (public URL) or use base64.
7. [ ] Run workflows in **test mode**; verify via `workflow/phase4-test-report.md`.
8. [ ] Only after all checks pass → enable approval-gated **W2B publishing** for a single test batch.

## Safety
- No pin publishing yet; no purchase; no account connection; no invented credentials; no secrets in reports; no overwrites without backup (backup created).
