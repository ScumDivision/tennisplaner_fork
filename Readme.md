# Tennis Turnier Planer

Ein Planungstool für regelmäßig stattfindende Tennisturniere im gemischten Doppel.

## Status: Phase 1 - Teilnehmerverwaltung ✅

### Aktuell implementiert:
- ✅ Teilnehmer anlegen, bearbeiten, löschen
- ✅ CSV-Import (Format: lfd_Nummer, Dame_Herre, Nachname, Vorname)
- ✅ SQLite-Datenbank
- ✅ Web-UI mit Bootstrap

### In Arbeit:
- ⏳ Turnierverwaltung
- ⏳ Paarungsalgorithmus
- ⏳ Turnierplan-Editor

## Installation & Start

```bash
# Abhängigkeiten installieren
pip install -r requirements.txt

# App starten
python app.py
```

Die App läuft dann auf: http://localhost:5000

## CSV-Import Format

```csv
lfd_Nummer,Dame_Herre,Nachname,Vorname
1,D,Müller,Anna
2,H,Schmidt,Thomas
```

- **Dame_Herre**: "D" für Dame, "H" für Herr
- Siehe `beispiel_teilnehmer.csv` für ein vollständiges Beispiel

## Projektstruktur

```
tennis-planner/
├── app.py                      # Flask-App
├── models.py                   # Datenmodelle
├── requirements.txt            # Python-Abhängigkeiten
├── tennis_planner.db           # SQLite-Datenbank (wird erstellt)
├── beispiel_teilnehmer.csv     # Beispiel-CSV
└── templates/
    ├── base.html              # Base-Template
    ├── index.html             # Startseite
    └── teilnehmer.html        # Teilnehmerverwaltung
```

## Nächste Schritte

1. Turnier-Model erstellen
2. Paarungsalgorithmus implementieren
3. Turnierplan-Editor bauen