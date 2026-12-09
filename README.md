# ETL de qualité des données

Projet portfolio Data réalisé par **Anass El Mekkaoui**.

Pipeline ETL Python, sans dépendance externe, qui nettoie un fichier CSV clients fictif, charge les lignes valides dans SQLite et produit un rapport de qualité.

## Règles de nettoyage

- Suppression des espaces superflus et normalisation des noms.
- E-mails convertis en minuscules et validés par expression régulière.
- Dates acceptées aux formats `AAAA-MM-JJ` et `JJ/MM/AAAA`, normalisées en ISO.
- Montants acceptant la virgule décimale et le symbole euro.
- Déduplication par e-mail.
- Lignes rejetées conservées avec leur motif dans SQLite.

## Lancement

```bash
python3 src/etl.py
```

Par défaut : entrée `data/raw_customers.csv`, base `build/customers.db`, rapport `build/quality_report.json`.

```bash
python3 src/etl.py --input data/raw_customers.csv --db build/customers.db --report build/quality_report.json
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Structure

```text
data/raw_customers.csv  Données fictives volontairement imparfaites
src/etl.py              Extraction, nettoyage, chargement et rapport
tests/                  Tests unitaires
build/                  Sorties générées (ignorées par Git)
```
