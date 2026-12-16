#!/usr/bin/env python3
"""Shared constants + validation for data.json.

Edit the lists below to add a new field / level / type. Everything else
(README, validation) picks the change up automatically.

Check your data by hand any time:
    python opp_schema.py
"""
import json
import re
import sys
from datetime import date
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SCHEMA_VERSION = 2

# name -> emoji. Order here = order of the folders on the page.
FIELDS = {
    "Tech/AI": "💻",
    "Product": "🧭",
    "Finance/Business": "💼",
    "Marketing/Media": "🎨",
    "Leadership/Policy": "🏛️",
    "Science/Health": "🔬",
    "Sustainability": "🌱",
    "Social Impact": "🤝",
    "Multi-field": "🧩",
}

# key -> (short code shown in the table, label). Order = order in the Level column.
LEVELS = {
    "high-school": ("HS", "High school"),
    "early-uni": ("UNI", "Early university"),
    "advanced-uni": ("GRAD", "Advanced uni / recent grad"),
    "professional": ("PROF", "Professional"),
}

TYPES = [
    "Volunteer",
    "Job / Internship",
    "Fellowship / Program",
    "Competition",
    "Research",
    "Certificate / Course",
]

COSTS = ["Free", "Paid", "Stipend", "Varies", "Unknown"]

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

REQUIRED = ["name", "url", "fields", "levels", "type", "location", "deadline"]
OPTIONAL = [
    "cost", "ageNote", "rolling", "deadlineNote",
    "recurring", "typicalMonth", "lastVerified",
]
TOP_LEVEL = {"schemaVersion", "opportunities", "educationResources", "peopleCommunities"}

# ---------------------------------------------------------------- URL helpers
TRACKING_PREFIXES = ("utm_", "msdynmkt_")
TRACKING_PARAMS = {"fbclid", "gclid", "igshid", "mc_cid", "mc_eid", "int_campaign"}


def _is_tracking(name):
    name = name.lower()
    return name in TRACKING_PARAMS or name.startswith(TRACKING_PREFIXES)


def clean_url(url):
    """Remove tracking parameters. Returns the URL untouched if there are none."""
    url = url.strip()
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    kept = [(k, v) for k, v in pairs if not _is_tracking(k)]
    frag_name = parts.fragment.split("=")[0]
    drop_fragment = bool(parts.fragment) and _is_tracking(frag_name)
    if len(kept) == len(pairs) and not drop_fragment:
        return url
    return urlunsplit((
        parts.scheme, parts.netloc, parts.path, urlencode(kept),
        "" if drop_fragment else parts.fragment,
    ))


def url_key(url):
    """Normalised form used to spot duplicates."""
    parts = urlsplit(clean_url(url))
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    key = host + parts.path.rstrip("/")
    return key + ("?" + parts.query if parts.query else "")


# --------------------------------------------------------------- date helpers
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_iso_date(value):
    """'2027-03-15' -> date, anything else -> None."""
    if not isinstance(value, str) or not _ISO.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


# ----------------------------------------------------------------- file helper
def load_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if default is not None:
            return default
        print(f"error: {path} not found")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"error: {path} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}")
        print("       Tip: look for a missing comma, a missing quote, or a trailing comma.")
        sys.exit(1)


