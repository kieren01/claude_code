---
name: avernio-ad-account-analysis
description: "AVERNIO AD ACCOUNT ANALYSIS. Pulls the Avernio Travel Pillow ads (Meta ad account \"Carsential\") for the last 28, 14 and 7 days, ranks them by amount spent, and refreshes the ranking-shift dashboard (bump chart + table) with a short written summary of which ads held the top, climbed, slipped or dropped out. Use whenever Kieren says \"run the ad account analysis for avernio\", \"avernio ad analysis\", \"how are the avernio ads moving\", \"update the avernio ranking graph\", or similar, and for the weekly scheduled Monday run."
---

# AVERNIO AD ACCOUNT ANALYSIS

Produces the "how the rankings moved from 28 → 14 → 7 days" view for Avernio's ads,
with live numbers from Meta. The output is the same dashboard every time, refreshed:

**Dashboard:** https://claude.ai/artifact/1SWppiczHMx46sTRkPaUCS
(artifact slug `038ff969-b87d-4b6f-9cef-0b5421b9c4cb`)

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
- `fields`: `["name","amount_spent","omni_purchase_values","creative_id"]`
- `filtering`: `[{"field":"campaign.id","operator":"IN","value":["120243623072720116"]}]`
- `sort`: `amount_spent_descending`
- `limit`: `15`
- `reporting_purpose`: `["metric_lookup"]`, `include_additional_context`: `false`
- `advertiser_job`: `report_measure_or_look_up`
- `scheduled_task_run`: `true` when this run was started by the weekly schedule, else `false`

Do not page further; the first 15 are the list.

### 3. Build the CSV

Write the three results to `avernio/pulls/<end>.json` in this shape (copy `id`, `name`
exactly; `spend` = `amount_spent.value`, `value` = `omni_purchase_values.value`, 0 if absent),
keeping each list in the order Meta returned it:

```json
{"end": "<end>", "windows": {
  "28d": [{"id": "...", "name": "...", "spend": 0, "value": 0}],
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
   by the AVERNIO AD ACCOUNT ANALYSIS skill.", and `updated` to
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
3. Awareness levels, in Kieren's terms (unaware → cause aware → alternatives aware →
   product aware → most aware), come from what the ad **opens with**: the video's first lines.
   Every ad shares the same primary text, so the copy can't tell them apart. If the Gethookd
   connector works, read each new ad's transcript there, then set `awareness` to one of
   `Unaware` (1), `Cause aware` (2), `Alternatives aware` (3), `Product aware` (4),
   `Most aware (offer)` (5), with `level`, `format`, `hook` (its opening line, quoted),
   `basis` (one sentence on why) and `confidence` (High, Medium or Low). If Gethookd is not
   connected, leave them "Not classified" and say so in the report; never guess a level from
   the ad name alone.
4. `upload_asset` the updated `avernio/creatives.json` (name it `creatives.json`), then
   `db_write` an `update` of `datasets/creatives` (with `ifVersion` from `db_get`) setting
   `source.url` to the new url and `updated` to `{"at": <now>, "by": "Claude"}`.

Never rewrite `files/index.html` in a normal run: the page reads its dates, list size and
everything else from the CSV. Change the page only when Kieren asks for a change to it
(and then read the Data type's instructions first).

### 5. Save the snapshot

Commit `avernio/pulls/<end>.json`, `avernio/snapshots/<end>.csv` and `avernio/creatives.json` (if it changed) and push them to the
branch you are on (`git push -u origin HEAD`). These build the week-by-week history.

### 6. Report

Reply with, in this order:

1. The dashboard link.
2. A short table of the 7-day top 15: 7d rank, ad name exactly as Meta gives it, rank in the
   28d and 14d lists ("—" if absent), move from 14d to 7d, 7-day spend, 7-day ROAS.
3. Three to five plain sentences: who held #1–2, the biggest climber (14d → 7d), ads that
   slipped 2+ places, ads that dropped out of the 7-day top 15, and ads new since the
   28-day list. Mention any ad whose 7-day ROAS is well below the account's top two.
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

Attribution note to include under the table: "Purchase value and ROAS use Meta's
default attribution (7-day click, 1-day view)."

## If something fails

- Meta connector missing or not signed in: say so, and that the Facebook MCP connector
  needs to be connected in claude.ai settings. Don't use old numbers as if they were new.
- Upload or dashboard write refused: give the summary from step 6 anyway, and say the
  dashboard wasn't updated.
