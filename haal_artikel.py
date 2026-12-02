"""Haal een artikel op en sla het op als nette tekst (Markdown).

Gebruik:
    python haal_artikel.py https://voorbeeld.nl/artikel

Het resultaat komt in de map 'resultaten/'.
"""

import asyncio
import os
import re
import sys
from datetime import datetime
from pathlib import Path

os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")  # geen reclamebanner

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilterLXML
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

RESULTATEN = Path(__file__).parent / "resultaten"


def bestandsnaam(url: str) -> str:
    """Maak van een URL een veilige bestandsnaam."""
    naam = re.sub(r"^https?://", "", url)
    naam = re.sub(r"[^a-zA-Z0-9]+", "-", naam).strip("-")
    return naam[:80] or "artikel"


def zonder_menuregels(tekst: str, min_woorden: int = 15) -> str:
    """Haal de korte menuregels boven het artikel weg.

    Alles vóór de eerste echte alinea (een regel met minstens `min_woorden`
    woorden) verdwijnt, zoals "Naar inhoud springen" of "Uit Wikipedia".
    Links tellen daarbij alleen met hun zichtbare tekst.
    """
    regels = tekst.splitlines()
    for i, regel in enumerate(regels):
        leesbaar = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", regel)
        if len(leesbaar.split()) >= min_woorden:
            return "\n".join(regels[i:])
    return tekst  # geen lange alinea gevonden: laat alles staan


def maak_config() -> CrawlerRunConfig:
    return CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        # Haal menu's, advertenties en andere rommel weg, houd de hoofdtekst over.
        markdown_generator=DefaultMarkdownGenerator(
            content_filter=PruningContentFilterLXML(threshold=0.45)
        ),
        excluded_tags=["nav", "footer", "header", "aside", "form"],
        check_robots_txt=True,  # respecteer de regels van de website
    )


def bewaar(url: str, resultaat) -> Path:
    """Sla een opgehaalde pagina op als .md-bestand in 'resultaten/'."""
    tekst = resultaat.markdown.fit_markdown or resultaat.markdown.raw_markdown
    tekst = zonder_menuregels(tekst)
    titel = (resultaat.metadata or {}).get("title") or url

    RESULTATEN.mkdir(exist_ok=True)
    pad = RESULTATEN / f"{bestandsnaam(url)}.md"
    pad.write_text(
        f"# {titel}\n\nBron: {url}\nOpgehaald: {datetime.now():%Y-%m-%d %H:%M}\n\n---\n\n{tekst}",
        encoding="utf-8",
    )
    print(f"Klaar: {titel}")
    print(f"{len(tekst.split())} woorden opgeslagen in {pad}")
    return pad


async def haal_op(url: str) -> Path:
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        resultaat = await crawler.arun(url=url, config=maak_config())

    if not resultaat.success:
        raise RuntimeError(f"Ophalen mislukt: {resultaat.error_message}")
    if (resultaat.status_code or 200) >= 400:
        raise RuntimeError(f"Ophalen mislukt: de pagina gaf foutcode {resultaat.status_code}")
    return bewaar(url, resultaat)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Gebruik: python haal_artikel.py <url>")
        sys.exit(1)
    asyncio.run(haal_op(sys.argv[1]))