# ------------------------------------------------------------------ validation
def _check_opportunity(o, label, errors, warnings, today, closed=False, warn_expired=True):
    if not isinstance(o, dict):
        errors.append(f"{label}: must be an object")
        return None
    label = f'{label} "{o.get("name", "?")}"'
    allowed = set(REQUIRED) | set(OPTIONAL) | ({"closedDate"} if closed else set())

    for key in o:
        if key not in allowed:
            errors.append(f'{label}: unknown key "{key}" (typo?)')
    for key in REQUIRED:
        if key not in o:
            errors.append(f'{label}: missing "{key}"')

    for key in ("name", "location"):
        if key in o and (not isinstance(o[key], str) or not o[key].strip()):
            errors.append(f'{label}: "{key}" must be non-empty text')

    url = o.get("url")
    if "url" in o:
        if not isinstance(url, str) or not re.match(r"^https?://\S+$", url):
            errors.append(f'{label}: "url" must start with http:// or https://')
            url = None
        elif clean_url(url) != url:
            warnings.append(f"{label}: URL has tracking parameters, use {clean_url(url)}")

    for key, allowed_values in (("fields", list(FIELDS)), ("levels", list(LEVELS))):
        if key in o:
            v = o[key]
            if not isinstance(v, list) or not v:
                errors.append(f'{label}: "{key}" must be a non-empty list')
            else:
                for item in v:
                    if item not in allowed_values:
                        errors.append(f'{label}: "{item}" is not a valid {key[:-1]}. Choose from: {", ".join(allowed_values)}')
                if len(set(v)) != len(v):
                    errors.append(f'{label}: "{key}" has duplicates')

    if "type" in o and o["type"] not in TYPES:
        errors.append(f'{label}: type "{o["type"]}" is not valid. Choose from: {", ".join(TYPES)}')
    if "cost" in o and o["cost"] not in COSTS:
        errors.append(f'{label}: cost "{o["cost"]}" is not valid. Choose from: {", ".join(COSTS)}')

    deadline = o.get("deadline")
    d = None
    if "deadline" in o and deadline is not None:
        d = parse_iso_date(deadline)
        if d is None:
            errors.append(f'{label}: deadline must be YYYY-MM-DD (e.g. 2027-03-15) or null, got "{deadline}"')

    for key in ("rolling", "recurring"):
        if key in o and not isinstance(o[key], bool):
            errors.append(f'{label}: "{key}" must be true or false')
    if "typicalMonth" in o and o["typicalMonth"] not in MONTHS:
        errors.append(f'{label}: typicalMonth must be a full month name like "March"')
    for key in ("ageNote", "deadlineNote"):
        if key in o and not isinstance(o[key], str):
            errors.append(f'{label}: "{key}" must be text')
    for key in ("lastVerified", "closedDate"):
        if key in o and parse_iso_date(o[key]) is None:
            errors.append(f'{label}: "{key}" must be YYYY-MM-DD')
    if closed and "closedDate" not in o:
        errors.append(f'{label}: missing "closedDate"')

    if not closed:
        if "deadline" in o and deadline is None and not (
            o.get("rolling") or o.get("deadlineNote") or o.get("recurring")
        ):
            warnings.append(f'{label}: no deadline info. Add "rolling": true or a "deadlineNote".')
        if d and d < today and warn_expired:
            warnings.append(f"{label}: deadline {deadline} has passed, it will be moved to the archive.")
    return url


def _check_links(items, name, errors):
    if not isinstance(items, list):
        errors.append(f'"{name}" must be a list')
        return
    for i, item in enumerate(items):
        label = f'{name}[{i}] "{item.get("name", "?") if isinstance(item, dict) else "?"}"'
        if not isinstance(item, dict):
            errors.append(f"{label}: must be an object")
            continue
        for key in ("name", "url", "description"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f'{label}: missing "{key}"')
        extra = set(item) - {"name", "url", "description"}
        for key in sorted(extra):
            errors.append(f'{label}: unknown key "{key}"')


def validate(data, closed=None, today=None, warn_expired=True):
    """Returns (errors, warnings). Errors block the build, warnings are advice."""
    errors, warnings = [], []
    today = today or date.today()

    if not isinstance(data, dict):
        return ["data.json must be a JSON object"], []
    if "categories" in data or "closingSoon" in data:
        return ['data.json is still in the old format ("categories"). Replace it with the new-format data.json.'], []
    for key in sorted(set(data) - TOP_LEVEL):
        errors.append(f'data.json: unknown top-level key "{key}"')

    opps = data.get("opportunities")
    if not isinstance(opps, list):
        errors.append('data.json: "opportunities" must be a list')
        opps = []

    seen = {}
    for i, o in enumerate(opps):
        url = _check_opportunity(o, f"opportunities[{i}]", errors, warnings, today, warn_expired=warn_expired)
        if url:
            key = url_key(url)
            if key in seen:
                errors.append(f'opportunities[{i}] "{o.get("name")}": duplicate of "{seen[key]}" (same URL)')
            else:
                seen[key] = o.get("name")

    _check_links(data.get("educationResources", []), "educationResources", errors)
    _check_links(data.get("peopleCommunities", []), "peopleCommunities", errors)

    for i, o in enumerate(closed or []):
        _check_opportunity(o, f"closed[{i}]", errors, warnings, today, closed=True)
    return errors, warnings


def main(argv):
    data = load_json(argv[1] if len(argv) > 1 else "data.json")
    closed = load_json(argv[2] if len(argv) > 2 else "closed_opportunities.json", default=[])
    errors, warnings = validate(data, closed)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("ERROR:  ", e)
    n = len(data.get("opportunities", [])) if isinstance(data, dict) else 0
    if errors:
        print(f"\n{len(errors)} error(s). Fix them and run again.")
        return 1
    print(f"OK: {n} active opportunities, {len(closed)} closed, {len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))