<div align="center">

# 🛠️ TA04 — IT Incident Management & Analytics

### Programming and Markup Languages · ASIXc1D · Group 07

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
![XML](https://img.shields.io/badge/XML-Data%20Processing-E34F26?style=for-the-badge)
![JSON](https://img.shields.io/badge/JSON-Data%20Exchange-333333?style=for-the-badge&logo=json)
![HTML5](https://img.shields.io/badge/HTML5-Interactive%20Web-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS-Responsive%20UI-1572B6?style=for-the-badge&logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Analytics-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Offline](https://img.shields.io/badge/Offline-Supported-2EA44F?style=for-the-badge)

[![Deploy web to GitHub Pages](https://github.com/ASIXcD1MDS/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/actions/workflows/pages.yml/badge.svg)](https://github.com/ASIXcD1MDS/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/actions/workflows/pages.yml)

**Alexander Valyaev · Gabriel Ponzi**  
Institut Tecnològic de Barcelona · Academic year 2026–2027

[🌐 Live web dashboard](https://asixcd1mds.github.io/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/) · [🚀 Quick start](#quick-start) · [📂 Project structure](#project-structure) · [📦 Assignment deliverables](#assignment-deliverables)

</div>

---

## Overview

TA04 is an IT and audiovisual incident management project that collects incident reports through Google Forms, stores them in Google Sheets, converts CSV records into XML, analyses the resulting data in Python, and exports validated records and discarded incidents to JSON.

The project includes a colour-coded terminal interface and an optional interactive web dashboard. The dashboard reads XML and JSON directly over HTTP; the optional offline report can still be generated and opened without a server or additional Python packages.

## Data pipeline

```mermaid
flowchart LR
    A[Google Forms] --> B[Google Sheets]
    B --> C[CSV]
    C --> D[Python CSV to XML]
    D --> E[XML]
    E --> F[Validation and processing]
    F --> G[Terminal statistics]
    F --> H[JSON export]
    E --> I[Integrated web generator]
    I --> J[Offline HTML report]
    E --> K[Static dashboard]
    H --> K
    K --> L[GitHub Pages]
    classDef source fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef process fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef output fill:#dcfce7,stroke:#16a34a,color:#052e16
    class A,B,C,E source
    class D,F,I process
    class G,H,J,K,L output
```

## Assignment deliverables

| Task | Objective | Main files / evidence |
| :--: | --- | --- |
| **01** | Collect at least 10 fields per incident using Google Forms and Google Sheets | `TA04_1_descargar_csv.py`, `TA04_1_incidencies.csv`, form and spreadsheet evidence |
| **02** | Convert CSV to XML and document the XML tree | `TA04_2_csv_to_xml.py`, `TA04_2_incidencies.xml`, `TA04_2_1_arbre_xml.png` |
| **03** | Validate and analyse XML; display meaningful statistics | `TA04_3_procesar_xml.py`, terminal evidence; optional web interface |
| **04** | Create, overwrite or append to JSON without duplicate IDs | `TA04_4_incidencies.py`, `TA04_4_incidencies.json` |
| **05** | Submit the project and present the results | Full project ZIP, individual files, screenshots and presentation material |

> The assignment specifies the exact submission names `incidencies.csv`, `incidencies.xml` and `incidencies.json`. The repository uses task prefixes for internal organisation; submit copies with the exact required names in Classroom. The oral presentation is limited to four minutes.

## Project structure

```text
TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/
├── .github/
│   └── workflows/
│       └── pages.yml
├── data/
│   ├── TA04_1_incidencies.csv
│   ├── TA04_2_incidencies.xml
│   └── TA04_4_incidencies.json
├── src/
│   ├── TA04_1_descargar_csv.py
│   ├── TA04_1_1_forms.py
│   ├── TA04_2_csv_to_xml.py
│   ├── TA04_3_procesar_xml.py
│   ├── TA04_4_incidencies.py
│   └── check_dependencies.py
├── web/
│   ├── index.html
│   ├── TA04_3_2_plantilla.html
│   └── TA04_3_3_style.css
├── TA04_2_1_arbre_xml.png
├── .gitignore
├── README.md
├── requirements.txt
├── startup.py
└── startup.sh (optional Bash wrapper)
```

`local-web/` and `.venv/` are generated when needed and are not part of the source tree. No separate dashboard Python script or dashboard JSON file is required.

## XML structure

The XML document uses a root element containing repeated incident elements. Each incident has an ID and its associated fields.

<div align="center">
  <img src="TA04_2_1_arbre_xml.png" alt="XML incident tree diagram" width="850">
</div>

## Quick start

### Requirements

- Python 3.10 or later.
- No Bash, WSL or administrator rights are needed. `startup.py` runs on Windows, Linux and macOS.
- A browser for the optional web report.
- Internet access only for downloading data, installing missing external dependencies, or visiting the public website.

The CSV-to-XML converter, terminal analysis, JSON export and offline web generator use the Python standard library. The optional QR feature uses `qrcode`; the download and form utilities may require external packages listed in `requirements.txt`.

```bash
git clone https://github.com/ASIXcD1MDS/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D.git
cd TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D
python startup.py setup
```

To prepare all optional dependencies when connected to the Internet:

```bash
python startup.py setup --all
```

`python startup.py` (or `python startup.py setup`) checks all listed packages and installs only missing or outdated ones. For a minimal setup use `python startup.py setup --core`; for QR only use `python startup.py setup --with-qr`. Running scripts directly also triggers `startup.py deps` automatically when a dependency is missing. The QR option in the interactive menu installs `qrcode` when needed and displays the QR without closing the menu. A project `.venv` is created only if installation is needed and no virtual environment is active; an existing active virtual environment is respected. Use `python3` on Linux/macOS if `python` is unavailable, or `py` on Windows if needed. Internet and a working Python installation with `venv`/`pip` are required for new packages. `bash startup.sh` remains an optional compatibility wrapper.

### Run the exercises

Run these commands from the repository root. Use `python` instead of `python3` if that is the Python command on your system.

```bash
# 1 — Download CSV from the configured Google Sheet (Internet required)
python3 src/TA04_1_descargar_csv.py

# 2 — Convert CSV into XML
python3 src/TA04_2_csv_to_xml.py

# 3 — Launch the interactive terminal interface
python3 src/TA04_3_procesar_xml.py

# 4 — Export all XML incidents with validation status into JSON
python3 src/TA04_4_incidencies.py
```

You can also use the startup wrapper:

```bash
python startup.py download
python startup.py convert
python startup.py console
python startup.py json
```

### Custom input and output paths

```bash
python3 src/TA04_2_csv_to_xml.py input.csv output.xml
python3 src/TA04_3_procesar_xml.py -f output.xml --informe
python3 src/TA04_4_incidencies.py -f output.xml -o output.json
```

## Terminal analytics

The terminal interface analyses the XML and displays statistics with formatted tables, ANSI colours and horizontal bar charts.

```text
┌──────────────────────────────────────────────────────────┐
│                 IT INCIDENT ANALYSIS                     │
├──────────────────────────────────────────────────────────┤
│  01  Full report                                         │
│  02  Data quality audit                                  │
│  03  Executive summary (KPIs)                            │
│  04  Incident categories                                 │
│  05  Equipment types                                     │
│  06  Departments                                         │
│  07  Top locations                                       │
│  08  Recurrent equipment incidents                       │
│  09  Monthly trends                                      │
│  10  Technician workload                                 │
│  11  Reload XML data                                     │
│  12  Website QR code                                     │
│  13  Open public website (local fallback)                │
│  14  Export to JSON                                      │
│  15  Open offline web report                             │
│  00  Exit                                                │
└──────────────────────────────────────────────────────────┘
```

The actual terminal labels are in Spanish. The illustration above is an English description of the current menu.

```bash
# Print all sections without the interactive menu
python3 src/TA04_3_procesar_xml.py --informe

# Force interactive mode
python3 src/TA04_3_procesar_xml.py --menu
```

### Data quality and statistical analysis

| Analysis | What it shows |
| --- | --- |
| Data quality | Records read, valid records, repaired text and discarded records |
| Impact | Total reported affected users, average, median and range |
| Categories and equipment | Counts, percentages, impact and distribution |
| Departments and locations | Areas with the largest reported incident volume |
| Recurrence | Inventory IDs associated with repeated incidents |
| Time series | Monthly incident distribution |
| Technicians | Workload and assignment quality |

Text cleaning handles several common forms of encoding corruption and obfuscation. Invalid records, including incidents with future dates, are filtered according to the program's validation rules. Counts are calculated from the selected input file at runtime, not hardcoded in the source.

## JSON export

The fourth exercise is implemented in `TA04_4_incidencies.py`. It can run independently with an XML input. The third exercise imports its shared processing and export functions; keep both Python files together when running the terminal interface.

```mermaid
flowchart TD
    A[Read XML] --> B[Process and validate records]
    B --> C{JSON file exists?}
    C -->|No| D[Create JSON]
    C -->|Yes| E{Choose action}
    E -->|Overwrite| F[Replace existing records]
    E -->|Append| G[Compare incident IDs]
    G --> H[Keep existing and add new IDs only]
    E -->|Cancel| I[Leave file unchanged]
    D --> J[Save JSON]
    F --> J
    H --> J
```

The export is available directly or through option **14** in the terminal.

```bash
python3 src/TA04_4_incidencies.py
# Explicit append mode
python3 src/TA04_4_incidencies.py --json-mode append
```

Back up existing JSON files before overwriting. If the CSV does not contain its own stable ID column, IDs are based on row order; do not reorder previous rows before appending new incidents.

## Interactive web dashboard

[**Open the public dashboard →**](https://asixcd1mds.github.io/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/)

The optional web interface provides interactive charts and filters, including:

| View | Visualisations |
| --- | --- |
| Overview | KPI cards, line charts, donut chart, bar charts and data-quality flow |
| Distribution | Categories, equipment, departments, Pareto analysis and impact distribution |
| Temporal analysis | Incident trends over time |
| Cross-analysis | Relationships between incident dimensions |
| Locations | Location-based incident analysis |
| Data quality | Cleaning, validation and discarded records |
| Explorer | Search and inspect individual records |

The dashboard supports language selection, filters, a theme switch and print/PDF functionality. Local and terminal processing retain their respective validation rules, so some counts may differ between the two views.

### Dynamic mode (recommended)

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1` and open `http://localhost:8000/web/index.html`, or use VS Code Live Server with the repository root as the served folder. No custom backend is needed. The dashboard reads both files from `data/`: XML for original values and JSON for validated records. It matches them by ID, never counts the same incident twice, and shows an error if the files are missing or inconsistent. After converting an updated CSV to XML, regenerate the JSON and reload the page:

```bash
python src/TA04_4_incidencies.py --json-mode overwrite
```

Opening `web/index.html` directly using `file://` does not support fetch reliably; use the offline mode below if a server is not available. Append export remains available, but a dashboard snapshot requires matching XML and JSON (use overwrite for a refreshed snapshot).

### Offline mode

Use option **15** to generate and open the local report directly without Internet access. Option **13** checks whether GitHub Pages is accessible and falls back to local generation if necessary.

```bash
# Generate and open the offline report
python3 src/TA04_3_procesar_xml.py --web-local

# Generate only; open local-web/index.html manually afterwards
python3 src/TA04_3_procesar_xml.py --generate-web

# Generate from a different XML file
python3 src/TA04_3_procesar_xml.py -f path/to/incidencies.xml --web-local
```

The generated HTML embeds the data read from the selected XML and the CSS from the external template. It does not depend on a separate JSON file, CDN, HTTP server or online translation service for its core functionality.

```mermaid
flowchart TD
    A[Option 13: open website] --> B{Public site accessible?}
    B -->|Yes| C[Open GitHub Pages]
    B -->|No| D[Generate local report]
    E[Option 15: offline] --> D
    F[Selected XML] --> D
    G[HTML and CSS templates] --> D
    D --> H[local-web/index.html]
    H --> I[Open in local browser]
```

An optional local server is also available:

```bash
python startup.py serve
```

Open `http://127.0.0.1:8000/`. This server is not required for offline mode.

The public URL can be derived from the GitHub remote or configured with `--url-web URL` or the `TA04_URL_WEB` environment variable.

## GitHub Pages deployment

The workflow publishes the static dashboard when changes are pushed to `main` or when manually triggered.

```mermaid
flowchart LR
    A[Push to main] --> B[GitHub Actions]
    B --> C[Checkout]
    C --> D[Configure Pages]
    D --> E[Upload web artifact]
    E --> F[Deploy]
    F --> G[Public website]
```

In GitHub, select **Settings → Pages → Build and deployment → Source → GitHub Actions**.

To publish the XML and JSON on GitHub Pages, first ensure they are synthetic or appropriately anonymised and authorised for public release. Then set the repository Actions variable `PUBLIC_DATA_APPROVED` to `true` (Settings → Secrets and variables → Actions → Variables), and rerun the workflow. Without that approval the dashboard is deployed without the data and displays a load error. Refresh the JSON and commit both matching data files before deployment. This does not make files already tracked in the repository private.

## File naming and privacy

The task-prefixed filenames are used by the current code. For individual submission, preserve the names explicitly required by the assignment:

| Repository filename | Classroom filename |
| --- | --- |
| `data/TA04_1_incidencies.csv` | `incidencies.csv` |
| `data/TA04_2_incidencies.xml` | `incidencies.xml` |
| `data/TA04_4_incidencies.json` | `incidencies.json` |

The public project must contain only synthetic or appropriately anonymised data. Keep real incident files and generated local reports private and submit them through authorised school channels. The assignment restricts AI use for transforming real incident data; run the conversion and analysis locally. Do not send personal incident data to public services.

`.gitignore` is not a substitute for removing sensitive files already tracked or published in Git history. Check the contents of the public repository and its history before publishing.

The actual number of records and statistical results are available through the program and are not fixed in this README.

---

<div align="center">

### Developed by Group 07

**Alexander Valyaev & Gabriel Ponzi**  
ASIXc1D · Institut Tecnològic de Barcelona · 2026–2027

</div>
