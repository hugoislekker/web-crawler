# Web crawler

Haalt artikelen van websites op en slaat ze op als nette tekst, zonder menu's en advertenties.
Gebouwd op [Crawl4AI](https://github.com/unclecode/crawl4ai) (gratis, Apache 2.0).

## Installeren (Windows, eenmalig)

1. Installeer **Python 3.13** (niet 3.15: daar werkt Crawl4AI nog niet op). Bijvoorbeeld met `winget install -e --id Python.Python.3.13`.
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

## Een artikel samenvatten (Ollama)

Installeer eerst [Ollama](https://ollama.com) en download het model: `ollama pull gemma3:1b`.

```powershell
.venv\Scripts\python.exe samenvatten.py https://link-naar-artikel
```

De samenvatting komt naast het artikel in `resultaten\` als `.samenvatting.md`. Op een pc zonder videokaart kan dit lang duren.

## Meerdere pagina's ophalen

```powershell
.venv\Scripts\python.exe crawl.py https://site.nl/a https://site.nl/b
.venv\Scripts\python.exe crawl.py --lijst links.txt
.venv\Scripts\python.exe crawl.py --site https://site.nl --max 20 --diepte 2
```

Met `--site` volgt de crawler links binnen dezelfde website, met een seconde pauze tussen pagina's.

## De spin

```powershell
.venv\Scripts\python.exe spin.py
```

Je browser opent op http://localhost:8000. Kies een artikel of plak een link. De spin loopt over de tekst en markeert cijfers (oranje) en belangrijke zinnen met cijfers (groen). Je kunt de snelheid kiezen en een vraag stellen over het artikel (via gemma). Stoppen met Ctrl + C.

## Volgende stap

- Stap 4: prijzen volgen

Zie [BELANGRIJK.md](BELANGRIJK.md) voor wat een goede crawler nodig heeft.
