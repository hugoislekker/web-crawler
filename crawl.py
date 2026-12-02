"""Haal meerdere pagina's in één keer op.

Gebruik:
    python crawl.py https://site.nl/a https://site.nl/b      (een paar links)
    python crawl.py --lijst links.txt                         (één link per regel)
    python crawl.py --site https://site.nl --max 20 --diepte 2 (een hele website)

Bij --site begint de crawler op die pagina en volgt hij links binnen dezelfde
website, tot het maximum aantal pagina's of de maximale diepte bereikt is.
Elke pagina komt als .md-bestand in 'resultaten/'.
"""

import argparse
import asyncio
import hashlib
from collections import deque
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

from crawl4ai import AsyncWebCrawler, BrowserConfig

from haal_artikel import bewaar, maak_config

WACHTTIJD = 1.0  # seconden tussen pagina's: netjes tegen de website
OVERSLAAN = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".zip", ".mp4", ".mp3")


def schone_link(basis: str, href: str) -> str | None:
    """Maak een volledige link zonder #stukje, of None als hij niet bruikbaar is."""
    if not href or href.startswith(("mailto:", "javascript:", "tel:")):
        return None
    link, _ = urldefrag(urljoin(basis, href))
    if not link.startswith(("http://", "https://")) or link.lower().endswith(OVERSLAAN):
        return None
    if "?" in link:
        return None  # vaak zoek-, bewerk- of sorteerpagina's in plaats van artikelen
    return link


async def crawl(start: list[str], max_paginas: int, max_diepte: int, volg_links: bool) -> None:
    domeinen = {urlparse(u).netloc for u in start}
    rij = deque((u, 0) for u in start)
    gezien = set(start)
    gezien_teksten = set()  # om dezelfde pagina onder een andere link over te slaan
    gelukt, mislukt = [], []

    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        while rij and len(gelukt) < max_paginas:
            url, diepte = rij.popleft()
            print(f"\n[{len(gelukt) + 1}/{max_paginas}] {url}")
            try:
                resultaat = await crawler.arun(url=url, config=maak_config())
                if not resultaat.success:
                    raise RuntimeError(resultaat.error_message)
                if (resultaat.status_code or 200) >= 400:
                    raise RuntimeError(f"pagina gaf foutcode {resultaat.status_code}")
                eind_url = resultaat.redirected_url or url
                if eind_url != url and eind_url in gezien:
                    print(f"Overgeslagen: stuurt door naar {eind_url}, die al gedaan is")
                    continue
                gezien.add(eind_url)
                tekst = resultaat.markdown.fit_markdown or resultaat.markdown.raw_markdown or ""
                vingerafdruk = hashlib.sha1(tekst.encode()).hexdigest()
                if vingerafdruk in gezien_teksten:
                    print("Overgeslagen: dezelfde tekst als een eerdere pagina")
                    continue
                gezien_teksten.add(vingerafdruk)
                bewaar(url, resultaat)
                gelukt.append(url)
            except Exception as fout:  # één kapotte pagina mag de rest niet stoppen
                print(f"Overgeslagen: {fout}")
                mislukt.append(url)
                continue

            if volg_links and diepte < max_diepte:
                for link in (resultaat.links or {}).get("internal", []):
                    nieuw = schone_link(url, link.get("href", ""))
                    if nieuw and nieuw not in gezien and urlparse(nieuw).netloc in domeinen:
                        gezien.add(nieuw)
                        rij.append((nieuw, diepte + 1))

            await asyncio.sleep(WACHTTIJD)

    print(f"\nKlaar: {len(gelukt)} pagina's opgehaald, {len(mislukt)} overgeslagen.")
    for url in mislukt:
        print(f"  mislukt: {url}")


def main() -> None:
    p = argparse.ArgumentParser(description="Haal meerdere pagina's op.")
    p.add_argument("links", nargs="*", help="een of meer links")
    p.add_argument("--lijst", help="tekstbestand met één link per regel")
    p.add_argument("--site", help="startpagina: volg links binnen deze website")
    p.add_argument("--max", type=int, default=20, help="maximaal aantal pagina's (standaard 20)")
    p.add_argument("--diepte", type=int, default=2, help="hoe ver links volgen (standaard 2)")
    args = p.parse_args()

    start = list(args.links)
    if args.lijst:
        regels = Path(args.lijst).read_text(encoding="utf-8").splitlines()
        start += [r.strip() for r in regels if r.strip() and not r.startswith("#")]
    if args.site:
        start.append(args.site)
    if not start:
        p.error("geef links, --lijst of --site")

    max_paginas = args.max if args.site else max(args.max, len(start))
    asyncio.run(crawl(start, max_paginas, args.diepte, volg_links=bool(args.site)))


if __name__ == "__main__":
    main()
