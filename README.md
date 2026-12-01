# INCIDENT OPS · TA04 / G07

Projecte de Programació i Llenguatges de Marques · ASIXc1D · ITB · curs 2026/27.
Autors: Alexander Valyaev i Gabriel Ponzi.

## Com començar

Aquesta és la versió definitiva ITB del codi, amb una demostració **sintètica** de 1.200 registres. El ZIP públic no conté les dades originals; el ZIP privat de lliurament les conserva sense modificar el contingut i inclou una còpia exacta del ZIP original. La demostració no és evidència de la recollida F1.

Obre `web/index.html` amb un navegador. També pots servir-lo localment (sense publicar-lo):

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory web
```

Navega a `http://127.0.0.1:8000/`. Tanca el servidor amb Ctrl+C.

### Linux, macOS o WSL

```bash
chmod +x startup.sh
./startup.sh setup
./startup.sh demo
./startup.sh console -f demo/incidencies.xml --informe
```

El script detecta Python 3.10+ i verifica la biblioteca estàndard abans de cada ordre. Reutilitza un entorn virtual existent o el Python del sistema. El nucli no necessita paquets externs ni Internet. `./startup.sh setup --with-qr`, `./startup.sh qr` i `./startup.sh legacy-console` comproven la versió i importació de qrcode; només si falta o és insuficient creen/reutilitzen `.venv` i instal·len el paquet necessari. No actualitzen pip ni instal·len paquets globalment. No instal·la ni executa automatitzacions de formularis. `./startup.sh serve` obre un servidor local; `./startup.sh test` comprova l'exportació JSON. Sense dades originals, `console` usa la demo automàticament.

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe src\incidencies.py -f demo\incidencies.xml --generate-web --demo
.\.venv\Scripts\python.exe src\incidencies.py -f demo\incidencies.xml --informe
```

## Dades originals i lliurament (només local)

1. Conserva els fitxers originals del ZIP inicial en una carpeta privada. Recupera `data/incidencies.csv` i `data/incidencies.xml` **sense canviar-ne el contingut**. La conversió CSV→XML no s'ha executat ni modificat amb IA, tal com indica l'enunciat (p. 6). Comprova l'XML i completa el diagrama manualment.
2. Copia els originals a la carpeta `data/` d'aquesta versió local, fora de qualsevol publicació. Si vols conservar el JSON anterior, fes-ne una còpia de seguretat abans de canviar el nom d'`incidencies_netes.json` a `incidencies.json`.
3. Executa `./startup.sh console` i utilitza el menú d'exportació. Alternativament: `./startup.sh console --json data/incidencies.json`. Si existeix, tria S (sobreescriure), A (afegir sense repetir ID) o C (cancel·lar). Els modes explícits `--json-mode overwrite` i `--json-mode append` són útils per a proves controlades.
4. `./startup.sh web` amb l’XML original genera `local-web/index.html` i `local-web/informe.html`, fora del web públic. Si no hi ha originals, genera la demo pública. També pots indicar un XML explícit amb `-f`. Només `./startup.sh demo` genera el web públic amb les dades sintètiques. La plantilla no conté dades.
5. Revisa l'enunciat i afegeix les evidències autèntiques, els documents separats i el material de presentació. No presentis les dades de demostració com a respostes reals.

L'exportador JSON conserva els registres anteriors en mode append i evita introduir ID repetits (compara també ID textuals/numèrics). Escriu un fitxer temporal abans de substituir l'original. En cas de JSON existent invàlid, no el sobreescriu en mode append. L'exportació del navegador és independent i inclou els registres de la selecció.

## Estructura

- `src/incidencies.py`: lectura XML, processament, estadístiques, consola i generació del panell.
- `src/procesar_xml.py`: menú de consola alternatiu original; QR opcional.
- `src/csv_to_xml.py`: conversor original, sense canvis; activitat que els alumnes han de realitzar i verificar fora de la IA.
- `src/forms.py`, `src/descargar_csv.py`: scripts originals conservats al paquet privat i al ZIP original, no inclosos al paquet públic. No s’han executat ni comprovat funcionalment; no són necessaris per al panell ni el processament principal.
- `web/plantilla.html`: única plantilla del panell, amb JavaScript natiu.
- `web/style.css`: sistema visual INCIDENT OPS, tema fosc i clar.
- `web/index.html`, `web/informe.html`: informes generats (demo).
- `demo/incidencies.csv`, `demo/incidencies.xml`, `demo/incidencies.json`: dades sintètiques de prova, separades de les dades acadèmiques.
- `startup.sh`: entorn local i ordres.
- `tests/`: proves de l'exportació i verificació visual local.

## Panell de control

Inspiració visual Hack The Box i organització analítica Power BI. Set vistes: visió general, distribució, temporal, creuaments, llocs i equips, qualitat de dades i explorador. Inclou indicadors, gràfics de línies, donut, barres, mapa de calor, filtres, cerca, paginació, exportació i detalls. Català, castellà i anglès; mode fosc i clar.

Els KPI de qualitat compten tots els registres que compleixen els altres filtres, independentment del selector d'estat. Els altres gràfics respecten el selector d'estat. Els usuaris afectats són la suma d'impactes declarats, no persones úniques. L'índex d'aprofitament és (vàlids sense correcció + vàlids corregits) / total. El mapa de calor utilitza el dia i hora de notificació. La gravetat existent és una aproximació basada en l'impacte d'usuaris, no una severitat oficial.

## Diagrama orientatiu del model XML

Estructura derivada dels camps definits al lector Python (cal verificar-la amb l'XML original manualment):

```text
incidencies
└── incidencia [@id]
    ├── marca_temporal
    ├── data_de_la_incidencia
    ├── usuari_afectat
    ├── departament
    ├── tipus_dequip
    ├── ubicacio
    ├── numero_dinventari
    ├── categoria_de_lavaria
    ├── descripcio_de_la_incidencia
    ├── usuaris_afectats
    └── contacte_del_tecnic_assignat
