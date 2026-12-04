# OpravaBytov.sk 🏠
> Slovenský cenový sprievodca rekonštrukciami 2026, interaktívna kalkulačka nákladov a prémiové digitálne aktívum na predaj alebo prenájom.

[![GitHub Pages Deployment](https://img.shields.io/badge/Deploy-GitHub%20Pages-blue?style=flat&logo=github)](https://kasperek1ppzzs-ops.github.io/opravabytov-sk/)
[![Cloudflare Ready](https://img.shields.io/badge/Cloudflare-Ready-orange?style=flat&logo=cloudflare)](https://opravabytov.sk)
[![License](https://img.shields.io/badge/License-Proprietary-gold?style=flat)](LICENSE)

---

## 🎯 Účel a stratégia projektu

Projekt **OpravaBytov.sk** je navrhnutý s dvojakým strategickým cieľom:

1. **Pre verejnosť a Google SEO:**
   * Autoritatívny informačný portál o nákladoch na rekonštrukcie bytov, kúpeľní a jadier v SR v roku 2026.
   * **Real-time cenová kalkulačka:** Okamžitý rozpad nákladov na prácu, materiál a dĺžku realizácie podľa m², dispozície a remesiel s možnosťou PDF exportu/tlače.
   * **Interaktívny Before/After posuvník:** Názorná vizuálna transformácia starého jadra na moderný interiér.
   * **Regionálny cenový radar:** Trhové ceny za m² v krajských mestách SR (Bratislava, Košice, Žilina, Poprad, Trnava, Nitra, Banská Bystrica, Prešov).
   * **6-krokový harmonogram a FAQ:** Tipy k statike, stavebnému ohláseniu a bezpečným platbám.

2. **Pre stavebné firmy a investorov (Monetizácia):**
   * Diskrétny, vysoko konverzný predajný portál (`predaj.html`).
   * **3 flexibilné modely spolupráce:**
     * **Jednorazový odkup (Predaj):** 1 490 € (trvalý prepis držiteľa v SK-NIC).
     * **Mesačný prenájom (Lease):** 50 € / mesiac (presmerovanie na firemný web alebo kontakty na portáli).
     * **Nájom s odkúpením (Rent-to-own):** 149 € / mesiac na 12 mesiacov.

---

## 🚀 Technologický stack s nulovými nákladmi (0 € Hosting)

Web je navrhnutý ako moderná, ultra-rýchla statická aplikácia bez potreby platenej databázy alebo drahého PHP webhostingu:

* **HTML5:** Čisté sémantické značkovanie optimalizované pre Google Core Web Vitals.
* **CSS3:** Moderný dizajnový systém (Deep Slate, blueprint grid, glassmorphism, responzívny layout, print štýly).
* **Vanilla JavaScript:** Bleskurýchly výpočtový algoritmus bez ťažkých knižníc.
* **Hosting:** GitHub Pages & Cloudflare Pages – **0 € mesačne doživotne**.
* **SSL / HTTPS:** Automaticky zadarmo.

---

## 🌐 Zachovanie SEO histórie (presmerovania starých adries)

Doména `opravabytov.sk` v minulosti obsahovala web stavebnej firmy. Produkčný web beží na **Websupporte (Apache)**. Serverové presmerovania zabezpečuje verzovaný súbor `.htaccess`, vrátane `/pages` a `/pages/` na `https://opravabytov.sk/`. Súbor `_redirects` je určený pre Cloudflare Pages. HTML presmerovania zostávajú ako záloha pre hosting bez Apache:

HTTP aj `www` varianty sa cez `.htaccess` trvalo presmerujú (301) na `https://opravabytov.sk` so zachovaním cesty a parametrov URL. Detekcia HTTPS používa hlavičku `X-Forwarded-Proto` podľa konfigurácie proxy Websupportu. Kontrola po nasadení overuje všetky tri nekanonické kombinácie protokolu/domény, zachovanie parametrov aj dostupnosť hlavných HTTPS stránok bez slučky.

| Pôvodná historická URL | Presmerovanie | Súbor |
|-------------------------|---------------|-------|
| `/pages/rekonstrukcie`  | `/` | `pages/rekonstrukcie.html` |
| `/pages/galeria` | `/#porovnanie` | `pages/galeria.html` |
| `/blogs/news/oplati-sa-velka-rekonstrukcia-bytu` | `/` | `blogs/news/oplati-sa-velka-rekonstrukcia-bytu.html` |
| `/pages/contact` | `/#kontakt` (otvorí kontaktný formulár) | `pages/contact.html` |

Staré adresy bez obsahovej náhrady (napr. `/pages/hodinovy-majster`) zámerne vracajú 404 – presmerovanie nesúvisiacej stránky na úvod by Google vyhodnotil ako „soft 404“. Ak sa web presunie na Cloudflare Pages, `_redirects` sa uplatní automaticky.

## Automatické nasadzovanie na Websupport

Workflow **Deploy to Websupport** (`.github/workflows/websupport-package.yml`) po pushi do `main` vytvorí a overí balík vrátane `.htaccess`. Ak je repository variable `WEBSUPPORT_DEPLOY_ENABLED` nastavená na `true`, nahrá ho cez SFTP na `opravabytov.sk:22` do `/opravabytov.sk/web`. Workflow možno spustiť aj ručne z vetvy `main`. Pôvodný `deploy.yml` je samostatný GitHub Pages workflow, nie produkčné nasadzovanie na Websupport.

### Jednorazové zapojenie

1. V **Settings → Secrets and variables → Actions** pridaj repository secret `WEBSUPPORT_SFTP_PASSWORD`: heslo existujúceho účtu `codex.opravabytov.sk.opravabytov.sk`. Heslo nepatrí do súborov repozitára ani do logov.
2. Over, že GEO/IP ochrana SFTP účtu povoľuje GitHub runner. Po schválení vlastníkom sú povolené Slovensko, Česko a USA; prvý úspešný GitHub runner bežal v regióne `centralus`. GEO ochrana zostáva zapnutá. Prípadné ďalšie rozšírenie ochrany vyžaduje súhlas vlastníka; workflow ochrany nemení.
3. Serverový verejný SSH kľúč je pripnutý v `.github/websupport_known_hosts` (získaný zo servera 3. 12. 2026). Zmena kľúča zastaví prihlásenie; nový kľúč najprv over u poskytovateľa.
4. Nastav repository variable `WEBSUPPORT_DEPLOY_ENABLED=true`, spusti workflow a over úspech jobu `deploy`. Kým variable chýba, vytvorí sa iba balík a produkčné nasadenie sa preskočí.

Nasadzovanie bolo aktivované 3. 12. 2026. Prvý úspešný produkčný prenos: [beh #7, pokus 2](https://github.com/kasperek1ppzzs-ops/opravabytov-sk/actions/runs/47096767028), 22 súborov overených spätným čítaním a úspešné HTTP kontroly. Záloha tohto prenosu: `/opravabytov.sk/deploy-backups/47096767028-2.zip`.

### Priebeh a návrat

Nasadenia sa neprekrývajú. Skript overí cieľový adresár a vytvorí ZIP zálohu menených súborov mimo verejného webu v `/opravabytov.sk/deploy-backups/<run-id>-<attempt>.zip`. Prenesie aj `.htaccess`, spätným čítaním overí súbory a skontroluje HTTP 200 na úvode a dvoch článkoch aj presmerovanie 301 pre `/pages` a `/pages/` s www aj bez www.

Pri chybe prenosu alebo HTTP kontroly sa pokúsi automaticky obnoviť súbory zmenené týmto behom. Pri strate SFTP spojenia môže byť potrebná ručná obnova zo zálohy: existujúce súbory sú v ZIP, zoznam nových súborov obsahuje `NEW_FILES.txt`. Záloha neobsahuje nezmenené ani nesúvisiace súbory. Skript neodstraňuje staré súbory mimo balíka. Prenos nie je atómová výmena celého webu; počas krátkeho nahrávania môžu byť dostupné rôzne verzie súborov. Po každom úspešnom nasadení a HTTP kontrole (aj pri behu bez zmien) sa automaticky udržiava najviac **10 spravovaných ZIP záloh**. Chránená je záloha bezprostredne pred posledným úspešným nasadením, na ktorú ukazuje `.last-successful-backup`; doplní ju deväť najnovších ostatných záloh podľa času zmeny. Čistenie sa nespustí pri neúspešnom nasadení ani neúspešnej HTTP kontrole. Pri sérii zlyhaní preto môže počet dočasne prekročiť limit.

Čistenie sa týka iba bežných súborov `<run-id>-<attempt>.zip` priamo v `/opravabytov.sk/deploy-backups`. Ručné zálohy s inými názvami, podadresáre a symbolické odkazy sa nemažú. Staršie zálohy bez potvrdeného ukazovateľa obnovy sa pri prekročení limitu ponechajú s upozornením; ukazovateľ vznikne pri najbližšom úspešnom nasadení so zmenami. Chyba čistenia vydá upozornenie a nevráti úspešne nasadený web späť.

Zálohy sú rozdielové, nie desať úplných kópií webu. Na bezprostredný návrat použi chránenú zálohu: obnov súbory zo ZIP a odstráň súbory uvedené v `NEW_FILES.txt`, ktoré dané nasadenie pridalo. Pre návrat o viac úspešných verzií treba zálohy aplikovať v opačnom poradí nasadení; preferovaný postup je revert zmeny v Gite a nové nasadenie. Retencia je podľa počtu, nie celkového počtu bajtov, preto pri výraznom raste veľkosti webu skontroluj aj využitie hostingu.

Pre núdzové zastavenie nastav `WEBSUPPORT_DEPLOY_ENABLED=false`. Zastaví to ďalšie nasadenia; už bežiaci prenos tým neprerušíš. Na návrat k predchádzajúcej verzii preferuj revert príslušnej obsahovej zmeny v `main` a nové nasadenie. Workflow ručne nespúšťaj nad starým commitom mimo `main`.

Artifact `websupport-package` ostáva dostupný 30 dní ako ručná záloha postupu. Obsahuje vnútorný `websupport.zip`; pri ručnom nahrávaní ho rozbaľ priamo do `/opravabytov.sk/web` vrátane skrytého `.htaccess`. Samotné nahratie ZIP bez rozbalenia web neaktualizuje.

## ⚙️ Ako prepojiť doménu na Cloudflare Pages (Krok za krokom)

1. Vytvorte bezplatný účet na [Cloudflare.com](https://dash.cloudflare.com).
2. Zvoľte **Workers & Pages** &rarr; **Create application** &rarr; **Pages** &rarr; **Connect to Git**.
3. Vyberte repozitár `opravabytov-sk` a kliknite na **Begin setup**.
4. Build settings ponechajte predvolené (Build command prázdny, Output directory: `.`).
5. Po nasadení prejdite do záložky **Custom domains** a zadajte `opravabytov.sk`.
6. Cloudflare vám vygeneruje 2 nameservery (napr. `alice.ns.cloudflare.com`), ktoré jednoducho skopírujete do administrácie registrátora domény (Websupport / SK-NIC).

---

## 📁 Štruktúra projektu

```text
├── .github/
│   └── workflows/
│       └── deploy.yml        # Automatický GitHub Pages deployment
├── assets/
│   ├── css/
│   │   └── style.css         # Dizajnový systém, kalkulačka, print
│   └── js/
│       └── main.js           # Výpočtový engine, before/after slider, modaly
├── index.html                # Hlavný portál a interaktívny kalkulátor
├── predaj.html               # Akvizičná a prenájmová stránka pre firmy
├── 404.html                  # Vlastná chybová stránka
├── CNAME                     # Konfigurácia domény pre GitHub Pages
├── _redirects                # Pravidlá 301 presmerovaní pre Cloudflare
└── README.md                 # Dokumentácia projektu
```

---
*© 2026 OpravaBytov.sk. Všetky práva vyhradené.*
