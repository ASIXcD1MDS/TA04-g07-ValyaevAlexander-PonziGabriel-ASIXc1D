CANVIS PER FER EL DASHBOARD DINAMIC

Fitxers inclosos:
- src/incidencies.py: genera incidencies.json separat de l'HTML.
- web/plantilla.html: carrega les dades amb fetch('./incidencies.json').
- startup.sh: afegeix l'ordre publish.
- .github/workflows/pages.yml: genera les dades a Actions i desplega web/.

INSTAL·LACIÓ
1. Substitueix src/incidencies.py pel fitxer inclòs.
2. Substitueix web/plantilla.html pel fitxer inclòs.
3. Substitueix startup.sh pel fitxer inclòs (mantén el permís executable).
4. Copia .github/workflows/pages.yml a .github/workflows/pages.yml.
   Desactiva o elimina l'antic workflow que també desplega Pages per evitar
   dos desplegaments simultanis.
5. Confirma que data/incidencies.xml existeix al repositori i conté les dades
   que vols publicar. El workflow falla expressament si no hi és.
6. Executa localment: ./startup.sh publish
   Això genera web/index.html, web/informe.html i web/incidencies.json.
7. Fes commit i push dels fitxers modificats.

IMPORTANT SOBRE PRIVACITAT
El fitxer incidencies.json conté totes les dades transformades i serà públic
amb GitHub Pages. Revisa que el XML no contingui noms, ubicacions, inventaris
ni informació personal/confidencial que no vulguis publicar.

La plantilla ja no incorpora els registres dins del HTML. El HTML descarrega
incidencies.json en temps d'execució. Cal servir-lo via HTTP (GitHub Pages o
python -m http.server), no obrint el fitxer directament amb file://.
