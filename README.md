# Web crawler

Haalt artikelen van websites op en slaat ze op als nette tekst, zonder menu's en advertenties.
Gebouwd op [Crawl4AI](https://github.com/unclecode/crawl4ai) (gratis, Apache 2.0).

## Installeren (Windows, eenmalig)

1. Installeer **Python 3.13** (nog niet 3.14 of 3.15: daar werkt Crawl4AI nog niet op). Bijvoorbeeld met `winget install -e --id Python.Python.3.13`.
   Vink tijdens de installatie **"Add python.exe to PATH"** aan.
2. Open PowerShell in deze map en voer uit:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
crawl4ai-setup
```

`crawl4ai-setup` downloadt de browser die de crawler gebruikt. Dat duurt even.

## Een artikel ophalen

```powershell
.venv\Scripts\activate
python haal_artikel.py https://nl.wikipedia.org/wiki/Webcrawler
```

Het artikel komt als `.md`-bestand in de map `resultaten\`. Je kunt het openen met Kladblok of VS Code.

## Volgende stappen

- Stap 2: samenvatten met een gratis AI-model op je eigen computer (Ollama)
- Stap 3: meerdere pagina's of een hele website in één keer
- Stap 4: prijzen volgen

Zie [BELANGRIJK.md](BELANGRIJK.md) voor wat een goede crawler nodig heeft.
