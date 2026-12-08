#!/usr/bin/env python3
"""Haalt elke bron uit links.csv live op en schrijft een verslag met datum en tijd (Europe/Amsterdam)."""
import csv, html, re, sys, urllib.request, urllib.error, datetime, zoneinfo, time

nu = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Amsterdam"))
stempel = nu.strftime("%Y-%m-%d %H:%M")
rijen, slecht = [], 0
for r in csv.DictReader(open("links.csv", encoding="utf-8"), delimiter=";"):
    status, notitie, gewijzigd = "FOUT", "", ""
    try:
        req = urllib.request.Request(r["url"], headers={"User-Agent": "Mozilla/5.0 HomeGlow-bronnencontrole"})
        with urllib.request.urlopen(req, timeout=30) as w:
            status = str(w.status)
            gewijzigd = w.headers.get("Last-Modified", "") or ""
            tekst = re.sub(r"\s+", " ", html.unescape(w.read().decode("utf-8", "replace")))
        if r.get("verwacht"):
            mist = [v for v in r["verwacht"].split("|") if v not in tekst]
            if mist:
                status, notitie = "AFWIJKING", "ontbreekt: " + ", ".join(mist)
            else:
                notitie = "verwachte tekst gevonden"
    except urllib.error.HTTPError as e:
        status, notitie = str(e.code), str(e.reason)
    except Exception as e:
        notitie = str(e)[:120]
    if status != "200":
        slecht += 1
    rijen.append((status, r["url"], gewijzigd, notitie))
    time.sleep(0.4)

ok = len(rijen) - slecht
md = [f"# Bronnencontrole {nu:%Y-%m-%d}", "",
      f"Gecontroleerd op {stempel} (live opgehaald door GitHub Actions).", "",
      f"{ok} van {len(rijen)} links geven 200 en, waar van toepassing, de verwachte tekst.", ""]
if slecht:
    md += ["## Aandacht"] + [f"- {s} {u} {n}" for s, u, g, n in rijen if s != "200"] + [""]
md += ["## Alle links", "", "| Status | Link | Laatst gewijzigd volgens de server | Notitie |", "| --- | --- | --- | --- |"]
md += [f"| {s} | {u} | {g} | {n} |" for s, u, g, n in rijen]
text = "\n".join(md) + "\n"
open(f"uitkomst-{nu:%Y-%m-%d}.md", "w", encoding="utf-8").write(text)
open("laatste.md", "w", encoding="utf-8").write(text)
print(f"Klaar: {ok} van {len(rijen)} in orde")
sys.exit(1 if slecht else 0)
