# job-market-scraper 🕷️

> Sous-projet de [job-market-analyzer](https://github.com/liwalche638-ui/job-market-analyzer)  
> Scraper Python pour les offres d'emploi tech françaises depuis HelloWork.  
> Architecture Factory Pattern, Airflow-compatible, Docker-first.

[![Python](https://img.shields.io/badge/python-3.12-blue)](https://python.org)
[![Docker](https://img.shields.io/badge/docker-ready-2496ED)](https://docker.com)
[![Tests](https://img.shields.io/badge/tests-11%20passed-brightgreen)]()
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

## Rôle dans le pipeline

```
job-market-scraper        →   job-market-warehouse   →   job-market-dbt   →   job-market-pipeline
Collecte les offres           Stocke en PostgreSQL       Transforme           Orchestre (Airflow)
      (ici)
```

Ce projet est la **première brique** du pipeline. Il collecte les offres d'emploi
depuis HelloWork et les sauvegarde en JSON horodaté dans `data/raw/`.
Ces fichiers sont ensuite consommés par [job-market-warehouse](https://github.com/liwalche638-ui/job-market-warehouse).

---

## Pourquoi ce projet ?

Les librairies de scraping existantes (JobSpy, etc.) couvrent LinkedIn, Indeed US, Glassdoor
mais **aucune ne supporte les job boards français** comme HelloWork.

Ce projet comble ce manque avec une architecture propre orientée data pipeline :

- **Factory Pattern** — ajouter un nouveau job board = créer un fichier, rien de plus
- **Airflow-compatible** — `argparse` isolé dans `main.py`, jamais dans les scrapers
- **Docker-first** — une commande pour tout installer et lancer
- **Testé** — 4 tests unitaires + 7 tests d'intégration sur données réelles

---

## Stack technique

| Couche | Technologie |
|---|---|
| Langage | Python 3.12 |
| Scraping | requests, BeautifulSoup4 |
| Architecture | Factory Pattern + ABC |
| Tests | pytest |
| Infrastructure | Docker, docker compose, Makefile |

---

## Installation rapide

**Prérequis :** Docker uniquement.

```bash
# 1. Cloner le repo
git clone https://github.com/liwalche638-ui/job-market-scraper
cd job-market-scraper

# 2. Builder l'image (une seule fois)
make build

# 3. Lancer le scraping
make run
```

Les résultats apparaissent dans `./data/raw/`.

---

## Installation locale (sans Docker)

```bash
# Créer et activer le venv
python3 -m venv .venv
source .venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
pip install pytest

# Lancer le scraping
python -m app.main --keyword "data engineer" --location "Paris" --max-pages 5
```

---

## Commandes disponibles

```bash
# Docker
make build                                            # Builder l'image Docker
make run                                              # Scraper avec les params par défaut
make scrape KEYWORD="mlops" LOCATION="Lyon" PAGES=3   # Params custom
make logs                                             # Suivre les logs en temps réel
make clean                                            # Supprimer les containers et volumes

# Tests dans Docker
make test                                             # Tests unitaires (4 tests, sans réseau)
make test-integration                                 # Tests d'intégration (7 tests, réseau réel)

# Tests en local
make test-local                                       # Tests unitaires
make test-integration-local                           # Tests d'intégration

# Aide
make help                                             # Toutes les commandes
```

---

## Paramètres disponibles

| Paramètre | Raccourci | Défaut | Choix possibles | Description |
|---|---|---|---|---|
| `--keyword` | `-k` | `data engineer` | libre | Terme de recherche |
| `--location` | `-l` | `Paris` | libre | Ville ou région |
| `--contract` | `-c` | `CDI` | `CDI` `CDD` `freelance` `stage` `alternance` | Type de contrat |
| `--max-pages` | | `5` | entier | Pages max par query |
| `--sort` | | `date` | `date` `relevance` | Ordre de tri |
| `--source` | `-s` | `hellowork` | `hellowork` | Job board cible |

```bash
# Exemples
python -m app.main --keyword "mlops" --location "Lyon" --max-pages 3
python -m app.main --keyword "data scientist" --contract "freelance"
python -m app.main -k "analytics engineer" -l "Bordeaux" --sort "relevance"
```

---

## Format de sortie

Les fichiers sont créés dans `data/raw/` avec horodatage :

```
data/
└── raw/
    ├── jobs_hellowork_20240115_060012.json
    └── jobs_hellowork_20240115_185534.json
```

Structure d'un fichier :

```json
[
  {
    "source": "hellowork",
    "title": "Data Engineer H/F",
    "company": "Datadog",
    "location": "Paris - 75",
    "contract_type": "CDI",
    "raw_salary_text": null,
    "url": "https://www.hellowork.com/fr-fr/emplois/12345678.html"
  }
]
```

> `raw_salary_text` est `null` — HelloWork n'affiche pas les salaires sur la page de liste.
> Pour les obtenir il faudrait visiter chaque page d'offre individuellement.

---

## Architecture

```
job-market-scraper/
├── app/
│   ├── main.py                  # Point d'entrée CLI + orchestration pipeline
│   ├── config.py                # Configuration centralisée
│   └── scrapers/
│       ├── base_scraper.py      # Classe abstraite — contrat de tous les scrapers
│       ├── scraper_factory.py   # Factory — instancie le bon scraper par nom
│       └── hellowork_scraper.py # Scraper HelloWork (pagination, retry, parsing)
├── tests/
│   ├── test_basics.py           # 4 tests unitaires — sans réseau
│   └── test_integration.py      # 7 tests d'intégration — données réelles
├── data/
│   └── raw/                     # Sorties JSON horodatées (gitignorées)
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── conftest.py                  # Configuration pytest (sys.path)
└── requirements.txt
```

### Factory Pattern

```
BaseScraper (ABC)
    scrape() — méthode abstraite obligatoire
    ↑
ScraperFactory.get_scraper("hellowork")
    ↑
HelloWorkScraper
    _scrape_page()       — scrape une page
    _fetch_with_retry()  — GET avec retry x3 et backoff
    _parse_card()        — extrait les données d'une carte
    _build_params()      — construit les query params
```

**Ajouter un nouveau job board :**

```python
# 1. Créer app/scrapers/wttj_scraper.py
class WTTJScraper(BaseScraper):
    def scrape(self) -> list:
        ...

# 2. Ajouter dans scraper_factory.py
elif source == "wttj":
    return WTTJScraper(**params)
```

C'est tout — `main.py` et les tests existants ne changent pas.

---

## Tests

| Fichier | Type | Réseau | Durée | Tests |
|---|---|---|---|---|
| `test_basics.py` | Unitaires | ❌ | ~0.3s | 4 |
| `test_integration.py` | Intégration | ✅ | ~1s | 7 |

```
tests/test_basics.py::test_factory_returns_scraper        PASSED
tests/test_basics.py::test_unknown_source_raises          PASSED
tests/test_basics.py::test_parse_args_defaults            PASSED
tests/test_basics.py::test_output_schema                  PASSED

tests/test_integration.py::test_returns_results           PASSED
tests/test_integration.py::test_jobs_have_required_fields PASSED
tests/test_integration.py::test_urls_point_to_hellowork   PASSED
tests/test_integration.py::test_source_is_hellowork       PASSED
tests/test_integration.py::test_no_duplicate_urls         PASSED
tests/test_integration.py::test_titles_are_non_empty      PASSED
tests/test_integration.py::test_save_real_results         PASSED
```

---

## Résultats

*Données collectées — keyword `data engineer`, location `Paris`, 1 page*

**30 offres collectées en < 1s** avec les champs :
`title` · `company` · `location` · `contract_type` · `url`

Exemples d'entreprises : Mistral AI, Contentsquare, Sopra Steria, Atos, BlaBlaCar, Datadog

---

## Voir aussi

- [job-market-analyzer](https://github.com/liwalche638-ui/job-market-analyzer) — projet principal (vue d'ensemble)
- [job-market-warehouse](https://github.com/liwalche638-ui/job-market-warehouse) — stockage PostgreSQL
- [job-market-dbt](https://github.com/liwalche638-ui/job-market-dbt) — transformations analytiques
- [job-market-pipeline](https://github.com/liwalche638-ui/job-market-pipeline) — orchestration Airflow

---

## Licence

MIT