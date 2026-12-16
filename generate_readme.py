#!/usr/bin/env python3
"""Builds README.md, index.md and CLOSED.md from data.json.

    python generate_readme.py                      normal run (also archives expired entries)
    python generate_readme.py --dry-run            validate + build in memory, write nothing
    python generate_readme.py --today 2027-03-01   pretend it is another day (for testing)
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import opp_schema as schema
from opp_schema import FIELDS, LEVELS, MONTHS

CLOSING_SOON_DAYS = 30
TABLE_MARKERS = ("<!-- AUTO-GENERATED-TABLES-START -->", "<!-- AUTO-GENERATED-TABLES-END -->")
CLOSED_MARKERS = ("<!-- AUTO-GENERATED-CONTENT-START -->", "<!-- AUTO-GENERATED-CONTENT-END -->")


# ------------------------------------------------------------------ helpers
def esc(text):
    """Make text safe inside a markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def link(name, url):
    return f"[{esc(name)}]({url.replace('(', '%28').replace(')', '%29')})"


def deadline_of(o):
    return schema.parse_iso_date(o.get("deadline"))


def fmt_date(d):
    return f"{d.day} {d.strftime('%b %Y')}"


def sort_key(o):
    d = deadline_of(o)
    return (d is None, d or date.max, o["name"].lower())


def level_cell(o):
    codes = " · ".join(f"`{LEVELS[k][0]}`" for k in LEVELS if k in o["levels"])
    age = o.get("ageNote")
    return f"{codes}<br><sub>{esc(age)}</sub>" if age else codes


def deadline_cell(o):
    d = deadline_of(o)
    if d:
        main = fmt_date(d)
    elif o.get("rolling"):
        main = "Rolling"
    elif o.get("recurring") and o.get("typicalMonth"):
        main = f"Usually {o['typicalMonth']}"
    else:
        main = "—"
    note = o.get("deadlineNote")
    if not note:
        return main
    return esc(note) if main == "—" else f"{main}<br><sub>{esc(note)}</sub>"


def table(headers, rows):
    out = "| " + " | ".join(headers) + " |\n"
    out += "| " + " | ".join(["-------"] * len(headers)) + " |\n"
    for row in rows:
        out += "| " + " | ".join(row) + " |\n"
    return out


def opp_table(items):
    rows = []
    for o in items:
        cost = o.get("cost", "Unknown")
        rows.append([
            link(o["name"], o["url"]),
            level_cell(o),
            esc(o["type"]),
            "—" if cost == "Unknown" else esc(cost),
            esc(o["location"]),
            deadline_cell(o),
        ])
    return table(["Name", "Level", "Type", "Cost", "Location", "Deadline"], rows)


def details(title, count, body, open_=False):
    flag = " open" if open_ else ""
    return (f'<details markdown="1"{flag}>\n<summary><b>{title}</b> ({count})</summary>\n\n'
            f"{body}\n</details>\n")


# ---------------------------------------------------------- archive handling
def dedupe_closed(items):
    """One row per program (same URL): keep the most recent closure."""
    best = {}
    for o in items:
        k = schema.url_key(o["url"])
        if k not in best or o["closedDate"] > best[k]["closedDate"]:
            best[k] = o
    return sorted(best.values(), key=lambda o: (o["closedDate"], o["name"].lower()), reverse=True)


def auto_close(data, closed, today):
    keep, moved = [], []
    for o in data["opportunities"]:
        d = deadline_of(o)
        if d and d < today:
            moved.append({**o, "closedDate": d.isoformat()})
        else:
            keep.append(o)
    data["opportunities"] = keep
    return moved, dedupe_closed(closed + moved)


