#!/usr/bin/env python3
"""Build the conference website.

Reads   content/config.json, content/speakers.json, src/index.template.html
Writes  _site/  (index.html + assets/ + any files under downloads/)

Uses only the Python standard library. Run:  python3 build.py
GitHub Actions runs this automatically on every push to main (see README.md).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"

TRACKS = {
    1: "Meditation, Mental Health, and Contemplative Science",
    2: "Philosophy of Language, Indian Knowledge Traditions, and Contemporary Linguistics",
}

e = html.escape


def load(name):
    with open(ROOT / "content" / name, encoding="utf-8") as f:
        return json.load(f)


def submit_button(c):
    if c.get("submission_open", True):
        return (f'<p class="btn-row"><a class="btn" href="{e(c["submission_url"])}" '
                f'target="_blank" rel="noopener">Submit Abstract<span class="btn-arrow" aria-hidden="true">↗</span>'
                f'<span class="visually-hidden"> (opens in a new tab)</span></a></p>')
    return f'<p class="closed-msg">{e(c["submission_closed_message"])}</p>'


def header_cta(c):
    if not c.get("submission_open", True):
        return ""
    return (f'<a class="header-cta" href="{e(c["submission_url"])}" target="_blank" rel="noopener">'
            f'Submit<span class="header-cta-long"> Abstract</span>'
            f'<span class="visually-hidden"> (opens in a new tab)</span></a>')


def deadline_note(c):
    n = c.get("deadline_note", "").strip()
    return f' <span class="deadline-note">{e(n)}</span>' if n else ""


def announcements(c):
    items = [a for a in c.get("announcements", []) if a.get("text")]
    if not items:
        return ""
    lis = []
    for a in items:
        date = f'<span class="ann-date">{e(a["date"])}</span> ' if a.get("date") else ""
        text = e(a["text"])
        if a.get("link"):
            text = f'{text} <a href="{e(a["link"])}">{e(a.get("link_text") or "Read more")}</a>'
        lis.append(f"<li>{date}{text}</li>")
    return ('<section class="announcements" aria-labelledby="ann-title"><div class="wrap">'
            '<h2 id="ann-title" class="ann-title">Announcements</h2><ul>'
            + "".join(lis) + "</ul></div></section>")


def downloads(c):
    links = []
    if c.get("cfa_pdf"):
        links.append(f'<a href="{e(c["cfa_pdf"])}" download>Call for Abstracts (PDF)</a>')
    if c.get("brochure_pdf"):
        links.append(f'<a href="{e(c["brochure_pdf"])}" download>Conference brochure (PDF)</a>')
    if not links:
        return ""
    return '<p class="downloads"><span>Download:</span> ' + " · ".join(links) + "</p>"


def practical(c):
    p = c.get("practical_info", {})
    items = [("registration", "Registration"), ("travel", "Travel"), ("accommodation", "Accommodation")]
    if not any((p.get(k) or "").strip() for k, _ in items):
        # Nothing announced yet: one combined row instead of three identical ones
        return "<div><dt>Registration, travel &amp; accommodation</dt><dd>Details will be announced.</dd></div>"
    rows = []
    for key, label in items:
        txt = (p.get(key) or "").strip()
        rows.append(f"<div><dt>{label}</dt><dd>{e(txt) if txt else 'Details will be announced.'}</dd></div>")
    return "\n      ".join(rows)


def keynote_photo(c):
    if not c.get("keynote_photo"):
        return ('<div class="keynote-photo placeholder" role="img" aria-label="Photograph to be added">'
                '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="18.5"/>'
                '<circle cx="20" cy="20" r="11"/><circle cx="20" cy="20" r="2.6" class="dot"/></svg></div>')
    return portrait(c.get("keynote_photo"), "Sant Rajinder Singh Ji Maharaj",
                    "Sant Rajinder Singh Ji Maharaj", "keynote-photo", 480)


def scholarship_info(c):
    txt = (c.get("practical_info", {}).get("scholarships") or "").strip()
    return f"<p>{e(txt)}</p>" if txt else ""


def initials(name):
    parts = [p for p in re.split(r"[\s.]+", name) if p]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def portrait(src, name, alt, cls, size):
    if src:
        return (f'<img class="{cls}" src="{e(src)}" alt="{e(alt or name)}" '
                f'width="{size}" height="{size}" loading="lazy" decoding="async">')
    return (f'<div class="{cls} placeholder" role="img" aria-label="No photograph available">'
            f'<span aria-hidden="true">{e(initials(name))}</span></div>')


def speaker_portrait(s):
    """Circular portrait. Optional per-speaker tweaks in speakers.json:
    photo_position (CSS object-position, e.g. "50% 30%") and photo_zoom (e.g. 1.15)."""
    style = []
    if s.get("photo_position"):
        style.append(f'--pos: {s["photo_position"]}')
    if s.get("photo_zoom"):
        style.append(f'--zoom: {float(s["photo_zoom"])}')
    st = f' style="{e("; ".join(style))}"' if style else ""
    if s.get("photo"):
        inner = (f'<img src="{e(s["photo"])}" alt="{e(s.get("photo_alt") or s["name"])}" '
                 f'width="320" height="320" loading="lazy" decoding="async">')
        return f'<div class="sp-portrait"{st}><span class="sp-frame">{inner}</span></div>'
    return (f'<div class="sp-portrait placeholder" role="img" aria-label="No photograph available">'
            f'<span aria-hidden="true">{e(initials(s["name"]))}</span></div>')


def speaker_item(s):
    name = e(s["name"])
    if s.get("academic_title"):
        name = f'{e(s["academic_title"])} {name}'
    role = e(s.get("position") or "")
    # Cards show the short institutional form where one is given; the full name stays in the data.
    # A no-break space before the country keeps it from wrapping onto a line of its own.
    aff = ",\u00a0".join(e(x) for x in [s.get("affiliation_short") or s.get("affiliation", ""), s.get("country", "")] if x)
    t = (s.get("talk_title") or "").strip()
    # No placeholder on the card when there is no title yet (the programme still shows one).
    talk = (f'<p class="talk">{e(t)}</p>' if t
            else f'<p class="talk programme-role"><a href="{e(s.get("programme_link") or "#programme")}">{e(s["programme_role"])}</a></p>' if s.get("programme_role")
            else '')
    # Keep hyphenated names (e.g. S-VYASA) whole, and keep the middle dot on the designation's line.
    aff = re.sub(r"(\S+-\S+)", r'<span class="nowrap">\1</span>', aff)
    # A middle dot inside an affiliation stays at the end of its line, never the start of the next.
    aff = aff.replace(" · ", "\u00a0· ")
    meta = (f'<span class="sp-role">{role}</span><span class="sp-sep" aria-hidden="true">\u00a0· </span>' if role else "") + f'<span class="sp-aff">{aff}</span>'
    # Four rows shared across a grid row: portrait, name, designation · affiliation, talk title or role.
    # The title row (and its separator) is omitted when there is no title or role.
    return (f'<li class="speaker" id="speaker-{slug(s["name"])}">{speaker_portrait(s)}'
            f'<h4 class="sp-name">{name}</h4><p class="sp-meta">{meta}</p>{talk}</li>')


def speakers_html(data):
    sp = data["speakers"]
    for s in sp:
        if s.get("track") not in TRACKS:
            sys.exit(f"speakers.json: {s.get('name')!r} has track {s.get('track')!r}; use 1 or 2")
    out = []
    for n, title in TRACKS.items():
        group = sorted((s for s in sp if s["track"] == n),
                       key=lambda s: (s.get("sort_name") or s["name"].split()[-1]).lower())
        if group:
            body = '<ul class="speaker-grid">' + "".join(speaker_item(s) for s in group) + "</ul>"
        else:
            body = '<p class="tba-track">Invited speakers for this track will be announced soon.</p>'
        out.append(f'<div class="speaker-track"><h3 class="sp-track-title">'
                   f'<span class="sp-track-num">Track {n}</span> {e(title)}</h3>{body}</div>')
    out.append('<p class="more-soon">Additional speakers will be announced as confirmations are received.</p>')
    return "\n".join(out)


def committee_html(data):
    out = []
    for m in data["members"]:
        aff = ", ".join(x for x in [m.get("affiliation", ""), m.get("country", "")] if x)
        role = f'<p class="cm-role">{e(m["position"])}</p>' if m.get("position") else '<p class="cm-role"></p>'
        out.append(f'<li class="cm-member">{speaker_portrait(m)}<h3 class="cm-name">{e(m["name"])}</h3>'
                   f'{role}<p class="cm-aff">{e(aff)}</p></li>')
    return '<ul class="committee-grid">' + "".join(out) + "</ul>"


def venues_html(data):
    from urllib.parse import quote
    out = []
    for v in data["venues"]:
        rooms = ""
        if v.get("rooms"):
            rooms = '<ul class="vn-rooms">' + "".join(f"<li>{e(r)}</li>" for r in v["rooms"]) + "</ul>"
        note = f'<p class="vn-note">{e(v["note"])}</p>' if v.get("note") else ""
        site_note = f'<p class="vn-site-note">{e(v["site_note"])}</p>' if v.get("site_note") else ""
        src = f'https://maps.google.com/maps?q={quote(v["map_query"])}&z=16&output=embed'
        out.append(
            f'<article class="venue" id="venue-{e(v["id"])}">'
            f'<p class="vn-when"><span class="vn-dates">{e(v["dates"])}</span>{e(v["purpose"])}</p>'
            f'<h3 class="vn-name">{e(v["name"])}</h3>'
            f'<p class="vn-site"><strong>{e(v["site"])}</strong><br>{e(v["city"])}</p>'
            f'{site_note}{rooms}{note}'
            f'<div class="vn-map"><iframe src="{e(src)}" title="Map: {e(v["name"])}, {e(v["site"])}" '
            f'loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div>'
            f'<p class="vn-link"><a href="{e(v["map_link"])}" target="_blank" rel="noopener">Open in Google Maps'
            f'<span class="visually-hidden"> (opens in a new tab)</span></a></p></article>')
    return '<div class="venue-grid">' + "".join(out) + "</div>"


def slug(name):
    import unicodedata
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def check_programme(p, speakers):
    """Stop on malformed or overlapping slots, unknown talk speakers and sessions without
    exactly one chair; warn about gaps and about names that have no speaker profile."""
    def span(item, where):
        m = re.fullmatch(r"(\d\d):(\d\d)–(\d\d):(\d\d)", item.get("time", ""))
        if not m:
            sys.exit(f"programme.json: {where}: time must look like 09:00–09:20, got {item.get('time')!r}")
        h1, m1, h2, m2 = map(int, m.groups())
        if h1 * 60 + m1 >= h2 * 60 + m2:
            sys.exit(f"programme.json: {where}: slot {item['time']} ends before it starts")
        return h1 * 60 + m1, h2 * 60 + m2

    def walk(items, where, bounds=None):
        prev = bounds[0] if bounds else None
        for it in items:
            at = f"{where}, {it.get('time')}"
            a, b = span(it, at)
            if prev is not None and a < prev:
                sys.exit(f"programme.json: {at} overlaps the previous slot")
            if prev is not None and a > prev:
                print(f"WARNING programme.json: gap before {at}")
            prev = b
            if it["type"] == "session":
                if not isinstance(it.get("chair"), str) or not it["chair"].strip():
                    sys.exit(f"programme.json: {at}: a session needs exactly one chair")
                walk(it["items"], f"{where}, session {it['number']}", (a, b))
            if it["type"] == "talk" and it["speaker"] not in speakers:
                sys.exit(f"programme.json: {at}: {it['speaker']!r} is not in speakers.json")
            for n in [it.get("chair"), it.get("moderator"), it.get("facilitator"), *it.get("panellists", [])]:
                if n and n not in speakers:
                    print(f"WARNING programme.json: {n} has no speaker profile, so the name is not linked")
            own = (speakers.get(it.get("speaker")) or {}).get("talk_title", "")
            if it["type"] == "talk" and it.get("title") and it["title"] != own:
                print(f"WARNING programme.json: {at}: title differs from speakers.json ({it['speaker']})")
        if bounds and prev != bounds[1]:
            if prev > bounds[1]:
                sys.exit(f"programme.json: {where}: slots run past the end of the session")
            print(f"WARNING programme.json: {where}: slots end before the session does")

    for day in p["days"]:
        # Each track's day, together with the common sessions, must run without overlaps
        common = [x for b in day["blocks"] if b["type"] == "common" for x in b["items"]]
        tracks = [b for b in day["blocks"] if b["type"] == "track" and b["items"]]
        for label, own in [(f"Track {b['track']}", b["items"]) for b in tracks] or [("Common", [])]:
            walk(sorted(common + own, key=lambda x: x.get("time", "")), f"{day['date']}, {label}")


def programme_html(p, sp):
    speakers = {s["name"]: s for s in sp["speakers"]}
    check_programme(p, speakers)

    def person(name):
        if name in speakers:
            return f'<a class="pg-person" href="#speaker-{slug(name)}">{e(name)}</a>'
        if name == "Sant Rajinder Singh Ji Maharaj":
            return f'<a class="pg-person" href="#keynote">{e(name)}</a>'
        return f'<span class="pg-person">{e(name)}</span>'

    def row(it):
        kind = it["type"]
        time = f'<span class="pg-time">{e(it["time"])}</span>'
        if kind == "session":
            return (f'<li class="pg-session" id="programme-session-{it["number"]}"><div class="pg-session-head">'
                    f'<p class="pg-session-meta"><span class="pg-session-num">Session {it["number"]}</span>{time}</p>'
                    f'<h5>{e(it["title"])}</h5>'
                    f'<p class="pg-chair"><span class="pg-tag">Chair</span> {person(it["chair"])}</p></div>'
                    f'<ol class="pg-list">{"".join(row(x) for x in it["items"])}</ol></li>')
        if kind == "panel":
            who = "".join(f"<li>{person(n)}</li>" for n in it["panellists"])
            return (f'<li class="pg-panel" id="programme-panel"><p class="pg-session-meta"><span class="pg-session-num">Panel Discussion</span>'
                    f'{time}</p><h5>{e(it["title"])}</h5>'
                    f'<dl><div><dt>Moderator</dt><dd>{person(it["moderator"])}</dd></div>'
                    f'<div><dt>Panellists</dt><dd><ul>{who}</ul></dd></div></dl></li>')
        if kind == "talk":
            title = it.get("title") or speakers[it["speaker"]].get("talk_title", "")
            cell = (f'<span class="pg-talk-title">{e(title)}</span>' if title
                    else '<span class="pg-talk-title tba">Title to be announced</span>')
            body = f'{person(it["speaker"])}{cell}'
        else:
            body = f'<span class="pg-title">{e(it["title"])}</span>'
            if it.get("speaker"):
                body += person(it["speaker"])
            if it.get("facilitator"):
                body += f'<span><span class="pg-tag">Facilitator</span> {person(it["facilitator"])}</span>'
            if it.get("details"):
                body += f'<span class="pg-details">{e(it["details"])}</span>'
        return f'<li class="pg-row pg-{kind}">{time}<div class="pg-what">{body}</div></li>'

    def venue(v):
        if not v.get("venue"):
            return ""
        text = e(v["venue"])
        if v.get("venue_link"):
            text = f'<a href="{e(v["venue_link"])}">{text}</a>'
        if v.get("venue_note"):
            text += f' <span class="pg-venue-note">({e(v["venue_note"])})</span>'
        return f'<p class="pg-venue">{text}</p>'

    nav = "".join(f'<li><a href="#{e(d["id"])}"><span class="pg-nav-wd">{e(d["weekday"])}</span> {e(d["nav"])}</a></li>'
                  for d in p["days"])
    out = [f'<p class="pg-status">{e(p["status_note"])}</p>' if p.get("status_note") else "",
           f'<nav class="pg-nav" aria-label="Programme days"><ul>{nav}</ul>'
           '<button type="button" class="pg-print">Print programme</button></nav>']
    for day in p["days"]:
        blocks, jumps = [], []
        for bl in day["blocks"]:
            if bl["type"] == "track":
                n, tr = bl["track"], p["tracks"][str(bl["track"])]
                bid = f'{day["id"]}-track-{n}'
                jumps.append(f'<a href="#{e(bid)}">Track {n}</a>')
                formats = "".join(f"<li>{e(x)}</li>" for x in tr.get("formats", [])) if bl["items"] else ""
                head = (f'<p class="pg-badge">Track {n}</p><h4>{e(tr["title"])}</h4>{venue(tr)}'
                        + (f'<ul class="pg-formats">{formats}</ul>' if formats else ""))
                cls = f"pg-track-{n}"
            else:
                bid, cls = f'{day["id"]}-{bl["id"]}', "pg-common"
                if len(day["blocks"]) > 1:
                    jumps.append(f'<a href="#{e(bid)}">{e(bl.get("nav") or bl["title"])}</a>')
                head = (f'<p class="pg-badge">Common programme for both tracks</p><h4>{e(bl["title"])}</h4>{venue(bl)}')
            body = f'<ol class="pg-list">{"".join(row(x) for x in bl["items"])}</ol>' if bl["items"] else ""
            if bl.get("tba"):
                body += f'<p class="pg-tba">{e(bl["tba"])}</p>'
            blocks.append(f'<section class="pg-block {cls}" id="{e(bid)}"><header class="pg-block-head">{head}</header>{body}</section>')
        jump = f'<p class="pg-jump">{"".join(jumps)}</p>' if jumps else ""
        out.append(f'<article class="pg-day" id="{e(day["id"])}"><header class="pg-day-head"><h3>'
                   f'<span class="day-wd">{e(day["weekday"])}</span>{e(day["date"])}</h3>{jump}</header>'
                   f'{"".join(blocks)}</article>')
    return "\n".join(out)


def jsonld(c, venues=None):
    data = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": c["conference_title"],
        "startDate": c["start_date_iso"],
        "endDate": c["end_date_iso"],
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "eventStatus": "https://schema.org/EventScheduled",
        "location": [
            {"@type": "Place", "name": f'{v["name"]}, {v["site"]}',
             "address": {"@type": "PostalAddress", "addressLocality": "Chennai",
                         "addressRegion": "Tamil Nadu", "addressCountry": "IN"},
             "geo": {"@type": "GeoCoordinates", "latitude": float(v["map_query"].split(",")[0]),
                     "longitude": float(v["map_query"].split(",")[1])}}
            for v in (venues or {}).get("venues", [])],
        "organizer": {"@type": "Organization", "name": c["host_centre"], "url": c["centre_website"]},
        "url": c["site_url"],
        "description": f'{c["dates_display"]}, {c["venue_short"]}. Call for Abstracts; deadline {c["abstract_deadline"]}.',
    }
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")


def main():
    c = load("config.json")
    sp = load("speakers.json")
    pg = load("programme.json")
    cm = load("committee.json")
    vn = load("venues.json")
    tpl = (ROOT / "src" / "index.template.html").read_text(encoding="utf-8")

    blocks = {
        "submit_button": submit_button(c),
        "header_cta": header_cta(c),
        "deadline_note": deadline_note(c),
        "announcements": announcements(c),
        "downloads": downloads(c),
        "practical": practical(c),
        "scholarship_info": scholarship_info(c),
        "keynote_photo": keynote_photo(c),
        "speakers": speakers_html(sp),
        "jsonld": jsonld(c, vn),
        "committee": committee_html(cm),
        "venues": venues_html(vn),
        "programme": programme_html(pg, sp),
    }

    def sub_block(m):
        return blocks[m.group(1)]

    def sub_value(m):
        key = m.group(1)
        if key not in c:
            sys.exit(f"Template uses {{{{{key}}}}} but content/config.json has no '{key}'")
        return e(str(c[key]))

    page = re.sub(r"\{\{>(\w+)\}\}", sub_block, tpl)
    page = re.sub(r"\{\{(\w+)\}\}", sub_value, page)
    leftover = re.findall(r"\{\{.*?\}\}", page)
    if leftover:
        sys.exit(f"Unreplaced placeholders: {leftover}")

    # Cache-busting: version CSS/JS links by content hash so browsers fetch updates
    import hashlib
    for asset in ("assets/css/style.css", "assets/js/main.js"):
        h = hashlib.sha1((ROOT / asset).read_bytes()).hexdigest()[:8]
        page = page.replace(f'"{asset}"', f'"{asset}?v={h}"')
    og = "assets/img/og-image.png"  # social preview; its URL is absolute
    h = hashlib.sha1((ROOT / og).read_bytes()).hexdigest()[:8]
    page = page.replace(f'{og}"', f'{og}?v={h}"')

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "index.html").write_text(page, encoding="utf-8")
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "downloads").exists():
        shutil.copytree(ROOT / "downloads", OUT / "downloads")
    (OUT / ".nojekyll").write_text("")
    print(f"Built {OUT / 'index.html'}  ({len(sp['speakers'])} speakers)")


if __name__ == "__main__":
    main()
