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

| Pôvodná historická URL | Presmerovanie | Súbor |
|-------------------------|---------------|-------|
| `/pages/rekonstrukcie`  | `/` | `pages/rekonstrukcie.html` |
| `/pages/galeria` | `/#porovnanie` | `pages/galeria.html` |
| `/blogs/news/oplati-sa-velka-rekonstrukcia-bytu` | `/` | `blogs/news/oplati-sa-velka-rekonstrukcia-bytu.html` |
| `/pages/contact` | `/#kontakt` (otvorí kontaktný formulár) | `pages/contact.html` |

Staré adresy bez obsahovej náhrady (napr. `/pages/hodinovy-majster`) zámerne vracajú 404 – presmerovanie nesúvisiacej stránky na úvod by Google vyhodnotil ako „soft 404“. Ak sa web presunie na Cloudflare Pages, `_redirects` sa uplatní automaticky.

## Nasadzovanie na Websupport

Produkčný adresár je `/opravabytov.sk/web`. Web sa nahráva ručne cez WebFTP/FTP; existujúci workflow `deploy.yml` nasadzuje iba na GitHub Pages.

Workflow **Package for Websupport** (`.github/workflows/websupport-package.yml`) po každom pushi do `main` alebo ručnom spustení vytvorí overený balík `websupport.zip`. Obsahuje verejné súbory webu aj explicitne zahrnutý `.htaccess`; nezahŕňa Git metadáta ani workflow súbory. Kontrola musí potvrdiť zhodu `.htaccess` s repozitárom aj prítomnosť opravy `/pages`, inak balík nebude publikovaný.

1. V GitHub **Actions → Package for Websupport** otvor úspešný beh požadovaného commitu.
2. Stiahni artifact **websupport-package**. Z rozbaleného artifactu získaj vnútorný súbor `websupport.zip`.
3. Zálohuj aktuálny web a na Websupporte rozbaľ obsah `websupport.zip` priamo do `/opravabytov.sk/web`, s prepísaním existujúcich súborov vrátane `.htaccess`. Pri lokálnom rozbalení a FTP prenose vyber aj skryté súbory. Samotné nahratie ZIP bez rozbalenia web neaktualizuje.
4. Over, že `https://www.opravabytov.sk/pages` aj `https://opravabytov.sk/pages/` vracajú 301 na `https://opravabytov.sk/` a úvodná stránka aj články vracajú 200.

Balík sa pripravuje automaticky, ale tento workflow sa neprihlasuje na Websupport ani tam nič nenahráva. Artifact sa uchováva 30 dní; neskôr ho možno znovu vytvoriť spustením workflow. Pri zmene konfigurácie na hostingu aktualizuj aj `.htaccess` v repozitári pred ďalším nasadením.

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
