#!/usr/bin/env python3
"""Check content.json before building. Fails (exit 1) on mistakes that would break the
page; prints warnings for things that are probably unintended.

Usage: python scripts/validate_content.py [site/content.json]
On GitHub Actions the messages also appear as annotations on the file.
"""
import json, os, re, sys

path = sys.argv[1] if len(sys.argv) > 1 else "site/content.json"
GH = os.environ.get("GITHUB_ACTIONS") == "true"
errors, warns = [], []

def err(m): errors.append(m); print(f"::error file={path}::{m}" if GH else f"  ERROR  {m}")
def warn(m): warns.append(m); print(f"::warning file={path}::{m}" if GH else f"  warn   {m}")

try:
    c = json.load(open(path, encoding="utf-8"))
except json.JSONDecodeError as e:
    err(f"Not valid JSON: {e.msg} at line {e.lineno}, column {e.colno}. Usual causes: a missing comma, a trailing comma, or an unescaped \" inside text.")
    sys.exit(1)

SECTIONS = {"story", "habits", "ai", "skills", "work", "systems", "experience", "learning", "achievements", "contact"}
KNOWN = SECTIONS | {"meta", "person", "nav", "hero", "marquee", "about", "footer"}
for k in c:
    if k not in KNOWN: warn(f'Unknown top-level key "{k}" (ignored by the site). Typo?')

def need(obj, key, where):
    if not isinstance(obj, dict) or not obj.get(key): err(f'{where}.{key} is missing or empty'); return False
    return True

def heading(sec):
    h = c.get(sec, {}).get("heading")
    if not (isinstance(h, list) and len(h) == 2 and all(isinstance(x, str) and x for x in h)):
        err(f'{sec}.heading must be two strings, e.g. ["Things I\'ve", "built."]')

need(c.get("person", {}), "name", "person"); need(c.get("hero", {}), "titleLines", "hero")
tl = c.get("hero", {}).get("titleLines", [])
if not (isinstance(tl, list) and 1 <= len(tl) <= 3): err("hero.titleLines must be a list of 1-3 short lines")
need(c.get("about", {}), "paragraphs", "about")
for l in c.get("person", {}).get("links", []):
    if not re.match(r"^(https?://|mailto:)", l.get("url", "")): err(f'person.links: "{l.get("label")}" needs a url starting with https://')
if not c.get("person", {}).get("email"): warn("person.email is empty: the contact section has no address")

for s in SECTIONS & set(c):
    if s != "contact" or "heading" in c[s]: heading(s)

if "skills" in c:
    cats = [x[0] for x in c["skills"].get("categories", [])]
    if not cats or cats[0] != "all": err('skills.categories must start with ["all","All"]')
    seen = {}
    for i, it in enumerate(c["skills"].get("items", [])):
        w = f'skills.items[{i}] ({it.get("name","?")})'
        for k in ("sym", "name", "cat"):
            if not it.get(k): err(f"{w}: missing {k}")
        if it.get("cat") not in cats: err(f'{w}: cat "{it.get("cat")}" is not in skills.categories')
        if len(it.get("sym", "")) > 2: warn(f'{w}: sym "{it.get("sym")}" is longer than 2 characters and will look cramped')
        if it.get("sym") in seen: warn(f'{w}: sym "{it.get("sym")}" is already used by {seen[it["sym"]]}')
        seen[it.get("sym")] = it.get("name")
    if len(c["skills"].get("items", [])) > 70: warn("More than 70 skills: the periodic table gets crowded")

if "work" in c:
    for i, p in enumerate(c["work"].get("projects", [])):
        w = f'work.projects[{i}]'
        for k in ("title", "description"):
            if not p.get(k): err(f"{w}: missing {k}")
        if not 1 <= len(p.get("points", [])) <= 5: warn(f'{w} ({p.get("title")}): aim for 2-4 points')
    if not c["work"].get("projects"): err("work.projects is empty (delete the work key to hide the section)")

if "experience" in c:
    for i, x in enumerate(c["experience"].get("items", [])):
        for k in ("year", "role", "org"):
            if not x.get(k): err(f"experience.items[{i}]: missing {k}")

if "achievements" in c:
    for i, a in enumerate(c["achievements"].get("items", [])):
        if "big" not in a and not isinstance(a.get("value"), (int, float)):
            err(f'achievements.items[{i}]: needs either "big" (text) or a numeric "value"')
        if not a.get("title"): err(f"achievements.items[{i}]: missing title")

STOP_KINDS = {"request", "route", "queue", "retry", "breaker", "watch", "settled"}
if "story" in c:
    stops = c["story"].get("stops", [])
    if len(stops) < 2: err("story.stops needs at least 2 stops (delete the story key to hide the section)")
    if len(stops) > 9: warn("story.stops has more than 9 stops: the scroll gets long")
    for i, st in enumerate(stops):
        for k in ("station", "status", "title", "text"):
            if not st.get(k): err(f"story.stops[{i}]: missing {k}")
        if st.get("kind") not in STOP_KINDS: warn(f'story.stops[{i}] ({st.get("station")}): kind "{st.get("kind")}" has no drawing; use one of {sorted(STOP_KINDS)}')
        if len(st.get("say", "")) > 32: warn(f'story.stops[{i}]: "say" is long for a speech bubble ({len(st["say"])} chars)')

if "habits" in c:
    for i, h in enumerate(c["habits"].get("items", [])):
        for k in ("title", "text"):
            if not h.get(k): err(f"habits.items[{i}]: missing {k}")

for i, s_ in enumerate(c.get("hero", {}).get("stats", [])):
    if not isinstance(s_.get("value"), (int, float)): err(f"hero.stats[{i}]: value must be a number")
    if not s_.get("label"): err(f"hero.stats[{i}]: missing label")

if "systems" in c:
    for i, s in enumerate(c["systems"].get("items", [])):
        if not (2 <= len(s.get("nodes", [])) <= 8): warn(f'systems.items[{i}] ({s.get("name")}): use 4-6 nodes')

for k, v in c.get("nav", {}).items():
    if k not in c and k != "contact": warn(f'nav.{k} points to a section that does not exist')

for i, l in enumerate(c.get("meta", {}).get("langs", []) or []):
    if not l.get("code") or "label" not in l: err(f"meta.langs[{i}] needs code and label")
    p_ = l.get("path", "")
    if p_ and not p_.endswith("/"): err(f'meta.langs[{i}].path "{p_}" must end with / (or be "" for the main page)')
    if p_ and not os.path.exists(os.path.join(os.path.dirname(path) or ".", f'content.{p_.strip("/")}.json')):
        warn(f'meta.langs lists "{l.get("code")}" but {os.path.join(os.path.dirname(path) or ".", "content." + p_.strip("/") + ".json")} does not exist')
print(f"content check: {len(errors)} error(s), {len(warns)} warning(s)")
sys.exit(1 if errors else 0)
