"""Vat een artikel samen met een gratis AI-model op je eigen computer (Ollama).

Gebruik:
    python samenvatten.py https://voorbeeld.nl/artikel
    python samenvatten.py resultaten\\artikel.md

Met een link wordt het artikel eerst opgehaald. De samenvatting komt in
'resultaten/' naast het artikel, met '.samenvatting.md' aan het eind.

Ander model gebruiken:
    python samenvatten.py <link> --model qwen3:1.7b
"""

import argparse
import asyncio
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/chat"
STANDAARD_MODEL = "gemma3:1b"  # klein genoeg voor 8 GB werkgeheugen
WOORDEN_PER_STUK = 1500  # lange artikelen worden in stukken samengevat

STUK_OPDRACHT = """Je helpt een scholier die een verslag moet schrijven.
Hieronder staat deel {nr} van {totaal} van een artikel.
Schrijf in het Nederlands de belangrijkste punten van dit deel op als korte opsommingstekens.
Neem belangrijke feiten, cijfers, namen en definities over. Verzin niets.

{tekst}"""

EIND_OPDRACHT = """Je helpt een scholier die een verslag moet schrijven over dit artikel: "{titel}".
Hieronder staan de belangrijkste punten uit alle delen van het artikel.
Schrijf in het Nederlands, in eenvoudige taal:

## Samenvatting
Een samenvatting van 150 tot 250 woorden.

## Belangrijkste punten
5 tot 10 opsommingstekens.

## Begrippen
De belangrijkste begrippen met een korte uitleg.

## Vragen om over na te denken
3 vragen die helpen bij het schrijven van een verslag.

Regels:
- Begin direct met "## Samenvatting". Geen inleiding en geen afsluiting zoals "Ik hoop dat dit helpt".
- Noem elk punt maar één keer. Herhaal niets.
- Gebruik alleen informatie uit de punten hieronder. Verzin niets.

{punten}"""


SYSTEEM = (
    "Je bent een nauwkeurige samenvatter. Je schrijft kort en zakelijk in het Nederlands, "
    "volgt de gevraagde opzet precies, herhaalt niets en voegt geen eigen kennis toe."
)


def vraag_ollama(model: str, opdracht: str, max_tokens: int = 700) -> str:
    data = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEEM},
                {"role": "user", "content": opdracht},
            ],
            "stream": False,
            "options": {
                "num_ctx": 8192,
                "temperature": 0.2,
                "repeat_penalty": 1.2,  # tegen het steeds herhalen van dezelfde zinnen
                "num_predict": max_tokens,  # maximale lengte van het antwoord
            },
        }
    ).encode()
    verzoek = urllib.request.Request(
        OLLAMA_URL, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(verzoek, timeout=600) as antwoord:
            return json.loads(antwoord.read())["message"]["content"].strip()
    except urllib.error.HTTPError as fout:
        if fout.code == 404:
            sys.exit(f"Model '{model}' niet gevonden. Download het met: ollama pull {model}")
        raise
    except urllib.error.URLError:
        sys.exit("Kan Ollama niet bereiken. Staat Ollama aan? (Start de Ollama-app.)")


def in_stukken(tekst: str, max_woorden: int) -> list[str]:
    """Knip de tekst in stukken op alinea-grenzen."""
    stukken, huidig, aantal = [], [], 0
    for alinea in tekst.split("\n\n"):
        woorden = len(alinea.split())
        if huidig and aantal + woorden > max_woorden:
            stukken.append("\n\n".join(huidig))
            huidig, aantal = [], 0
        huidig.append(alinea)
        aantal += woorden
    if huidig:
        stukken.append("\n\n".join(huidig))
    return stukken


def vat_samen(pad: Path, model: str) -> Path:
    inhoud = pad.read_text(encoding="utf-8")
    titel = inhoud.splitlines()[0].lstrip("# ").strip() if inhoud else pad.stem
    bron = next((r for r in inhoud.splitlines() if r.startswith("Bron:")), "")
    tekst = inhoud.split("\n---\n", 1)[-1]

    stukken = in_stukken(tekst, WOORDEN_PER_STUK)
    print(f"{len(tekst.split())} woorden, {len(stukken)} deel/delen. Model: {model}")

    punten = []
    for nr, stuk in enumerate(stukken, 1):
        print(f"  Deel {nr} van {len(stukken)} samenvatten...")
        punten.append(
            vraag_ollama(model, STUK_OPDRACHT.format(nr=nr, totaal=len(stukken), tekst=stuk))
        )

    print("  Eindsamenvatting schrijven...")
    eind = vraag_ollama(
        model, EIND_OPDRACHT.format(titel=titel, punten="\n\n".join(punten)), max_tokens=900
    )

    uit = pad.with_name(pad.stem + ".samenvatting.md")
    uit.write_text(
        f"# Samenvatting: {titel}\n\n{bron}\nGemaakt met: {model} (controleer belangrijke feiten in het origineel)\n\n---\n\n{eind}\n",
        encoding="utf-8",
    )
    print(f"Klaar: {uit}")
    return uit


def main() -> None:
    parser = argparse.ArgumentParser(description="Vat een artikel samen met Ollama.")
    parser.add_argument("bron", help="een link of een .md-bestand uit 'resultaten'")
    parser.add_argument("--model", default=STANDAARD_MODEL, help=f"standaard: {STANDAARD_MODEL}")
    args = parser.parse_args()

    if args.bron.startswith(("http://", "https://")):
        from haal_artikel import haal_op

        pad = asyncio.run(haal_op(args.bron))
    else:
        pad = Path(args.bron)
        if not pad.exists():
            sys.exit(f"Bestand niet gevonden: {pad}")

    vat_samen(pad, args.model)


if __name__ == "__main__":
    main()
