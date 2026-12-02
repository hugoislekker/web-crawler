# Wat een goede web crawler nodig heeft

1. **Netjes zijn tegen websites.** Lees `robots.txt` (staat al aan), wacht even tussen verzoeken en haal niet honderden pagina's per seconde op. Anders word je geblokkeerd.
2. **Regels en wetten.** Lees de gebruiksvoorwaarden van een site. Kopieer geen artikelen om ze opnieuw te publiceren, en verzamel geen persoonsgegevens.
3. **Alleen de hoofdtekst.** Menu's, advertenties en cookiemeldingen weghalen, zodat de samenvatting over het artikel gaat. (Zit erin.)
4. **JavaScript-pagina's.** Veel moderne sites laden tekst pas in de browser. Crawl4AI gebruikt een echte browser, dus dat werkt.
5. **Foutafhandeling.** Pagina's die niet laden, time-outs, 404's: de crawler moet doorgaan en melden wat misging.
6. **Geen dubbel werk.** Bijhouden welke pagina's al zijn opgehaald (belangrijk bij stap 3 en 4).
7. **Grenzen bij een hele website.** Een maximum aantal pagina's en maximale diepte, en binnen hetzelfde domein blijven.
8. **Opslaan met bron.** Bij elk artikel de URL en datum bewaren, handig voor je bronvermelding.
9. **Betaalmuren en logins.** Daar komt een crawler meestal niet langs, en dat hoort ook zo.
