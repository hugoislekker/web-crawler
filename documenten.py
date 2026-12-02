"""Zet een document (PDF, Word of tekst) om naar tekst die de spin kan lezen.

Gebruik:
    python documenten.py mijn-PO.pdf

Het resultaat komt in 'resultaten/' en verschijnt daarna ook in de spin-pagina.
Je kunt een document ook direct in de spin-pagina openen of erheen slepen.
"""

import io
import re
import sys
from datetime import datetime
from pathlib import Path

from haal_artikel import RESULTATEN, bestandsnaam

SOORTEN = (".pdf", ".docx", ".txt", ".md")


def pdf_naar_tekst(data: bytes) -> str:
    from pypdf import PdfReader

    lezer = PdfReader(io.BytesIO(data))
    paginas = [(p.extract_text() or "") for p in lezer.pages]
    tekst = "\n\n".join(paginas)
    if len(tekst.split()) < 20:
        raise ValueError(
            "In deze PDF staat bijna geen tekst. Waarschijnlijk is het een scan (een plaatje), "
            "en die kan de spin niet lezen."
        )
    return herstel_regels(tekst)


def herstel_regels(tekst: str) -> str:
    """PDF's breken zinnen af aan het eind van elke regel. Plak die weer aan elkaar.

    Een regel die duidelijk korter is dan een volle regel, is meestal het einde van
    een alinea of een kopje. Daar beginnen we een nieuw blok.
    """
    regels = [r.strip() for r in tekst.splitlines()]
    vol = max((len(r) for r in regels), default=0)
    blokken, huidig = [], ""

    def klaar():
        nonlocal huidig
        if huidig:
            blokken.append(huidig)
        huidig = ""

    for regel in regels:
        if not regel:
            klaar()
            continue
        if re.match(r"^([•\-–*▪●○]|\d+[.)]\s|[a-z][.)]\s)", regel):
            klaar()  # nieuw opsommingsteken
            regel = re.sub(r"^[•▪●○–*]\s*", "- ", regel)
        if huidig.endswith("-") and regel[:1].islower():
            huidig = huidig[:-1] + regel  # afgebroken woord
        else:
            huidig = f"{huidig} {regel}".strip()
        kort = len(regel) < 0.75 * vol
        if kort and not regel.endswith((",", "-")):
            if not re.search(r"[.!?:;]$", regel) and len(huidig) < 80 and huidig == regel:
                huidig = "## " + huidig  # korte regel zonder punt: waarschijnlijk een kopje
            klaar()
    klaar()
    return "\n\n".join(blokken)


def docx_naar_tekst(data: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(data))
    delen = []
    for alinea in doc.paragraphs:
        tekst = alinea.text.strip()
        if not tekst:
            continue
        stijl = (alinea.style.name or "").lower() if alinea.style is not None else ""
        if stijl.startswith(("heading", "kop", "title", "titel")):
            delen.append(f"## {tekst}")
        elif "list" in stijl or "lijst" in stijl:
            delen.append(f"- {tekst}")
        else:
            delen.append(tekst)
    for tabel in doc.tables:  # tabellen, zoals een beoordelingsschema
        for rij in tabel.rows:
            cellen = list(dict.fromkeys(c.text.strip() for c in rij.cells if c.text.strip()))
            if cellen:
                delen.append(" | ".join(cellen) + ".")
    return "\n\n".join(delen)


def naar_tekst(naam: str, data: bytes) -> str:
    soort = Path(naam).suffix.lower()
    if soort == ".pdf":
        return pdf_naar_tekst(data)
    if soort == ".docx":
        return docx_naar_tekst(data)
    if soort in (".txt", ".md"):
        return data.decode("utf-8", errors="replace")
    if soort == ".doc":
        raise ValueError("Oude .doc-bestanden werken niet. Sla het in Word op als .docx of PDF.")
    raise ValueError(f"Dit soort bestand ({soort or 'onbekend'}) kan de spin nog niet lezen.")


def bewaar_document(naam: str, data: bytes) -> Path:
    tekst = naar_tekst(naam, data)
    titel = Path(naam).stem
    RESULTATEN.mkdir(exist_ok=True)
    pad = RESULTATEN / f"document-{bestandsnaam(titel)}.md"
    pad.write_text(
        f"# {titel}\n\nBron: Document: {Path(naam).name}\n"
        f"Opgehaald: {datetime.now():%Y-%m-%d %H:%M}\n\n---\n\n{tekst}",
        encoding="utf-8",
    )
    print(f"{len(tekst.split())} woorden opgeslagen in {pad}")
    return pad


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Gebruik: python documenten.py <bestand.pdf|.docx|.txt>")
        sys.exit(1)
    bestand = Path(sys.argv[1])
    try:
        bewaar_document(bestand.name, bestand.read_bytes())
    except (OSError, ValueError) as fout:
        sys.exit(f"Lukt niet: {fout}")