```

## Privacitat i publicació

**Puja només el contingut del ZIP `TA04-ITB-GitHub.zip`, no el ZIP privat.**

1. Descomprimeix-lo i situa els fitxers de la carpeta del projecte a l’arrel del repositori (inclosa `.github/`).
2. A GitHub, Settings → Pages → Build and deployment → Source: GitHub Actions.
3. Fes push a `main` o `master`, o executa manualment el workflow des d’Actions.
4. El workflow comprova Bash i el JSON, regenera la demo i publica només `index.html`, `informe.html`, `style.css` i `.nojekyll`. No cal cap servidor Python al lloc publicat.

No publiquis les dades originals ni els informes privats. `.gitignore` exclou `data/` (CSV/XML/JSON), `local-web/`, `original/` i ZIP. Això no elimina dades que ja hagin estat pujades o seguides per Git: revisa l’historial del repositori existent abans de fer-lo públic. No s’ha fet push ni desplegament remot. El servidor local es vincula a 127.0.0.1.

## Verificacions i limitacions

Consulta `AUDITORIA.md`. Les proves es van fer amb la demo, no amb les respostes originals. El navegador del laboratori no permetia navegar a URLs locals; s'ha provat el mateix HTML amb el CSS incorporat en memòria via Playwright. No s'ha verificat el desplegament GitHub Pages ni la descàrrega QR opcional quan el paquet falta. Els scripts de formularis no es van executar.

## Edició ITB · informe imprimible

- Identitat visual inspirada en el blau `#0040FF` del logotip del centre que figura a l'enunciat TA04. El símbol i el logotip complet s'han extret d'aquell document. «ASIX · CIBERSEGURETAT» és una etiqueta del projecte, no un logotip oficial independent de l'àrea.
- El botó **Imprimeix / PDF** de la barra superior (icona d'impressora en pantalles petites) obre el diàleg d'impressió. També funciona Ctrl+P. Tria A4, desa com a PDF si vols un arxiu, i desactiva les capçaleres i peus de pàgina del navegador per evitar duplicar els peus del document.
- L'informe es calcula a partir dels filtres actius i consta de resum executiu, anàlisi i qualitat de dades. Els KPI de qualitat consideren tots els estats que compleixen els altres filtres, mentre que les distribucions respecten la selecció. Les dades sintètiques s'identifiquen explícitament en cada pàgina. No s'imprimeix el llistat complet d'incidències; l'explorador permet exportar-lo en CSV o JSON.
- La plantilla conté el logotip incrustat i l'informe; `./startup.sh demo` regenera `web/index.html` i `web/informe.html` sense perdre el disseny. El CSS és compartit. No requereix connexió externa.
- Comprovació amb Chromium i 1.200 registres sintètics: set vistes a 320, 390, 768, 1024, 1366, 1440 i 1920 px (1440 vista general); PDF A4 de tres pàgines; filtres, selecció buida, tres idiomes i botó d'impressió. No s'han comprovat les dades originals ni la impressió en tots els navegadors o amb etiquetes excepcionalment llargues.
