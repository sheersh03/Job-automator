# Logged-in browser fetch (LinkedIn + Wellfound)

Agent-driven, conservative, human-paced. Pulls **real logged-in** job data by
driving the `chrome-devtools` MCP's Chrome profile (NOT your daily Chrome), then
pushing results into the pipeline via `POST /api/logs/ingest`.

> ⚠️ **Account risk (accepted).** Automating a logged-in LinkedIn/Wellfound
> session violates their ToS and can get your **real account** restricted/banned.
> Keep it low-volume, session-present, first-page-only. If a page shows a
> CAPTCHA / automation challenge, **STOP** — do not try to defeat it.

## One-time: log in (in the MCP Chrome profile)
1. Agent opens `https://www.linkedin.com/login` and `https://wellfound.com/login`
   in the MCP browser (`mcp__chrome-devtools__navigate_page`).
2. **You** type credentials + solve any 2FA in that window. The session persists
   in the MCP profile (`~/.cache/chrome-devtools-mcp/…`), so you only do this once
   (until it logs you out).

## Per fetch (you ask: "fetch LinkedIn jobs for <query>")
Agent, throttled (multi-second waits between steps, first page only, 1-2 queries):
1. `navigate_page` → `https://www.linkedin.com/jobs/search/?keywords=<q>&f_TPR=r172800&sortBy=DD`
   (`r172800` = last 48h, `r86400` = 24h; `sortBy=DD` = most recent).
2. `wait_for` results, then `evaluate_script` with `browser/linkedin_search.js`
   → array of `{external_id, title, company, location, url}`.
   - **More robust option:** `list_network_requests` / `get_network_request` to
     capture LinkedIn's own voyager JSON responses instead of scraping the DOM.
3. `POST /api/logs/ingest` with `portal:"linkedin"` items (include `jd_text` when
   captured → the row gets scored + gap analysis + a good Upgrade-CV archetype).
4. Wellfound: same with `browser/wellfound_search.js`. Expect DataDome to block —
   if it does, report it and stop.

### Capturing a single JD (optional)
Open a specific job (its detail pane loads), then `evaluate_script`:
```js
() => (document.querySelector('.jobs-description__content, [class*="jobs-description"]')?.innerText || '').trim()
```
Send it as `jd_text` for that item so Upgrade CV tailors to the real JD.

## Guardrails
- Manual trigger, agent session present. **No background loop.**
- Test LinkedIn first; only then Wellfound.
- Never auto-submit. Ingest lands rows as `discovered`; you still click Upgrade CV + apply.
