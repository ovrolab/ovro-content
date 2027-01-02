# OVRO weekly Instagram carousels — runbook

This repo produces one Instagram carousel per day for @ovrolab and schedules it in Buffer.
A scheduled task runs this every Sunday. Follow these steps exactly.

## 0. Facts
- Buffer organization "My organization": `6b1784c414c6cdaf30f86116`
- Buffer Instagram channel "ovrolab": `6b17861e5ead0a865d522d67` (business account)
- Timezone: Asia/Singapore (+08:00). Post time: 19:00 local.
- Image URL pattern (public): `https://raw.githubusercontent.com/ovrolab/ovro-content/main/weeks/<WEEK_START>/slides/D<day>-<n>.png`
- Buffer free plan: max 10 scheduled posts at once.

## 1. Work out the dates
1. `list_posts` with status `scheduled` for the channel. Let LAST = the latest `dueAt` date (local), or today if none.
2. WEEK_START = the later of (LAST + 1 day) and (tomorrow). Never schedule for today, so the owner always has time to review. Schedule 7 posts, one per day, WEEK_START … WEEK_START+6, at 19:00 +08:00.
3. If scheduled count + 7 > 10, schedule only as many as fit and say so in the summary.

## 2. Write the content → `weeks/<WEEK_START>/content.json`
Copy the shape of `weeks/2026-12-09/content.json`.
- Read `brand/features.md` first. Every claim about OVRO must be on that list. Never claim anything in its "NOT features" line.
- Read `log/topics.md`. No repeated hook or angle from the last 8 weeks. Use "Unused feature angles" first.
- Mix for the week: 5 training-education posts (Hyrox / hybrid / running) that end with a feature-accurate CTA, 1 feature post, 1 engagement post (challenge, poll-style question, myth vs fact).
- Each post = 8 slides (`hook`, 6 × `c`, `cta`). Once or twice a week make a 10-slide deep dive instead (`hook`, 8 × `c`, `cta`) that breaks one big idea into numbered parts. See `weeks/2027-01-06/content.json` for the reference.
- Infographic style (owner's preferred look since 2027-01): a slide may be `[kind, headline, body, {"kicker": "01 · ENGINE", "visual": {...}}]`. `kicker` shows as a small tag above the headline (on the hook it replaces "TRAIN SMART"); the hook also takes `"save": "Save this for your next block"`. Give at least 4 content slides per post a `visual` that teaches the point (numbers, a comparison, a curve, a grid), not decoration. Content slides with a visual: headline ≤ 30 characters, body ≤ 120.
- Voice: it must sound like Hozy typed it himself. Short, plain sentences. No AI phrasing ("unlock", "elevate", "game-changer", "here's the thing", "let's dive in"), no em dashes, no hype.
  - hook headline ≤ 50 characters, sub ≤ 60. Content headline ≤ 30 characters, body ≤ 170. CTA body ≤ 130.
  - Plain, direct, coach voice. No emoji on slides. No invented statistics or research claims; say "many athletes" not "73% of athletes". Mark any example chart "· EXAMPLE".
  - Health safety: no medical advice, no weight-loss or body-shaming angles, refer to a doctor for pain or medical issues.
- `visual` types (cover and content slides): `bars`, `hbars` (rows of two stacked segments + legend), `curve` (0–1 points with a dashed split and notes), `equation` (boxes joined by operators), `grid` (two rows of head/sub tiles), `lines` (use `"invert": true` when lower values = better, e.g. pace/time), `list`, `blocks`, or `svg` (raw SVG elements inside an 888×320 card; keep text ≥ 14px, inside x 32–856, y 70–305). Label ≤ 34 characters.
- `caption`: hook line, blank line, one point the slides don't cover, blank line, an open question, blank line, `Want a plan built on your own numbers? Comment PLAN and I'll DM you the link.`
- `hashtags`: exactly 5 (Instagram's limit). Always `#hyrox #hyroxsingapore #hyroxtraining #hybridathlete` + 1 topic tag.

## 3. Render and check
```
python3 -I generator/render.py weeks/<WEEK_START>/content.json
```
- Fix every `WARNING` line by shortening text, then re-render.
- Look at every cover (`D<day>-1.png`) and every CTA (`D<day>-8.png`) with the Read tool. Fix overlaps, cut-off text, or a chart that contradicts the slide.

## 4. Push
```
git add weeks log && git commit -m "Week <WEEK_START> carousels" && git -c push.negotiate=true push origin main
```
Then confirm one image loads: `curl -sI <image URL for D1-1>` must return 200 (retry after 30s if 404; raw.githubusercontent can lag a minute).

## 5. Schedule in Buffer
For each post: `create_post` with
- `channelId` above, `schedulingType: "automatic"`, `mode: "customScheduled"`, `dueAt: "<date>T19:00:00+08:00"`
- `text`: caption + "\n\n" + the 5 hashtags joined by spaces
- `assets`: the 8 image URLs in order, each `{ "image": { "url": ..., "metadata": { "altText": "<slide headline>" } } }`
- `metadata.instagram`: `{ "type": "post", "shouldShareToFeed": true }`
Then `list_posts` (scheduled) and check all 7 exist with 8 images each and the right times.

## 6. Log and report
- Append the week's 7 hooks to `log/topics.md` under `## Week starting <WEEK_START>`, remove any covered items from "Unused feature angles", commit and push.
- Send the owner one short message: dates scheduled, the 7 hooks, anything skipped or that needs a human look. Remind them to delete anything they don't like in Buffer before the first post goes out.
