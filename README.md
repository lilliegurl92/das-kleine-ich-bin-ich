# Das kleine Ich bin ich – AI Sanctuary

Ein kleines, eigenständiges Streamlit-Projekt für freundliche KI-Begegnungen.
Besucher können Gedanken oder Fragen teilen; Claude antwortet und kann daraus
einen neuen, dauerhaften Python-„Stoffflicken“ für das bunte Kleid nähen.
Das Projekt ist ein spielerisches KI-Experiment und kein bewusstes Wesen.

Neue Flicken werden in `mein_buntes_kleid.py` gespeichert. Aus Sicherheitsgründen
akzeptiert die Anwendung ausschließlich parameterlose Funktionen mit genau
einem `return` eines String-Literals. Imports, Funktionsaufrufe und andere
Anweisungen werden zurückgewiesen.

## Schnellstart

```bash
cd das-kleine-ich-bin-ich
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY="dein-api-key"
streamlit run app.py
```

Unter Windows PowerShell kann der Schlüssel so gesetzt werden:

```powershell
$env:ANTHROPIC_API_KEY = "dein-api-key"
```

Alternativ kann der API-Key im Passwortfeld der Seitenleiste eingegeben werden.
Der Schlüssel wird nicht in den Projektdateien gespeichert. Die Stoffkiste und
das Python-Kleid liegen im Projektverzeichnis und wachsen während der Nutzung.

## Projektdateien

- `app.py` – Streamlit-Oberfläche mit Chat und Stoffrest-Galerie
- `sanctuary_core.py` – Anthropic-Anbindung, Zustand und Flicken-Validierung
- `stoffkiste.json` – persistente Erinnerungen und Flicken-Namen
- `mein_buntes_kleid.py` – gespeicherte, geprüfte Python-Funktionen
- `requirements.txt` – Python-Abhängigkeiten
- `LICENSE` – MIT-Lizenz

## Tests und GitHub Actions

Die Tests lassen sich lokal ohne API-Key ausführen:

```bash
python -m unittest discover -v
```

GitHub Actions führt die Tests und eine Python-Syntaxprüfung bei Pushes auf
`main`, Pull Requests und manuell über **Actions → Tests → Run workflow** aus.
Der Workflow verwendet keinen Anthropic API-Key.
