---
name: avernio-ad-account-analysis
description: "ARVENIO AD ACCOUNT ANALYSIS (also spelled AVERNIO AD ACCOUNT ANALYSIS). Pulls the Avernio Travel Pillow ads (Meta ad account \"Carsential\") for the last 28, 14 and 7 days, ranks them by amount spent, refreshes the ranking-shift dashboard (bump chart, awareness levels, clickable Facebook posts, ROAS and CPA), and writes the account spend per day into the Spend Audit Google Doc, with a short written summary of which ads held the top, climbed, slipped or dropped out. Use whenever Kieren says \"run the ad account analysis for avernio\" (or arvenio), \"ARVENIO AD ACCOUNT ANALYSIS\", \"account spend per day\", \"spend audit\", \"avernio ad analysis\", \"how are the avernio ads moving\", \"update the avernio ranking graph\", or similar, and for the weekly scheduled Monday run."
---

# ARVENIO AD ACCOUNT ANALYSIS

(Same skill as "AVERNIO AD ACCOUNT ANALYSIS"; the brand is Avernio, both spellings trigger it.)

Produces the "how the rankings moved from 28 → 14 → 7 days" view for Avernio's ads,
with live numbers from Meta, plus the account's spend per day in the Spend Audit Google Doc.
The output is the same dashboard every time, refreshed:

**Dashboard:** https://claude.ai/artifact/1SWppiczHMx46sTRkPaUCS
(artifact slug `038ff969-b87d-4b6f-9cef-0b5421b9c4cb`)

**Spend Audit doc:** https://docs.google.com/document/d/1K1WNFrJkIiXZ7HBk1XSA-kJYxCR06qOavAd-zIo90eY/edit
(one tab per run, named like "21 Dec Spend Audit")

### What the dashboard shows (built 15–21 Dec 2026; keep it this way)

- **Bump chart**: each ad's rank by amount spent in the 28d, 14d and 7d windows. Lines are
  coloured by awareness level, or by trend with the "Colour lines by" toggle. Hovering a dot
  shows spend, purchase value, ROAS, CPA and purchases for that window; clicking a line, dot or
  label selects that ad.
- **Awareness mix**: a bar of the last 7 days' spend split by awareness level.
- **Selected ad** card: the awareness level with format, opening hook, why, confidence; ranks,
  spend per day (last 7 days), 7d ROAS and 7d CPA; buttons "Facebook post with comments ↗"
  (`https://www.facebook.com/<page_id>/posts/<post_id>`) and "Ads Manager preview ↗".
- **Table**: every ad with Awareness, Trend, Rank (28d/14d/7d and the 14d→7d move), Spend per
  day for three separate periods (Older 14 days = (28d − 14d)/14, Previous 7 days =
  (14d − 7d)/7, Last 7 days = 7d/7), ROAS (28d, 7d) and **CPA (28d, 7d)**. Ad names link to the
  Facebook post; clicking a row selects the ad.
- **CPA** = cost per acquisition = amount spent ÷ purchases (`omni_purchase`), the same as
  Meta's cost per result for this purchase-optimised campaign. Lower is better.

## Fixed settings

