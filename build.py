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
    return f' <span class="deadline-note">({e(n)})</span>' if n else ""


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
    aff = ", ".join(x for x in [s.get("affiliation", ""), s.get("country", "")] if x)
    t = (s.get("talk_title") or "").strip()
    talk = (f'<p class="talk">{e(t)}</p>' if t
            else '<p class="talk tba">Title to be announced</p>')
    # Five rows shared across a grid row: portrait, name, designation, affiliation, title
    return (f'<li class="speaker">{speaker_portrait(s)}'
            f'<h4 class="sp-name">{name}</h4><p class="sp-role">{role}</p>'
            f'<p class="sp-aff">{e(aff)}</p>{talk}</li>')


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


def programme_html(p):
    rooms = {r["id"]: r for r in p["rooms"]}

    def timed(item, cls):
        t = f'<span class="pg-time">{e(item["time"])}</span>' if item.get("time") else ""
        d = f'<p class="pg-details">{e(item["details"])}</p>' if item.get("details") else ""
        return t, d

    def session(sn):
        t, d = timed(sn, "s")
        chair = f'<p class="pg-chair">Chair: {e(sn["chair"])}</p>' if sn.get("chair") else ""
        talks = ""
        if sn.get("talks"):
            talks = '<ul class="pg-talks">' + "".join(
                f'<li>{"<span class=pg-time>" + e(k["time"]) + "</span> " if k.get("time") else ""}'
                f'<span class="pg-speaker">{e(k.get("speaker", ""))}</span>'
                f'{" — <i>" + e(k["title"]) + "</i>" if k.get("title") else ""}</li>' for k in sn["talks"]) + "</ul>"
        return f'<li class="pg-session">{t}<span class="pg-title">{e(sn["title"])}</span>{chair}{d}{talks}</li>'

    def activity(it):
        t, d = timed(it, "a")
        return f'<li>{t}<span class="pg-title">{e(it["title"])}</span>{d}</li>'

    out = [f'<p class="pg-status">{e(p["status_note"])}</p>'
           if p.get("status_note") else ""]
    out.append('<ol class="pg-days">')
    for day in p["days"]:
        hours = f'<p class="pg-hours">{e(day["hours"])}</p>' if day.get("hours") else ""
        if day.get("venue"):
            hours += f'<p class="pg-venue"><a href="#venues">{e(day["venue"])}</a></p>'
        parts = [f'<li class="pg-day"><header class="pg-day-head"><p class="pg-date">'
                 f'<span class="day-wd">{e(day["weekday"])}</span>{e(day["date"])}</p>'
                 f'<p class="pg-label">{e(day["label"])}</p>{hours}</header><div class="pg-day-body">']
        if day.get("rooms"):
            parts.append('<div class="pg-rooms">')
            for rid, rd in day["rooms"].items():
                r = rooms[rid]
                note = f'<p class="pg-room-note">{e(r["note"])}</p>' if r.get("note") else ""
                body = ""
                if rd.get("sessions"):
                    body += '<ol class="pg-sessions">' + "".join(session(x) for x in rd["sessions"]) + "</ol>"
                if rd.get("tba"):
                    body += f'<p class="pg-tba">{e(rd["tba"])}</p>'
                parts.append(f'<section class="pg-room" aria-label="{e(r["name"])}"><h4 class="pg-room-name">'
                             f'{e(r["name"])}<span>Parallel session</span></h4><p class="pg-room-sub">{e(r["subtitle"])}</p>'
                             f'{note}{body}</section>')
            parts.append("</div>")
        if day.get("common"):
            heading = "For all participants" if day.get("rooms") else "Common programme for all tracks"
            parts.append(f'<section class="pg-common" aria-label="{heading}"><h4>{heading}</h4><ul>'
                         + "".join(activity(x) for x in day["common"]) + "</ul></section>")
        parts.append("</div></li>")
        out.append("".join(parts))
    out.append("</ol>")
    if p.get("notes"):
        out.append('<ul class="pg-notes">' + "".join(f"<li>{e(n)}</li>" for n in p["notes"]) + "</ul>")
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
        "programme": programme_html(pg),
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
