# Contributing to the Opportunities List

Thank you for helping students and young professionals find opportunities! There are two ways to contribute.

## Option 1: No GitHub knowledge needed

Fill in the form: **[Submit an opportunity](https://github.com/SaadiyahCodes/uae-intl-opportunities/issues/new?template=submit-opportunity.yml)** (needs a free GitHub account).
The maintainer will review and add it. Spotted a dead link or a wrong deadline? Open an issue the same way and say what's wrong.

## Option 2: Add it yourself with a pull request

1. Fork the repo and create a branch.
2. Edit **`data.json` only**. Never edit `README.md`, `index.md` or `CLOSED.md`, they are generated automatically and your changes would be overwritten.
3. Add your entry to the `"opportunities"` list (format below).
4. Open a pull request. A check runs automatically and tells you in plain language if something is wrong.
5. Once merged, the README and website update on their own.

You can also check your entry locally before opening the PR: `python generate_readme.py --dry-run`

## Entry format

```json
{
  "name": "Kode With Klossy",
  "url": "https://www.kodewithklossy.com/camp",
  "fields": ["Tech/AI"],
  "levels": ["high-school"],
  "type": "Fellowship / Program",
  "cost": "Unknown",
  "location": "Remote/Onsite",
  "ageNote": "13-18",
  "deadline": null,
  "deadlineNote": "TBD (Spring 2027)",
  "recurring": true
}
```

### Required

| Key | What to put |
| --- | --- |
| `name` | The program's name |
| `url` | Official page or application form. Use the clean link, without `?utm_...` tracking bits |
| `fields` | One or more of: `Tech/AI`, `Product`, `Finance/Business`, `Marketing/Media`, `Leadership/Policy`, `Science/Health`, `Sustainability`, `Social Impact`, `Multi-field` |
| `levels` | One or more of: `high-school`, `early-uni`, `advanced-uni`, `professional` (see below) |
| `type` | One of: `Volunteer`, `Job / Internship`, `Fellowship / Program`, `Competition`, `Research`, `Certificate / Course` |
| `location` | e.g. `Dubai`, `UAE`, `Remote`, `Global`, `Online` |
| `deadline` | A date written `YYYY-MM-DD` (e.g. `2027-03-15`), or `null` if there isn't one |

### Optional

| Key | What to put |
| --- | --- |
| `cost` | `Free`, `Paid`, `Stipend`, `Varies` or `Unknown` |
| `ageNote` | Eligibility in words, e.g. `13-18`, `18+`, `Women only` |
| `rolling` | `true` if you can apply any time |
| `deadlineNote` | Extra deadline info, e.g. `Event runs 15-19 April` |
| `recurring` | `true` if it runs every year |
| `typicalMonth` | If recurring: the month it usually happens, e.g. `"March"` |
| `lastVerified` | The date you last checked the link, `YYYY-MM-DD` |

If `deadline` is `null`, add `"rolling": true` or a `deadlineNote` so readers know why.

### Levels

| Shown on the site as | Who it suits | Examples |
| --- | --- | --- |
| `HS` = `high-school` | School students | MUN, student orgs, Kode With Klossy |
| `UNI` = `early-uni` | Freshers / first and second years | Fellowships, hackathons, unpaid internships, Develop for Good |
| `GRAD` = `advanced-uni` | Upper-year students, recent grads | Research programs, competitive internships |
| `PROF` = `professional` | Working professionals | Professional certifications, jobs |

An opportunity can have more than one level. When unsure, pick the ones that fit and mention eligibility in `ageNote`.

## What gets approved

- The link works and goes to the official page
- Any fees are stated (or `cost` is `Unknown`). Pay-to-apply schemes won't be added
- It is not already on the list
- Expired opportunities are moved to the archive automatically, so you don't need to remove them

Questions? Reach out on [LinkedIn](https://www.linkedin.com/in/saadiyah-asif/).