| What | Value |
|---|---|
| Meta connector | Facebook MCP (`ads_get_ad_entities`) |
| Ad account | Carsential, id `464046861301102` (USD) |
| Campaign | Travel Pillow, id `120243623072720116` |
| Ranking | amount spent, highest first |
| List size | top 15 per window |
| Windows | 28, 14 and 7 days, all ending **yesterday** (Asia/Singapore) |
| Purchase value | `omni_purchase_values` (ads' own attribution: 7-day click, 1-day view) |
| Purchases (for CPA) | `omni_purchase` (same attribution) |
| Google Doc | Spend Audit, id `1K1WNFrJkIiXZ7HBk1XSA-kJYxCR06qOavAd-zIo90eY` |

If the campaign id stops returning ads, look the campaign up by name ("Travel Pillow")
at `level: campaign` on the same account, use its id, and update this table.

## Steps

### 1. Work out the dates

```bash
python3 .claude/skills/avernio-ad-account-analysis/scripts/build_csv.py dates
```

It prints `end` and a `since`/`until` pair for each window. Use those exact pairs below.

### 2. Pull the three windows from Meta

Call `ads_get_ad_entities` three times (in parallel), once per window:

- `ad_account_id`: `464046861301102`
- `level`: `ad`
- `time_range`: `{"since":"<since>","until":"<until>"}` from step 1 (no `date_preset`)
- `fields`: `["name","amount_spent","omni_purchase_values","omni_purchase","creative_id"]`
- `filtering`: `[{"field":"campaign.id","operator":"IN","value":["120243623072720116"]}]`
- `sort`: `amount_spent_descending`
- `limit`: `15`
- `reporting_purpose`: `["metric_lookup"]`, `include_additional_context`: `false`
- `advertiser_job`: `report_measure_or_look_up`
- `scheduled_task_run`: `true` when this run was started by the weekly schedule, else `false`

Do not page further; the first 15 are the list.

### 3. Build the CSV

Write the three results to `avernio/pulls/<end>.json` in this shape (copy `id`, `name`
exactly; `spend` = `amount_spent.value`, `value` = `omni_purchase_values.value`,
`purchases` = `omni_purchase` as a whole number; 0 if absent),
keeping each list in the order Meta returned it:

```json
{"end": "<end>", "windows": {
  "28d": [{"id": "...", "name": "...", "spend": 0, "value": 0, "purchases": 0}],
  "14d": [...],
  "7d":  [...]
}}
```

Then:

```bash
python3 .claude/skills/avernio-ad-account-analysis/scripts/build_csv.py csv avernio/pulls/<end>.json avernio/snapshots/<end>.csv
```

Two ads can share a short code (e.g. `V25_6` and `V25_6 - adv3`); the script keeps them
apart by ad id and gives them distinct labels.

### 4. Refresh the dashboard

1. `upload_asset` to slug `038ff969-b87d-4b6f-9cef-0b5421b9c4cb` with the new CSV
   (name it `ads-<end>.csv`). Note the returned `url` (`/_blob/...`).
2. `db_get` `datasets/ads` for its current `version`.
3. `db_write` an `update` of `datasets/ads` (with `ifVersion`) that sets
   `source.url` to the new url, `source.name` to `ads-<end>.csv`,
   `description` to "Top 15 ads by amount spent in the Travel Pillow campaign (Carsential
   ad account) for the 28, 14 and 7 days ending <end as '17 Dec 2026'>, pulled from Meta Ads
   by the ARVENIO AD ACCOUNT ANALYSIS skill.", and `updated` to
   `{"at": <now, ISO UTC from a clock>, "by": "Claude"}`.

### 4b. Keep the post links and awareness levels current

`avernio/creatives.json` holds one entry per ad: `ad_id`, `page_id`, `post_id` (the Facebook
post the ad runs as, which the dashboard links to so Kieren can read its comments), and its
awareness level with `level`, `format`, `hook`, `basis`, `confidence`.

1. List the ad ids in this week's pull that have no entry in `avernio/creatives.json`.
   If there are none, skip to step 5.
2. For those, call `ads_get_creatives` with their `creative_id`s (from step 2) and
   `fields: ["effective_object_story_id","page_id","video_id"]`. `effective_object_story_id`
   is `<page_id>_<post_id>`. Add an entry for each ad with `awareness: "Not classified"` and
   `level: null`, unless step 3 classifies it.
3. Awareness levels, in Kieren's terms (unaware → symptom aware → cause aware →
   alternatives aware → product aware → most aware), come from what the ad **opens with**:
   the video's first lines. Every ad shares the same primary text, so the copy can't tell them
   apart. If the Gethookd connector works, read each new ad's transcript there, then set
   `awareness` to one of `Unaware` (1), `Symptom aware` (2), `Cause aware` (3),
   `Alternatives aware` (4), `Product aware` (5), `Most aware (offer)` (6) (the dashboard's
   `awLevels` list uses these exact names in this order), with `level`, `format`, `hook` (its opening line, quoted),
   `basis` (one sentence on why) and `confidence` (High, Medium or Low). If Gethookd is not
   connected, leave them "Not classified" and say so in the report; never guess a level from
   the ad name alone.
   **Kieren's own calls win.** An entry with `"set_by": "Kieren"` was set by Kieren (V154
   Unaware, V66 Most aware (offer), V107 Symptom aware, V25_6 - adv3 Product aware, on
   22 Dec 2026): never change its level. When Kieren gives a level in chat, write it the same
   way: `awareness`, `level`, `set_by: "Kieren"`, `confidence: "Confirmed by Kieren"`, and
   `basis: "Set by Kieren on <date> (was <old level>)."`.
