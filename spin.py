"""Start de spin: een webpagina waarop je ziet hoe de crawler een artikel leest.

Gebruik:
    python spin.py

Je browser opent vanzelf op http://localhost:8000. Stoppen doe je met Ctrl + C.
Op de pagina kun je een artikel uit 'resultaten/' kiezen, een nieuwe link ophalen,
of een document openen (PDF, Word of tekst), bijvoorbeeld een PO voor school.
Het vraagveld gebruikt Ollama (hetzelfde model als samenvatten.py).
"""

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from documenten import bewaar_document
from haal_artikel import RESULTATEN, haal_op
from samenvatten import OLLAMA_URL, STANDAARD_MODEL

MAP = Path(__file__).parent
POORT = 8000
MAX_WOORDEN_VOOR_VRAAG = 2500  # een klein model kan niet het hele artikel tegelijk lezen


def lees_artikel(pad: Path) -> dict:
    inhoud = pad.read_text(encoding="utf-8")
    regels = inhoud.splitlines()
    titel = regels[0].lstrip("# ").strip() if regels else pad.stem
    bron = next((r[5:].strip() for r in regels if r.startswith("Bron:")), "")
    tekst = inhoud.split("\n---\n", 1)[-1].strip()
    return {"naam": pad.name, "titel": titel, "bron": bron, "tekst": tekst,
            "woorden": len(tekst.split())}


def artikelen() -> list[dict]:
    if not RESULTATEN.exists():
        return []
    paden = sorted(RESULTATEN.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    lijst = []
    for pad in paden:
        if ".samenvatting" in pad.name:
            continue
        a = lees_artikel(pad)
        del a["tekst"]
        lijst.append(a)
    return lijst


def zoek_pad(naam: str) -> Path | None:
    pad = (RESULTATEN / naam).resolve()
    if pad.parent != RESULTATEN.resolve() or not pad.exists():
        return None  # alleen bestanden uit 'resultaten/'
    return pad


def vraag_aan_ollama(artikel: dict, vraag: str) -> str:
    tekst = " ".join(artikel["tekst"].split()[:MAX_WOORDEN_VOOR_VRAAG])
    opdracht = (
        f'Beantwoord de vraag over het artikel "{artikel["titel"]}" in het Nederlands, '
        "kort en duidelijk. Gebruik alleen informatie uit het artikel. Staat het antwoord "
        f"er niet in, zeg dat dan.\n\nARTIKEL:\n{tekst}\n\nVRAAG: {vraag}"
    )
    data = json.dumps({
        "model": STANDAARD_MODEL,
        "messages": [{"role": "user", "content": opdracht}],
        "stream": False,
        "options": {"num_ctx": 8192, "temperature": 0.2, "repeat_penalty": 1.2,
                    "num_predict": 400},
    }).encode()
    verzoek = urllib.request.Request(OLLAMA_URL, data=data,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(verzoek, timeout=1800) as antwoord:
            return json.loads(antwoord.read())["message"]["content"].strip()
    except urllib.error.HTTPError as fout:
        if fout.code == 404:
            return f"Model {STANDAARD_MODEL} niet gevonden. Typ: ollama pull {STANDAARD_MODEL}"
        return f"Ollama gaf een fout ({fout.code})."
    except urllib.error.URLError:
        return "Kan Ollama niet bereiken. Start de Ollama-app en probeer het opnieuw."


class Handler(BaseHTTPRequestHandler):
    def stuur(self, status: int, data, soort: str = "application/json") -> None:
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{soort}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def lees_json(self) -> dict:
        lengte = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(lengte) or b"{}")

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path in ("/", "/spin.html"):
            self.stuur(200, (MAP / "spin.html").read_bytes(), "text/html")
        elif url.path == "/api/artikelen":
            self.stuur(200, artikelen())
        elif url.path == "/api/artikel":
            pad = zoek_pad(parse_qs(url.query).get("naam", [""])[0])
            self.stuur(200, lees_artikel(pad)) if pad else self.stuur(404, {"fout": "niet gevonden"})
        else:
            self.stuur(404, {"fout": "niet gevonden"})

    def do_POST(self) -> None:
        if self.path == "/api/document":
            naam = urllib.parse.unquote(self.headers.get("X-Bestandsnaam", "document.txt"))
            lengte = int(self.headers.get("Content-Length") or 0)
            if lengte > 30_000_000:
                return self.stuur(400, {"fout": "Dit bestand is te groot (meer dan 30 MB)."})
            try:
                pad = bewaar_document(naam, self.rfile.read(lengte))
            except Exception as fout:
                return self.stuur(400, {"fout": str(fout)})
            return self.stuur(200, {"naam": pad.name})
        try:
            data = self.lees_json()
        except ValueError:
            return self.stuur(400, {"fout": "ongeldige aanvraag"})

        if self.path == "/api/haal":
            link = str(data.get("url", "")).strip()
            if not link.startswith(("http://", "https://")):
                return self.stuur(400, {"fout": "Geef een link die begint met http:// of https://"})
            try:
                pad = asyncio.run(haal_op(link))
            except Exception as fout:
                return self.stuur(500, {"fout": str(fout)})
            self.stuur(200, {"naam": pad.name})
        elif self.path == "/api/vraag":
            pad = zoek_pad(str(data.get("naam", "")))
            vraag = str(data.get("vraag", "")).strip()
            if not pad or not vraag:
                return self.stuur(400, {"fout": "Kies een artikel en typ een vraag."})
            self.stuur(200, {"antwoord": vraag_aan_ollama(lees_artikel(pad), vraag)})
        else:
            self.stuur(404, {"fout": "niet gevonden"})

    def log_message(self, *args) -> None:
        pass  # houd het venster rustig


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", POORT), Handler)
    adres = f"http://localhost:{POORT}"
    print(f"De spin draait op {adres}  (stoppen: Ctrl + C)")
    webbrowser.open(adres)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGestopt.")


if __name__ == "__main__":
    main()
