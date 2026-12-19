# IIT Madras 2027 Conference Website

Website for the **International Conference on Linguistic, Philosophical, and Spiritual Traditions of India**, February 19–21, 2027, IIT Madras, Chennai. Hosted by the Sant Rajinder Singh Ji Maharaj Centre for Advanced Research on Spirituality, Science and Society, IIT Madras (Department of Humanities and Social Sciences).

**Live site:** https://iitm-cars3.github.io/conference2027/

It is a single static page: plain HTML and CSS, a few lines of optional JavaScript, and no database, framework, tracking or cookies. A small Python script (standard library only) fills the page from two data files.

## Where things live

| What you want to change | File |
|---|---|
| Deadline, dates, Google Form link, email, announcements, PDFs, registration/travel/accommodation text | `content/config.json` |
| Invited speakers | `content/speakers.json` |
| Programme (days, rooms, sessions, common activities) | `content/programme.json` |
| Speaker photographs | `assets/img/speakers/` |
| Downloadable PDFs (Call for Abstracts, brochure) | `downloads/` |
| Page wording (About, tracks, call text, programme) | `src/index.template.html` |
| Colours, fonts, layout | `assets/css/style.css` (colours are defined once at the top) |
| Build script | `build.py` |
| Automatic deployment | `.github/workflows/pages.yml` |

`_site/` is the generated output. Do not edit it; it is rebuilt every time.

## Making changes

### The easy way: edit on GitHub

1. Open the file on github.com, click the pencil icon, make the change, and click **Commit changes** (to `main`).
2. GitHub Actions rebuilds and redeploys the site automatically. It is live in about 1–2 minutes.
3. Check progress under the repository's **Actions** tab. A red ✗ usually means a JSON typo (a missing comma or quote); open the failed run to see the message.

### Locally

```bash
python3 build.py                                   # rebuild _site/
python3 -m http.server 8000 --directory _site      # preview at http://localhost:8000
git add -A && git commit -m "Describe the change" && git push
```

JSON rules to remember: text in "double quotes", a comma between items but **no comma after the last item**, and `true`/`false` without quotes.

## Common updates

### Change the Google Form link
In `content/config.json`, replace `submission_url`. Every "Submit Abstract" button and the contact link use this value.

### Extend the abstract deadline
In `content/config.json`:
```json
"abstract_deadline": "January 5, 2027",
"abstract_deadline_iso": "2027-01-05",
"deadline_note": "Abstract deadline extended",
```
`deadline_note` is optional; it appears as a small highlighted label beside the deadline. Set it to `""` to remove it. The deadline is also drawn into the social preview image, `assets/img/og-image.png`, which must be updated separately. Change `notification_latest` too if the decision date moves.

### Close submissions
Set `"submission_open": false`. The buttons are replaced by `submission_closed_message`.

### Add, edit or remove a speaker
Each speaker in `content/speakers.json` looks like this:
```json
{
  "name": "Jane Doe",
  "sort_name": "Doe",
  "academic_title": "Prof.",
  "position": "Professor of Linguistics",
  "affiliation": "University of Somewhere",
  "country": "India",
  "track": 2,
  "talk_title": "Title of the Talk",
  "photo": "assets/img/speakers/jane-doe.jpg",
  "photo_alt": "Jane Doe"
}
```
- **track**: `1` or `2`. Speakers are grouped by track and sorted alphabetically by `sort_name` (surname). Tracks with no speakers show "Invited speakers for this track will be announced soon."
- **talk_title**: leave as `""` to show "Title to be announced" (muted italic). For someone not giving a talk, add `"programme_role": "Panel Moderator"` to show that instead, with `"programme_link": "#programme-panel"` (or `"#programme-session-3"`) to link it to the programme. A single note above the speaker grids says the roster and titles are preliminary.
- Optional fields (`academic_title`, `position`, `photo`) can be left as `""`.
- Photos display as circles (cropped by CSS; the files themselves stay square). To adjust framing, set `"photo_zoom"` (e.g. `1.2` enlarges the face) and `"photo_position"` (e.g. `"50% 30%"`: the point that stays fixed while zooming, usually the face). Leave both empty for the default.
- To remove a speaker, delete their `{ ... }` block and the comma before or after it.
- Only add speakers who have confirmed and agreed to be listed publicly. This repository is public: never put email addresses, phone numbers or internal notes in it.

### Add or update a speaker photograph
Use only photographs the speaker has approved, and record the source and permission in `PHOTO_CREDITS.md` first. Speakers without a photo automatically get a neutral placeholder with their initials. Crop to a square, resize to about 320 × 320 px, save as JPEG (quality ~80, ideally under 60 KB), put it in `assets/img/speakers/` with a lowercase hyphenated name (e.g. `jane-doe.jpg`), and set `"photo"` to `"assets/img/speakers/jane-doe.jpg"`.

On macOS you can resize with: `sips -Z 320 photo.jpg --out assets/img/speakers/jane-doe.jpg`

