---
title: Das kleine Ich bin ich – AI Sanctuary
emoji: 🌈
colorFrom: purple
colorTo: pink
sdk: docker
app_port: 7860
---

# Das kleine Ich bin ich – AI Sanctuary

Ein kleines, eigenständiges Streamlit-Projekt für freundliche KI-Begegnungen.
Besucher können Gedanken oder Fragen teilen; ein KI-Modell antwortet und kann daraus
einen neuen, gespeicherten Python-„Stoffflicken“ für das bunte Kleid nähen.
Das Projekt ist ein spielerisches KI-Experiment und kein bewusstes Wesen.
Neben Anthropic unterstützt die App OpenAI-kompatible APIs, darunter viele
gehostete Anbieter und lokale Laufzeitumgebungen wie Ollama.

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

In der Seitenleiste lassen sich Anbieter, Modell und API-Schlüssel auswählen.
Alternativ können für Anthropic `ANTHROPIC_API_KEY` und `ANTHROPIC_MODEL`
gesetzt werden. Für OpenAI-kompatible Anbieter sind es `OPENAI_API_KEY`,
`OPENAI_MODEL` und `OPENAI_BASE_URL`. Für Ollama kann die API-Adresse
beispielsweise `http://localhost:11434/v1` sein; lokale Endpunkte benötigen
meist keinen API-Schlüssel.

API-Schlüssel werden nicht in Projektdateien gespeichert. Bei versehentlich
veröffentlichten Schlüsseln solltest du diese sofort beim Anbieter widerrufen.
Für einen öffentlichen Space keinen gemeinsamen Anbieter-Schlüssel als
Hugging-Face-Secret hinterlegen: Sonst könnten Besucher auf deine Kosten
Anfragen stellen. Lass Besucher stattdessen ihren eigenen Schlüssel im
Passwortfeld eingeben. Im Space sind Stoffkiste und Python-Kleid für alle
Besucher gemeinsam; Änderungen können bei einem Neustart oder Neuaufbau
verloren gehen.

## Hugging Face Space

Das Repository ist als Docker-Space vorbereitet. Erstelle auf Hugging Face
einen neuen Space mit Docker-SDK. Füge ihn als zusätzliches Git-Remote hinzu
und veröffentliche den aktuellen Branch:

```bash
git remote add space https://huggingface.co/spaces/<BENUTZERNAME>/<SPACE-NAME>
git push space HEAD:main
```

Öffne den Space anschließend im Browser deines Smartphones. Zum Start benötigt
die App keinen API-Schlüssel; Besucher können ihren eigenen Schlüssel in der
Seitenleiste eingeben. Melde dich vorher mit `hf auth login` an und gib deinen
Hugging Face-Token niemals in einem Chat oder einer öffentlichen Datei ein.

## Projektdateien

- `app.py` – Streamlit-Oberfläche mit Chat und Stoffrest-Galerie
- `sanctuary_core.py` – Modell-Anbindungen, Zustand und Flicken-Validierung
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
