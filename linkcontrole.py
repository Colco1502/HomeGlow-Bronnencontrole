#!/usr/bin/env python3
"""Haalt elke bron uit links.csv live op en schrijft een verslag met datum en tijd (Europe/Amsterdam)."""
import csv, html, re, sys, json, os, urllib.request, urllib.error, datetime, zoneinfo, time

# Een 403 is meestal een site die de computers van GitHub even weigert: die mailt pas na zoveel nachten op rij.
GEBLOKKEERD_NACHTEN = 3

nu = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Amsterdam"))
vandaag = nu.strftime("%Y-%m-%d")
vorige = {}
if os.path.exists("status.json"):
    try:
        vorige = json.load(open("status.json", encoding="utf-8"))
    except Exception:
        vorige = {}
oud, eerder_geblokkeerd, geblokkeerd = vorige.get("groepen", {}), vorige.get("geblokkeerd", {}), {}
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
    mailt = status != "200"
    if status == "403":
        was = eerder_geblokkeerd.get(r["url"], {})
        # Twee runs op dezelfde dag tellen als een nacht.
        nachten = was.get("nachten", 0) + (was.get("datum") != vandaag)
        geblokkeerd[r["url"]] = {"nachten": nachten, "datum": vandaag}
        mailt = nachten >= GEBLOKKEERD_NACHTEN
        notitie += f"; {nachten} nacht(en) op rij geweigerd" + ("" if mailt else f", mailt pas bij {GEBLOKKEERD_NACHTEN}")
    slecht += mailt
    g = r.get("groep") or "overig"
    groepok[g] = groepok.get(g, True) and status == "200"
    rijen.append((status, r["url"], gewijzigd, notitie))
    time.sleep(0.4)

ok = sum(s == "200" for s, u, g, n in rijen)
md = [f"# Bronnencontrole {nu:%Y-%m-%d}", "",
      f"Gecontroleerd op {stempel} (live opgehaald door GitHub Actions).", "",
      f"{ok} van {len(rijen)} links geven 200 en, waar van toepassing, de verwachte tekst.", ""]
if ok < len(rijen):
    md += ["## Aandacht"] + [f"- {s} {u} {n}" for s, u, g, n in rijen if s != "200"] + [""]
md += ["## Alle links", "", "| Status | Link | Laatst gewijzigd volgens de server | Notitie |", "| --- | --- | --- | --- |"]
md += [f"| {s} | {u} | {g} | {n} |" for s, u, g, n in rijen]
text = "\n".join(md) + "\n"
open(f"uitkomst-{nu:%Y-%m-%d}.md", "w", encoding="utf-8").write(text)
open("laatste.md", "w", encoding="utf-8").write(text)
# status.json: per groep de datum van de laatste volledig geslaagde controle (blijft staan als een groep faalt)
groepen = {}
for g, goed in groepok.items():
    groepen[g] = {"ok": goed, "laatst_ok": vandaag if goed else oud.get(g, {}).get("laatst_ok", "")}
json.dump({"bijgewerkt": nu.strftime("%Y-%m-%dT%H:%M:%S%z"), "groepen": groepen, "geblokkeerd": geblokkeerd}, open("status.json", "w", encoding="utf-8"), indent=2)
print(f"Klaar: {ok} van {len(rijen)} in orde")
sys.exit(1 if slecht else 0)