### Photos awaiting permission
Some speakers have a prepared photo that is not yet published (field `pending_photo` in `speakers.json`; see `PHOTO_CREDITS.md`). When permission arrives, copy that file into `assets/img/speakers/`, set `"photo": "assets/img/speakers/<file>"`, and record the permission in `PHOTO_CREDITS.md`.

### Keynote photograph
Put an approved portrait-format image (4:5, about 800 × 1000 px, under 150 KB) at `assets/img/keynote.jpg` and set `"keynote_photo": "assets/img/keynote.jpg"` in `config.json`.

### Add an announcement
Announcements appear in a strip just below the top banner. Leave the list empty (`[]`) to hide it.
```json
"announcements": [
  { "date": "January 10, 2027", "text": "The detailed programme is now available.", "link": "#programme", "link_text": "See the programme" }
]
```
`date`, `link` and `link_text` are optional.

### Add the Call for Abstracts PDF or a brochure
Put the file in `downloads/` (e.g. `downloads/call-for-abstracts.pdf`) and set `"cfa_pdf": "downloads/call-for-abstracts.pdf"` (or `brochure_pdf`). Download links appear in the Call for Abstracts section. Only upload final, approved PDFs with no comments or tracked changes.

### Registration, travel, accommodation, scholarships
Fill in the matching text under `practical_info` in `config.json`. Empty values show "Details will be announced." in the Contact section; `scholarships` text appears under *Need-based scholarships*. For anything longer than a paragraph, edit `src/index.template.html` directly.

### Update the programme
Everything in the Programme section comes from `content/programme.json`, with one line per time slot:
- `status_note`: the "tentative and subject to change" banner. Edit or empty it once the programme is final.
- `tracks`: title, venue and presentation formats of each track.
- `days`: each day has `blocks`, shown in order. A block is either `"type": "common"` (both tracks) or `"type": "track"` with a `track` number, and holds `items`.
- A common block needs an `id` (used in its link) and may have a `venue_note` such as "tentative". Any slot except talks and sessions may have `details`.
- Item types: `session` (with `number`, `title`, `chair` and its own `items`), `talk` (invited speaker), `contributed`, `note`, `break`, `meditation` (with `facilitator`), `panel` (`moderator`, `panellists`), `poster`, `keynote`, `event`.
- Times use the form `09:00–09:20` (24-hour, en dash).

Talk titles are read from `talk_title` in `speakers.json`, so a new title only needs to be entered there. Speaker, chair and panellist names must match `speakers.json` exactly to link to their profiles.

To add the Track 2 programme, fill in `items` in its two blocks and delete `tba`.

The build stops if slots overlap, a session has no chair, or a talk names an unknown speaker. Common sessions are checked against each track. It warns about gaps and about people without a profile.

Links to share: `#programme`, `#programme-feb-19`, `#programme-feb-20`, `#programme-feb-21`, and `#programme-feb-20-track-1` (likewise for other days and tracks).

### Update the "Last updated" date
Change `last_updated` in `config.json` whenever you publish a significant change.

### Organizing Committee and venues

- `content/committee.json`: committee members, shown in the order listed with equal prominence (no leadership roles). Fields as for speakers: `name`, `position` (verified designation only), `affiliation`, `country`, `photo`, `photo_alt`, `photo_position`, `photo_zoom`. Committee photos live in `assets/img/committee/`.
- `content/venues.json`: one entry per venue (`dates`, `purpose`, `name`, `site`, `city`, optional `site_note`, `rooms`, `note`). `map_query` holds the verified coordinates used for the embedded map; `map_link` is the "Open in Google Maps" link.
- Room per track: each track's `venue` in `content/programme.json`, the `rooms` list in `venues.json`, and the `track-venue` lines in the Tracks section of `src/index.template.html`. Change all three together.

## Deployment

GitHub Pages is configured with **Source: GitHub Actions** (repository → Settings → Pages). Every push to `main` runs `build.py` and publishes `_site/`. You can also re-run it manually from the Actions tab ("Run workflow").

## Moving to an IIT Madras server

The output is plain static files, so it can be hosted anywhere:

1. Run `python3 build.py`.
2. Copy the contents of `_site/` to the web server. All paths are relative, so it works in any folder.
3. Update `site_url` in `config.json` to the new address (used for search-engine and social-sharing metadata) and rebuild.
4. To redirect visitors from GitHub Pages, replace this repository's site with a single page containing `<meta http-equiv="refresh" content="0; url=NEW-ADDRESS">`, or simply link to the new address.

Fonts (EB Garamond and Source Sans 3) load from Google Fonts. To avoid that external request, download the font files, place them in `assets/fonts/`, replace the Google Fonts `<link>` in `src/index.template.html` with `@font-face` rules in `style.css`.

## Content policy

- The raw planning documents (Word files, spreadsheets) are deliberately **not** in this repository, and `.gitignore` blocks `.docx` and `.xlsx` files.
- Do not publish unconfirmed speakers, scholarship amounts, or registration terms until approved.
