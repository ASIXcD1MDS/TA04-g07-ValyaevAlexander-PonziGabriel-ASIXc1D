# TA04 – Programació i Llenguatges de Marques

Grup 07 · ASIXc1D · Alexander Valyaev i Gabriel Ponzi

## Exercicis

| Exercici | Fitxers |
|---|---|
| 1 | Google Forms i Sheets; `src/TA04_1_descargar_csv.py`; `data/TA04_1_incidencies.csv` |
| 2 | `src/TA04_2_csv_to_xml.py`; `data/TA04_2_incidencies.xml`; `TA04_2_1_arbre_xml.png` |
| 3 | `src/TA04_3_procesar_xml.py` (importa funcions de l'exercici 4); web opcional |
| 4 | `src/TA04_4_incidencies.py`; `data/TA04_4_incidencies.json` |
| 5 | ZIP, captures, material i presentació oral (màxim 4 minuts) |

## Execució

Python 3.10+; Bash (Linux/macOS o Git Bash/WSL en Windows). Els exercicis 2–4 no requereixen paquets externs, excepte QR opcional. Si falten dependències externes, els auxiliars utilitzen `startup.sh` i un entorn virtual.

```bash
bash startup.sh setup
python3 src/TA04_1_descargar_csv.py
python3 src/TA04_2_csv_to_xml.py
python3 src/TA04_3_procesar_xml.py
python3 src/TA04_4_incidencies.py
```

L'exercici 3 mostra un menú en una terminal interactiva; `--informe` mostra totes les estadístiques. L'opció 14 exporta JSON. L'exercici 4 s'executa sense menú general, i pregunta si cal sobreescriure, afegir sense repetir ID o cancel·lar si el JSON existeix. El CSV i l'XML poden indicar-se com arguments; l'exercici 4 accepta `-o RUTA` per al JSON. Si el CSV no té columna ID, l'ID es basa en l'ordre de les files; no reordeneu files antigues abans d'afegir.

## Web opcional

`bash startup.sh web` genera la web local amb l'XML de `data/` a `local-web/index.html`. Es pot obrir directament, sense servidor ni Internet. Opcionalment, `bash startup.sh serve` la regenera i la serveix a http://127.0.0.1:8000. `web/` conté una demostració amb dades fictícies, publicada per GitHub Actions sense llegir `data/`. `bash startup.sh serve-demo` serveix aquesta demostració. Activeu GitHub Pages amb GitHub Actions si cal.

## Lliurament i privacitat

Els noms interns de les dades tenen prefix TA04. L'enunciat exigeix literalment `incidencies.csv`, `incidencies.xml` i `incidencies.json`: lliureu també aquests tres fitxers amb els noms exactes, sense prefix (la descàrrega separada de dades originals els conté). Si el professor vol els noms exactes dins del ZIP del projecte, podeu indicar-los explícitament en executar els scripts: `python3 src/TA04_2_csv_to_xml.py data/incidencies.csv data/incidencies.xml`; `python3 src/TA04_4_incidencies.py data/incidencies.xml -o data/incidencies.json`. L'exercici 3 també accepta `data/incidencies.xml` com argument.

No publiqueu dades personals ni el ZIP privat en un repositori públic. `.gitignore` no protegeix fitxers ja versionats ni pujades manuals. Si ja s'han publicat, consulteu el professor sobre com restringir l'accés i gestionar l'historial. El PDF limita l'ús d'IA per a la transformació de dades reals: executeu i comproveu localment la conversió i l'exportació. Feu una còpia del JSON antic abans de sobreescriure'l. Cal aportar les captures amb el nom d'usuari o la foto de perfil, el formulari i full de càlcul, i el material de presentació.

**Versió pública:** les dades de `data/` són fictícies, exclusivament per provar el projecte. No substituïu aquestes dades per dades reals en GitHub públic.

### Web local sense connexió

Al menú de `TA04_3_procesar_xml.py`, l'opció 13 prova GitHub Pages i, si no està disponible, obre el panell local. L'opció 15 força el mode local sense consultar Internet. També es pot executar `python src/TA04_3_procesar_xml.py --web-local`. El panell es genera a `local-web/index.html` amb les dades del fitxer XML seleccionat i es pot obrir directament al navegador, sense servidor ni paquets addicionals. El mode local no envia dades a Google Translate; conserva la traducció integrada de les categories i descripcions reconegudes. El QR de GitHub necessita connexió per visitar la pàgina. El generador és al mateix `TA04_3_procesar_xml.py`: les dades es llegeixen de l’XML seleccionat i l’HTML i el CSS es carreguen de les plantilles de `web/`. No es genera cap JSON auxiliar. Per només generar l’HTML, feu servir `python src/TA04_3_procesar_xml.py --generate-web`. Es pot indicar una altra ruta XML amb `-f RUTA`, i marcar dades fictícies amb `--demo`. La URL pública es deriva de l’origen GitHub, si existeix; es pot canviar amb `--url-web URL` o `TA04_URL_WEB`. No publiqueu `local-web/`, que pot contenir dades personals i està exclòs de Git.