# ------------------------------------------------------------- page content
def build_tables(data, today):
    opps = data["opportunities"]
    parts = []

    legend = " · ".join(f"`{code}` {label}" for code, label in LEVELS.values())
    parts.append(f"**Level guide:** {legend}\n")
    parts.append(f"_{len(opps)} active opportunities. Open a folder below to browse by field._\n")

    cutoff = today + timedelta(days=CLOSING_SOON_DAYS)
    soon = sorted((o for o in opps if deadline_of(o) and deadline_of(o) <= cutoff), key=sort_key)
    if soon:
        parts.append(f"## ❗ Closing soon (next {CLOSING_SOON_DAYS} days)\n\n{opp_table(soon)}\n")

    parts.append("## Browse by field\n")
    for field, emoji in FIELDS.items():
        items = sorted((o for o in opps if field in o["fields"]), key=sort_key)
        if items:
            parts.append(details(f"{emoji} {field}", len(items), opp_table(items)))

    for key, title in (("educationResources", "💎 Education Resources"),
                       ("peopleCommunities", "🌐 People / Communities / Job Boards")):
        items = data.get(key, [])
        if items:
            body = "".join(f"- {link(i['name'], i['url'])}: {i['description']}\n" for i in items)
            parts.append(details(title, len(items), body))

    return "\n".join(parts)


def month_distance(o, today):
    tm = o.get("typicalMonth")
    if tm not in MONTHS:
        return 99
    return (MONTHS.index(tm) + 1 - today.month) % 12


def closed_table(items, annual):
    rows = []
    for o in items:
        row = [link(o["name"], o["url"]), esc(o["type"]), esc(o["location"])]
        if annual:
            row.append(esc(o.get("typicalMonth", "—")))
        row.append(o["closedDate"])
        rows.append(row)
    headers = ["Name", "Type", "Location"] + (["Usually around"] if annual else []) + ["Last closed"]
    return table(headers, rows)


def build_closed(closed, today):
    if not closed:
        return "_No closed opportunities yet._\n"
    annual = sorted((o for o in closed if o.get("recurring")), key=lambda o: month_distance(o, today))
    rest = [o for o in closed if not o.get("recurring")]
    parts = []
    if annual:
        parts.append("## 🔁 Runs every year, watch for these\n\n_Sorted by which comes up next._\n\n"
                     + closed_table(annual, True))
    if rest:
        parts.append("## Other closed opportunities\n\n" + closed_table(rest, False))
    return "\n---\n\n".join(parts)


def insert_generated(template, content, markers):
    start, end = markers
    if start not in template or end not in template:
        sys.exit(f"error: template is missing the markers {start} / {end}")
    i = template.index(start) + len(start)
    j = template.index(end)
    return template[:i] + "\n\n" + content.strip() + "\n\n" + template[j:]


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="check and build, but write nothing")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD")
    args = ap.parse_args()
    today = date.fromisoformat(args.today) if args.today else date.today()

    data = schema.load_json("data.json")
    closed = schema.load_json("closed_opportunities.json", default=[])

    errors, warnings = schema.validate(data, closed, today, warn_expired=args.dry_run)
    for w in warnings:
        print("warning:", w)
    if errors:
        for e in errors:
            print("ERROR:  ", e)
        sys.exit(f"\n{len(errors)} error(s) in the data files. Nothing was generated.")

    moved, new_closed = auto_close(data, closed, today)
    for o in moved:
        print(f"archived: {o['name']} (deadline {o['deadline']})")

    tables = build_tables(data, today)
    closed_md = build_closed(new_closed, today)

    read = lambda p: Path(p).read_text(encoding="utf-8")
    index_md = insert_generated(read("index_template.md"), tables, TABLE_MARKERS)
    readme_md = insert_generated(read("README_template.md"), tables, TABLE_MARKERS)
    closed_page = insert_generated(read("CLOSED_template.md"), closed_md, CLOSED_MARKERS)

    if args.dry_run:
        print(f"dry run OK: {len(data['opportunities'])} active, {len(new_closed)} closed, "
              f"{len(moved)} would be archived.")
        return

    if moved or new_closed != closed:
        write_json("data.json", data)
        write_json("closed_opportunities.json", new_closed)
    Path("index.md").write_text(index_md, encoding="utf-8")
    Path("README.md").write_text(readme_md, encoding="utf-8")
    Path("CLOSED.md").write_text(closed_page, encoding="utf-8")
    print("index.md, README.md and CLOSED.md generated.")


if __name__ == "__main__":
    main()