4. `upload_asset` the updated `avernio/creatives.json` (name it `creatives.json`), then
   `db_write` an `update` of `datasets/creatives` (with `ifVersion` from `db_get`) setting
   `source.url` to the new url and `updated` to `{"at": <now>, "by": "Claude"}`.

Never rewrite `files/index.html` in a normal run: the page reads its dates, list size and
everything else from the CSV. Change the page only when Kieren asks for a change to it
(and then read the Data type's instructions first).

### 4c. Write the account spend per day into the Spend Audit doc

1. Call `ads_get_ad_entities` three times (in parallel) at account level, one per window from
   step 1: `ad_account_id` `464046861301102`, `level` `ad_account`, `time_range` the window,
   `fields` `["amount_spent","omni_purchase","omni_purchase_values"]`, no filtering, no sort,
   other settings as in step 2. This is the **whole account**, not only the Travel Pillow campaign.
2. Work out, rounding to thousands with "K" (one decimal under 10K, e.g. 8.5K; whole above,
   e.g. 59K; a .5 per-day figure may keep its decimal, e.g. 10.5K):
   totals for 7, 14 and 28 days, and per day = total ÷ 7, ÷ 14, ÷ 28.
3. Read the google-workspace skill's `references/docs.md` first. Then `read_doc` the doc
   (save the result and run `docs_index.py outline` on it). Use a tab titled
   `<today as "21 Dec"> Spend Audit`: if one exists and is empty use it; if none exists, add it
   with `addDocumentTab` (title only) and read again for its `tabId` and `revisionId`.
   Never write into another tab.
4. `update_doc` with `writeControl.requiredRevisionId` from the latest read and the tab's
   `tabId`, inserting at index 1 this plain text (same layout as the "15 Dec Spend Audit" tab),
   dates as `D Mon`:

   ```
   Account Spend Per Day Consistently:

   Last 7 days (<7d since> - <end>): <7d total>
   Last 14 days (<14d since> - <end>): <14d total>
   Last 28 days (<28d since> - <end>): <28d total>

   Daily spend (past 7 days): <per day> per day
   Daily spend (past 14 days): <per day> per day
   Daily spend (past 28 days): <per day> per day
   ```
5. Read the tab again and check the text landed once, in that tab. Give the doc link in the
   report. If the Google Docs connector is missing, put the block in the reply instead and say
   the doc wasn't updated.

### 5. Save the snapshot

Commit `avernio/pulls/<end>.json`, `avernio/snapshots/<end>.csv` and `avernio/creatives.json` (if it changed) and push them to the
branch you are on (`git push -u origin HEAD`). These build the week-by-week history.

### 6. Report

Reply with, in this order:

1. The dashboard link, and the doc link with the account spend block from step 4c.
2. A short table of the 7-day top 15: 7d rank, ad name exactly as Meta gives it, rank in the
   28d and 14d lists ("—" if absent), move from 14d to 7d, 7-day spend, 7-day ROAS, 7-day CPA.
3. Three to five plain sentences: who held #1–2, the biggest climber (14d → 7d), ads that
   slipped 2+ places, ads that dropped out of the 7-day top 15, and ads new since the
   28-day list. Mention any ad whose 7-day ROAS is well below, or CPA well above, the account's top two.
   Add one sentence on awareness: which level the top two and the biggest climber are, and
   which ads are still "Not classified".
4. If an earlier snapshot exists in `avernio/snapshots/`, one line on what changed
   since that run (new #1, biggest week-over-week mover).

Trend labels use the same rules as the dashboard:
- **Held top**: rank ≤ 2 in all three windows
- **Dropped out**: not in the 7-day list
- **New**: not in the 28-day list but in the 7-day list
- **Climbing / Slipping**: moved up / down 2+ places from 14d to 7d
- **Stable**: everything else

Attribution note to include under the table: "Purchase value, ROAS and CPA use Meta's
default attribution (7-day click, 1-day view)."

## If something fails

- Meta connector missing or not signed in: say so, and that the Facebook MCP connector
  needs to be connected in claude.ai settings. Don't use old numbers as if they were new.
- Upload or dashboard write refused: give the summary from step 6 anyway, and say the
  dashboard wasn't updated.
