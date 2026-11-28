# Credentials Setup Guide — Phase 4 (for Bharat)

Only 3 external credentials are needed. Everything else is built and ready.
Once these exist, tell me and I will wire them into W1–W4 (still gated, nothing auto-publishes).

---

## 1. Pinterest — Developer App + OAuth
Goal: an OAuth connection in Activepieces so W2/W3 can publish + read analytics.

Steps:
1. Go to https://developers.pinterest.com/ → sign in with your Pinterest business account.
2. Click **Create app** (name e.g. `nanobot-pins`).
3. Under **Registered redirect URIs**, add:
   `https://cloud.activepieces.com/redirect` (or your Activepieces host redirect — I will confirm the exact one for your self-hosted instance).
4. Note the **App ID** and **App Secret** (keep secret).
5. In Activepieces → **Connections** → Pinterest (piece: `@activepieces/piece-pinterest`) → **Connect** → authorize with your business account.
6. Give the connection a name (e.g. `pinterest-prod`).

What to send me: just confirm the connection is created in Activepieces (I can see it; don't paste secrets here).

---

## 2. Gumroad — Access Token
Goal: a token (stored as an Activepieces secret) so W1 can read products + W3 sales.

Steps:
1. Sign in to https://app.gumroad.com/settings/advanced (application settings).
2. Under **Access tokens**, click **Generate access token**, select scope **account** (or at least `view_profile` + `view_sales`).
3. Copy the token (it looks like a long random string — shown once).
4. In Activepieces → **Secrets** (or store as env/secret), add `GUMROAD_TOKEN` = the token.

What to send me: just confirm the secret name is created; don't paste the token in chat.

---

## 3. Publish the Gumroad product
Goal: a real `short_url` (e.g. `https://bharat.gumroad.com/l/mealplanner`) to replace `[GUMROAD_URL]`.

Steps:
1. In Gumroad, finish your product setup (payout method + email confirmed — required to publish).
2. Publish the product. Copy its **short URL**.
3. Tell me the short URL (this one is fine to share — it's public once published).

---

## Order to do them
Recommended: **1 → 2 → 3** (Pinterest takes longest, do it first).

## After these are in
I will:
- Wire W1 to the real Gumroad API (Custom API Call using the secret).
- Update W2 payloads: replace `[GUMROAD_URL]` with your real `short_url`; keep publishing disabled until you approve.
- Optionally wire W3/W4 for real reporting (only after you approve).
- Run a single gated test publish to Pinterest (only on your explicit OK).
