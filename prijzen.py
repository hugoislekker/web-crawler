"""Volg prijzen van producten op websites.

Gebruik:
    python prijzen.py --toevoegen https://winkel.nl/product --naam "Koptelefoon"
    python prijzen.py                (controleer alle producten in prijzen.txt)
    python prijzen.py --geschiedenis (laat alle gemeten prijzen zien)

De producten staan in prijzen.txt (één per regel: naam | link).
Elke meting komt in prijzen.csv, zodat je kunt zien hoe de prijs verandert.
"""

import argparse
import asyncio
import os
import csv
import json
import re
from datetime import datetime
from pathlib import Path

os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")  # geen reclamebanner

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig

MAP = Path(__file__).parent
LIJST = MAP / "prijzen.txt"
GESCHIEDENIS = MAP / "prijzen.csv"
WACHTTIJD = 2.0  # seconden tussen winkels


def naar_getal(tekst) -> float | None:
    """Maak van '1.299,00', '1299.00' of '€ 12,-' een getal."""
    if isinstance(tekst, (int, float)):
        return float(tekst)
    t = re.sub(r"[^\d.,]", "", str(tekst).replace(",-", ""))
    if not t:
        return None
    if "," in t and "." in t:  # de laatste is het decimaalteken
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".") if len(t.split(",")[-1]) <= 2 else t.replace(",", "")
    elif t.count(".") > 1 or (len(t.split(".")[-1]) == 3 and "." in t):
        t = t.replace(".", "")  # 1.299 is duizend tweehonderd negenennegentig
    try:
        return float(t)
    except ValueError:
        return None


def zoek_in_jsonld(data):
    """Zoek een prijs in de productgegevens die veel winkels in de pagina zetten."""
    if isinstance(data, list):
        for item in data:
            if (p := zoek_in_jsonld(item)) is not None:
                return p
    elif isinstance(data, dict):
        aanbod = data.get("offers")
        if aanbod:
            for sleutel in ("price", "lowPrice"):
                bron = aanbod[0] if isinstance(aanbod, list) and aanbod else aanbod
                if isinstance(bron, dict) and bron.get(sleutel) not in (None, ""):
                    return naar_getal(bron[sleutel])
        for waarde in data.values():
            if isinstance(waarde, (dict, list)) and (p := zoek_in_jsonld(waarde)) is not None:
                return p
    return None


def vind_prijs(html: str, tekst: str) -> tuple[float | None, str]:
    """Geef de prijs en hoe die gevonden is."""
    for blok in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            if (p := zoek_in_jsonld(json.loads(blok))) is not None:
                return p, "productgegevens"
        except ValueError:
            continue
    for patroon in (
        r'itemprop=["\']price["\'][^>]*content=["\']([^"\']+)',
        r'content=["\']([^"\']+)["\'][^>]*itemprop=["\']price["\']',
        r'property=["\'](?:product|og):price:amount["\'][^>]*content=["\']([^"\']+)',
    ):
        if m := re.search(patroon, html, re.I):
            if (p := naar_getal(m.group(1))) is not None:
                return p, "pagina-informatie"
    if m := re.search(r"€\s?(\d{1,3}(?:[.\s]\d{3})*(?:,\d{2}|,-)?|\d+(?:,\d{2}|,-)?)", tekst):
        return naar_getal(m.group(1)), "eerste €-bedrag in de tekst (controleer dit)"
    return None, "geen prijs gevonden"


def lees_lijst() -> list[tuple[str, str]]:
    if not LIJST.exists():
        return []
    producten = []
    for regel in LIJST.read_text(encoding="utf-8").splitlines():
        regel = regel.strip()
        if not regel or regel.startswith("#"):
            continue
        naam, _, link = regel.rpartition("|")
        producten.append((naam.strip() or link.strip(), link.strip()))
    return producten


def lees_geschiedenis() -> list[dict]:
    if not GESCHIEDENIS.exists():
        return []
    with GESCHIEDENIS.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def bewaar_meting(naam: str, link: str, prijs: float) -> None:
    nieuw = not GESCHIEDENIS.exists()
    with GESCHIEDENIS.open("a", encoding="utf-8", newline="") as f:
        schrijver = csv.writer(f)
        if nieuw:
            schrijver.writerow(["datum", "naam", "link", "prijs"])
        schrijver.writerow([f"{datetime.now():%Y-%m-%d %H:%M}", naam, link, f"{prijs:.2f}"])


def euro(bedrag: float) -> str:
    return f"€ {bedrag:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


async def controleer() -> None:
    producten = lees_lijst()
    if not producten:
        print('Nog geen producten. Voeg er een toe met: python prijzen.py --toevoegen <link> --naam "..."')
        return
    eerder = lees_geschiedenis()
    config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, check_robots_txt=True)

    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        for naam, link in producten:
            print(f"\n{naam}")
            try:
                r = await crawler.arun(url=link, config=config)
                if not r.success or (r.status_code or 200) >= 400:
                    raise RuntimeError(r.error_message or f"foutcode {r.status_code}")
                prijs, hoe = vind_prijs(r.html or "", r.markdown.raw_markdown if r.markdown else "")
            except Exception as fout:
                print(f"  Ophalen mislukt: {fout}")
                continue
            if prijs is None:
                print("  Geen prijs gevonden op deze pagina.")
                continue

            oud = [float(m["prijs"]) for m in eerder if m["link"] == link]
            bewaar_meting(naam, link, prijs)
            regel = f"  Nu: {euro(prijs)}   ({hoe})"
            if oud:
                verschil = prijs - oud[-1]
                if verschil < 0:
                    regel += f"\n  Goedkoper! {euro(-verschil)} minder dan vorige keer ({euro(oud[-1])})"
                elif verschil > 0:
                    regel += f"\n  Duurder: {euro(verschil)} meer dan vorige keer ({euro(oud[-1])})"
                else:
                    regel += "\n  Zelfde prijs als vorige keer"
                regel += f"\n  Laagste ooit: {euro(min(oud + [prijs]))}"
            print(regel)
            await asyncio.sleep(WACHTTIJD)


def toon_geschiedenis() -> None:
    metingen = lees_geschiedenis()
    if not metingen:
        print("Nog geen metingen.")
        return
    for naam in dict.fromkeys(m["naam"] for m in metingen):
        print(f"\n{naam}")
        for m in (m for m in metingen if m["naam"] == naam):
            print(f"  {m['datum']}  {euro(float(m['prijs']))}")


def main() -> None:
    p = argparse.ArgumentParser(description="Volg prijzen van producten.")
    p.add_argument("--toevoegen", metavar="LINK", help="voeg een product toe aan prijzen.txt")
    p.add_argument("--naam", help="naam van het product (bij --toevoegen)")
    p.add_argument("--geschiedenis", action="store_true", help="laat alle metingen zien")
    args = p.parse_args()

    if args.toevoegen:
        naam = args.naam or args.toevoegen
        with LIJST.open("a", encoding="utf-8") as f:
            f.write(f"{naam} | {args.toevoegen}\n")
        print(f"Toegevoegd: {naam}. Controleer nu met: python prijzen.py")
    elif args.geschiedenis:
        toon_geschiedenis()
    else:
        asyncio.run(controleer())


if __name__ == "__main__":
    main()
