Projekt BPC-KOM — Pavel Pernička, VUT ID 296283

Hlavní výstup: projekt.pdf
Zdroj dokumentu: projekt.tex (XeLaTeX, A4 na šířku podle šablony)

Sestavení z adresáře latex:
    make
nebo:
    latexmk -xelatex -interaction=nonstopmode -halt-on-error projekt.tex

Ověření údajů přímo v původním PCAPNG:
    make verify
Skript používá pouze standardní knihovnu Pythonu 3 a příkaz openssl.
Kontroluje SHA-256 vstupu, rozdělení 41 rámců, ICMP MTU a data,
TCP spojení a DNS záznamy, DHCPv6 parametry, veřejný RSA klíč
a dešifrování i zpětné zašifrování vložené zprávy.

obrazky/ — skutečné výřezy Wiresharku 4.4.7 a jeho export grafu toku.
Snímky byly pořízeny nad původním souborem v izolovaném virtuálním
X11 displeji (Xvfb), ovládáním Wiresharku pomocí xdotool a zachycením
pomocí ImageMagick import. Ořezává se pouze okolí; obsah není upraven.
Červené rámečky se do výsledného PDF přidávají vektorově pomocí TikZ
v projekt.tex; původní data zůstávají čitelná. Graf toku je vektorový
export funkce Statistics > Flow Graph s filtrem tcp.stream == 0.

Mapování obrázků:
01: filtr icmp, seznam rámců 1–4
02: rámec 2, rozbalený ICMP detail s MTU
03: tcp.stream == 0, seznam 5–15 (doplňkový snímek; v protokolu je místo něj graf)
04: rámec 10, hlavička DNS odpovědi
05: rámec 10, poslední TXT záznam SPF
06: tcp.stream == 1, seznam 16–26
07: rámec 21, DMARC TXT
08: tcp.stream == 2, seznam 27–37
09: rámec 32, jméno DKIM záznamu, TTL a délky; celý klíč je v podklady/dkim.txt
10: dhcpv6, seznam 38–41
11: rámec 41, IA_NA, IA Address, DNS a volba 65001
12: rámec 41, bajty nestandardní volby 65001
13: rámec 1, bajty ICMP dat s klíčem
14_dns_graf.pdf: graf prvního DNS/TCP spojení, bez vedlejšího sloupce komentářů
15_dmarc_graf.pdf: graf druhého DNS/TCP spojení; export z Wiresharku
    s filtrem tcp.stream == 1, včetně všech 11 zpráv

Čísla v názvech obrázků nejsou čísla obrázků v dokumentu. Číslování
v dokumentu automaticky řídí LaTeX podle pořadí vložení.

podklady/pakety.txt, pakety.json — detailní export TSharku.
podklady/prehled.tsv — základní pole paketů.
podklady/overeni.json — reprodukovatelný výsledek ověřovacího skriptu,
včetně celého souboru TXT záznamů a vložené zprávy.
podklady/dkim.txt — úplný zachycený DKIM záznam.

Původní soubory v nadřazeném adresáři nebyly upraveny.

Porovnání šifer a režimů uvedené v části 6:
    bash skripty/porovnat_sifry.sh
Používá Bash, xxd a OpenSSL s providery default a legacy (pro SEED).
Skutečný výstup je uložen v podklady/porovnani-sifer.txt.

Poslední stránka obsahuje všech 41 paketů v původním pořadí.
Podklady k tabulce: podklady/prehled-vsech-paketu.tsv.
Sloupec Info je stručný výběr polí ze záznamu, komentář vysvětluje děj.
