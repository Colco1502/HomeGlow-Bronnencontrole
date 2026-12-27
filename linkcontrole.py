#!/usr/bin/env python3
"""Haalt elke bron uit links.csv live op en schrijft een verslag met datum en tijd (Europe/Amsterdam)."""
import csv, html, re, sys, json, os, urllib.request, urllib.error, datetime, zoneinfo, time

nu = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Amsterdam"))
stempel = nu.strftime("%Y-%m-%d %H:%M")
rijen, slecht, groepok = [], 0, {}
for r in csv.DictReader(open("links.csv", encoding="utf-8"), delimiter=";"):
    for poging in range(3):  # een losse 403 of time-out mag geen mail geven
        if poging:
            time.sleep(20 * poging)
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
            if r.get("signaal") and r["signaal"] in tekst and status == "200":
                status, notitie = "SIGNAAL", (notitie + "; " if notitie else "") + "nieuw: '" + r["signaal"] + "' staat nu op de pagina"
        except urllib.error.HTTPError as e:
            status, notitie = str(e.code), str(e.reason)
        except Exception as e:
            notitie = str(e)[:120]
        if status == "200" or status in ("AFWIJKING", "SIGNAAL"):
            break
    if status != "200":
        slecht += 1
    g = r.get("groep") or "overig"
    groepok[g] = groepok.get(g, True) and status == "200"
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
# status.json: per groep de datum van de laatste volledig geslaagde controle (blijft staan als een groep faalt)
oud = {}
if os.path.exists("status.json"):
    try:
        oud = json.load(open("status.json", encoding="utf-8")).get("groepen", {})
    except Exception:
        oud = {}
vandaag = nu.strftime("%Y-%m-%d")
groepen = {}
for g, goed in groepok.items():
    groepen[g] = {"ok": goed, "laatst_ok": vandaag if goed else oud.get(g, {}).get("laatst_ok", "")}
json.dump({"bijgewerkt": nu.strftime("%Y-%m-%dT%H:%M:%S%z"), "groepen": groepen}, open("status.json", "w", encoding="utf-8"), indent=2)
print(f"Klaar: {ok} van {len(rijen)} in orde")
sys.exit(1 if slecht else 0)
