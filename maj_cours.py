"""Met à jour Cours_BTS.ics à partir d'un extrait Net-YParéo.

Usage : python3 maj_cours.py extrait.json
extrait.json = {"debut": "AAAA-MM-JJ", "fin": "AAAA-MM-JJ",
                "cours": [{"date": "AAAA-MM-JJ", "start": "9h00", "end": "12h30",
                           "titre": "...", "detail": "..."}]}
Les cours du fichier compris entre debut et fin (inclus) sont remplacés par ceux de l'extrait ;
le reste est conservé. Affiche les changements (ajouts / suppressions).
"""
import json, re, sys, uuid, hashlib
from datetime import date

ICS = "Cours_BTS.ics"
TZ = open(ICS, newline="").read().split("BEGIN:VEVENT")[0]  # en-tête + VTIMEZONE


def key(d, s, e, t):
    import unicodedata
    n = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"[^a-z0-9]", "", n)[:12]
    return f"{d}|{s}|{e}|{n}"


def hm(x):
    h, m = x.split("h"); return int(h), int(m or 0)


def make(c):
    d = c["date"].replace("-", ""); sh, sm = hm(c["start"]); eh, em = hm(c["end"])
    t = c["titre"].strip(); uid = hashlib.md5(f'{c["date"]}{c["start"]}{c["end"]}{t}'.encode()).hexdigest()
    lines = ["BEGIN:VEVENT", f"UID:{uid}@planning-clara", "DTSTAMP:20261127T190000Z",
             f"DTSTART;TZID=Europe/Paris:{d}T{sh:02d}{sm:02d}00",
             f"DTEND;TZID=Europe/Paris:{d}T{eh:02d}{em:02d}00", f"SUMMARY:📚 {t}"]
    if c.get("detail"):
        lines.append("DESCRIPTION:" + c["detail"].replace(",", "\\,"))
    if re.search(r"BTS blanc|DS|Examen", t, re.I):
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{t}", "TRIGGER:-PT60M", "END:VALARM"]
    lines.append("END:VEVENT")
    return "\r\n".join(lines) + "\r\n"


def parse(ev):
    m = re.search(r"DTSTART;TZID=Europe/Paris:(\d{8})T(\d\d)(\d\d)", ev)
    n = re.search(r"DTEND;TZID=Europe/Paris:\d{8}T(\d\d)(\d\d)", ev)
    t = re.search(r"SUMMARY:(?:📚 )?(.*)", ev).group(1).strip()
    d = f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}"
    return d, f"{int(m.group(2))}h{m.group(3)}", f"{int(n.group(1))}h{n.group(2)}", t


new = json.load(open(sys.argv[1]))
# Heures de passage personnelles (oraux) : remplacent le créneau de groupe du même jour/titre.
# passages.json = [{"date": "AAAA-MM-JJ", "titre_contient": "Oral Anglais", "start": "14h20", "end": "15h00", "note": "..."}]
import os
if os.path.exists("passages.json"):
    for p in json.load(open("passages.json")):
        for c in new["cours"]:
            if c["date"] == p["date"] and p["titre_contient"].lower() in (c["titre"] + " " + c.get("detail", "")).lower():
                c["start"], c["end"] = p["start"], p["end"]
                c["detail"] = ("Mon passage – " + p.get("note", "") + " " + c.get("detail", "")).strip()
old_events = re.findall(r"BEGIN:VEVENT.*?END:VEVENT\r?\n", open(ICS, newline="").read(), re.S)
kept, removed = [], []
for ev in old_events:
    d, s, e, t = parse(ev)
    if new["debut"] <= d <= new["fin"]:
        removed.append(key(d, s, e, t))
    else:
        kept.append(ev if ev.endswith("\r\n") else ev.replace("\n", "\r\n"))
added = [key(c["date"], c["start"], c["end"], c["titre"].strip()) for c in new["cours"]]
out = TZ + "".join(kept) + "".join(make(c) for c in new["cours"]) + "END:VCALENDAR\r\n"
open(ICS, "w", newline="").write(out)
print("AJOUTÉS :", sorted(set(added) - set(removed)))
print("SUPPRIMÉS :", sorted(set(removed) - set(added)))
