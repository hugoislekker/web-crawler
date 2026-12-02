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

Makkelijker: dubbelklik op **start-spin.bat** in de map. Laat het zwarte venster open zolang je de spin gebruikt.

Je browser opent op http://localhost:8000. Kies een artikel of plak een link. De spin loopt over de tekst en markeert:

- **belangrijke zinnen** (blauw): de spin kiest zelf, zonder AI, de zinnen die het meest over de kern gaan. Ze staan ook rechts in een lijstje, als een soort samenvatting;
- **cijfers** (oranje); jaartallen krijgen alleen een lijntje, zodat ze niet alles overheersen;
- **observaties** (groen): zinnen met echte cijfers die iets laten zien, zoals een stijging of daling.

Hoe kiest de spin? Een zin scoort hoog als hij woorden bevat die vaak in de tekst terugkomen, aan het begin van een alinea staat, over de titel gaat, of woorden bevat als "belangrijkste", "daardoor" of "is een". Ongeveer een kwart van de zinnen wordt gemarkeerd (bij hele lange teksten maximaal 60), verspreid over de tekst. Menuregels, tabellen en categorieën slaat hij over. Met de knop **⏭ Alles** zie je meteen het resultaat, zonder dat de spin het hele artikel hoeft af te lopen. Je kunt de snelheid kiezen en een vraag stellen over het artikel (via gemma). Stoppen met Ctrl + C.

Via **⚙ Instellingen** kun je:
- **zoeken**: typ woorden (één per regel). Zinnen waarin ze staan krijgen een roze vak "GEZOCHT" en komen bovenaan rechts;
- de **kleur van de spin** kiezen (tien kleuren, ook regenboog) en de pagina **donker of licht** maken.

Als de spin iets vindt, strekt hij een poot uit naar dat woord, spant er een draad naartoe en laat het getal groot oplichten. Rechts naast de tekst staat een strook met gekleurde streepjes: dat zijn alle vondsten. Klik erop om erheen te springen. Met **Ga naar…** spring je naar een kopje. Je instellingen blijven bewaard.

## Documenten lezen (bijvoorbeeld een PO)

Klik in de spin-pagina op **Document openen**, of sleep een PDF- of Word-bestand (.docx) op de pagina. De spin leest het en markeert:

- **cijfers** (oranje), zoals aantallen woorden, punten en percentages;
- **eisen** (paars): zinnen met "moet", "minimaal", "ten minste", "beoordeling" enzovoort;
- **deadlines** (rood): zinnen over inleveren of presenteren met een datum, tijd of week;
- **observaties** (groen): zinnen met cijfers die iets laten zien, zoals een stijging of daling.

Belangrijke zinnen krijgen een gearceerd blok met een rand, en een lijntje naar een label in de kantlijn (EIS 1, DEADLINE 1, OBSERVATIE 1).

Eisen en deadlines komen rechts in de **takenlijst**. Je vinkjes blijven bewaard. Een gescande PDF (een plaatje) kan de spin niet lezen.

Via de opdrachtregel kan het ook: `.venv\Scripts\python.exe documenten.py mijn-PO.pdf`

## Prijzen volgen

```powershell
.venv\Scripts\python.exe prijzen.py --toevoegen https://winkel.nl/product --naam "Koptelefoon"
.venv\Scripts\python.exe prijzen.py
.venv\Scripts\python.exe prijzen.py --geschiedenis
```

Elke keer dat je `prijzen.py` draait, wordt de prijs bewaard in `prijzen.csv`. Je ziet dan of het product goedkoper of duurder is geworden, en wat de laagste prijs ooit was. Sommige winkels blokkeren crawlers; dan lukt het bij die winkel niet.

Elke dag automatisch om 9:00 controleren (eenmalig instellen in PowerShell, in deze map; werkt alleen als het pad naar de map geen spaties heeft):

```powershell
schtasks /Create /SC DAILY /ST 09:00 /TN "Prijzen volgen" /TR "$PWD\.venv\Scripts\python.exe $PWD\prijzen.py"
```

Stoppen: `schtasks /Delete /TN "Prijzen volgen"`.

Zie [BELANGRIJK.md](BELANGRIJK.md) voor wat een goede crawler nodig heeft.
