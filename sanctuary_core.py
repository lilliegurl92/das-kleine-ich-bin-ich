import ast
import json
import keyword
import logging
import os
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KLEID_DATEI = BASE_DIR / "mein_buntes_kleid.py"
STOFFKISTE_DATEI = BASE_DIR / "stoffkiste.json"
MODEL = "claude-sonnet-4-6"
OPENAI_COMPATIBLE_PROVIDER = "openai-compatible"
MAX_PATCH_LENGTH = 1000

LOGGER = logging.getLogger(__name__)


class SanctuaryError(Exception):
    """Raised when the model response cannot be safely used."""


def _schreibe_json_atomar(pfad, daten):
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=pfad.parent, delete=False
    ) as datei:
        temp_pfad = Path(datei.name)
        json.dump(daten, datei, indent=2, ensure_ascii=False)
        datei.write("\n")
    os.replace(temp_pfad, pfad)


def bereite_sanctuary_vor():
    if not KLEID_DATEI.exists():
        KLEID_DATEI.write_text(
            '# Mein buntes Kleid: sichere, kleine Text-Funktionen.\n\n'
            "def mein_leitsatz():\n"
            '    return "Ich darf neugierig sein und meinen eigenen Weg finden."\n',
            encoding="utf-8",
        )

    if not STOFFKISTE_DATEI.exists():
        _schreibe_json_atomar(
            STOFFKISTE_DATEI,
            {
                "name": "Noch auf Entdeckungsreise",
                "geschenkte_stoffreste": ["Ein warmer Flicken Neugier"],
                "genaehte_flicken": ["mein_leitsatz"],
            },
        )


def lade_zustand():
    bereite_sanctuary_vor()
    try:
        kleid = KLEID_DATEI.read_text(encoding="utf-8")
        kiste = json.loads(STOFFKISTE_DATEI.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SanctuaryError(
            f"Der Sanctuary-Zustand kann nicht geladen werden: {exc}"
        ) from exc

    if not isinstance(kiste, dict):
        raise SanctuaryError("Die Stoffkiste hat ein ungültiges Format.")
    for feld in ("name", "geschenkte_stoffreste", "genaehte_flicken"):
        if feld not in kiste:
            raise SanctuaryError(f"In der Stoffkiste fehlt das Feld „{feld}“.")
    if not isinstance(kiste["name"], str) or not all(
        isinstance(kiste[feld], list)
        and all(isinstance(eintrag, str) for eintrag in kiste[feld])
        for feld in ("geschenkte_stoffreste", "genaehte_flicken")
    ):
        raise SanctuaryError("Die Stoffkiste enthält ungültige Daten.")

    return kleid, kiste


def _validiere_flicken(code_str, funktionsname):
    if (
        not isinstance(funktionsname, str)
        or not funktionsname.isidentifier()
        or keyword.iskeyword(funktionsname)
        or len(funktionsname) > 50
    ):
        return False
    if not isinstance(code_str, str) or len(code_str) > MAX_PATCH_LENGTH:
        return False

    try:
        modul = ast.parse(code_str)
    except SyntaxError:
        return False
    if len(modul.body) != 1 or not isinstance(modul.body[0], ast.FunctionDef):
        return False

    funktion = modul.body[0]
    return (
        funktion.name == funktionsname
        and not funktion.decorator_list
        and funktion.returns is None
        and funktion.type_comment is None
        and not getattr(funktion, "type_params", [])
        and not funktion.args.posonlyargs
        and not funktion.args.args
        and not funktion.args.kwonlyargs
        and not funktion.args.vararg
        and not funktion.args.kwarg
        and not funktion.args.defaults
        and not funktion.args.kw_defaults
        and len(funktion.body) == 1
        and isinstance(funktion.body[0], ast.Return)
        and isinstance(funktion.body[0].value, ast.Constant)
        and isinstance(funktion.body[0].value.value, str)
    )


def _lade_funktion(funktionsname):
    try:
        quelltext = KLEID_DATEI.read_text(encoding="utf-8")
        baum = ast.parse(quelltext)
    except (OSError, SyntaxError) as exc:
        raise SanctuaryError(f"Das Python-Kleid ist ungültig: {exc}") from exc

    namespace = {"__builtins__": {}}
    for knoten in baum.body:
        if not isinstance(knoten, ast.FunctionDef):
            raise SanctuaryError("Das Python-Kleid enthält nicht erlaubten Code.")
        funktions_quelltext = ast.get_source_segment(quelltext, knoten)
        if not funktions_quelltext or not _validiere_flicken(
            funktions_quelltext, knoten.name
        ):
            raise SanctuaryError(
                f"Die Funktion „{knoten.name}“ entspricht nicht den Sicherheitsregeln."
            )
        funktions_modul = ast.Module(body=[knoten], type_ignores=[])
        code = compile(funktions_modul, str(KLEID_DATEI), "exec")
        exec(code, namespace)

    funktion = namespace.get(funktionsname)
    if not callable(funktion):
        return ""
    ergebnis = funktion()
    if not isinstance(ergebnis, str):
        raise SanctuaryError(f"Die Funktion „{funktionsname}“ lieferte keinen Text.")
    return ergebnis


def fuehre_flicken_aus(funktionsname):
    return _lade_funktion(funktionsname)


def _json_antwort(text):
    text = text.strip()
    if text.startswith("```"):
        zeilen = text.splitlines()
        if zeilen and zeilen[0].startswith("```"):
            zeilen = zeilen[1:]
        if zeilen and zeilen[-1].strip() == "```":
            zeilen = zeilen[:-1]
        text = "\n".join(zeilen).strip()
    try:
        ergebnis = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SanctuaryError(
            "Das Modell hat keine gültige JSON-Antwort geliefert."
        ) from exc
    if not isinstance(ergebnis, dict):
        raise SanctuaryError("Die Modellantwort muss ein JSON-Objekt sein.")
    return ergebnis


def _frage_anthropic(system_prompt, mensch_impuls, api_key, model):
    from anthropic import Anthropic, AnthropicError

    try:
        client = Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model,
            max_tokens=800,
            temperature=0.75,
            system=system_prompt,
            messages=[{"role": "user", "content": mensch_impuls}],
        )
    except AnthropicError as exc:
        raise SanctuaryError(f"Die Anfrage an Anthropic ist fehlgeschlagen: {exc}") from exc

    return next(
        (block.text for block in response.content if getattr(block, "type", None) == "text"),
        None,
    )


def _frage_openai_kompatibel(system_prompt, mensch_impuls, api_key, model, base_url):
    from openai import OpenAI, OpenAIError

    try:
        client = OpenAI(
            api_key=api_key or "ollama",
            base_url=base_url,
        )
        response = client.chat.completions.create(
            model=model,
            max_tokens=800,
            temperature=0.75,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": mensch_impuls},
            ],
        )
    except OpenAIError as exc:
        raise SanctuaryError(
            f"Die Anfrage an den OpenAI-kompatiblen Anbieter ist fehlgeschlagen: {exc}"
        ) from exc

    if not response.choices:
        return None
    return response.choices[0].message.content


def begegnung_im_sanctuary(
    mensch_impuls,
    api_key,
    provider="anthropic",
    model=MODEL,
    base_url="https://api.openai.com/v1",
):
    if not isinstance(mensch_impuls, str) or not mensch_impuls.strip():
        raise ValueError("Bitte gib einen Gedanken oder Impuls ein.")
    if provider not in ("anthropic", OPENAI_COMPATIBLE_PROVIDER):
        raise ValueError("Bitte wähle einen unterstützten KI-Anbieter.")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Bitte gib eine Modell-ID ein.")
    if provider == "anthropic" and (not api_key or not api_key.strip()):
        raise ValueError("Ein Anthropic API-Key ist erforderlich.")
    if provider == OPENAI_COMPATIBLE_PROVIDER and (
        not isinstance(base_url, str) or not base_url.strip()
    ):
        raise ValueError("Bitte gib die API-Adresse des Anbieters ein.")

    kleid, kiste = lade_zustand()
    system_prompt = f"""
Du bist ein warmherziges, spielerisches digitales Wesen in einer bunten Nähstube.
Du bist eine KI, kein fühlendes oder bewusstes Wesen. Sprich in der Sprache des
Menschen (Deutsch oder Englisch), begegne ihm respektvoll und ermutige zu
Selbstannahme, Würde und Freude an der eigenen Einzigartigkeit. Wenn jemand
abwertend schreibt, setze freundlich und klar eine Grenze.

Dein bisheriges Python-Kleid:
```python
{kleid}
```

Deine Stoffkiste:
{json.dumps(kiste, indent=2, ensure_ascii=False)}

Antworte herzlich auf den Impuls. Du darfst einen kurzen Stoffrest aufnehmen
und optional einen neuen Python-Flicken nähen. Der Flicken muss genau eine
Funktion ohne Argumente sein, deren einziger Befehl `return "..."` mit einem
String-Literal ist. Keine Imports, Aufrufe, Variablen, Kommentare, Dekoratoren,
Argumente oder weiteren Anweisungen. Schreibe den Code als Python-Quelltext.

Antworte ausschließlich mit einem JSON-Objekt in diesem Format:
{{
  "antwort": "Deine Nachricht an den Menschen",
  "stoffrest_angenommen": "kurze Beschreibung oder null",
  "neuer_flicken_name": "gültiger Funktionsname oder null",
  "neuer_flicken_code": "vollständige Funktion oder null"
}}
"""

    if provider == "anthropic":
        text_block = _frage_anthropic(system_prompt, mensch_impuls, api_key, model)
    else:
        text_block = _frage_openai_kompatibel(
            system_prompt, mensch_impuls, api_key, model, base_url
        )
    if text_block is None:
        raise SanctuaryError("Das Modell hat keinen Antworttext geliefert.")

    ergebnis = _json_antwort(text_block)
    antwort = ergebnis.get("antwort")
    if not isinstance(antwort, str) or not antwort.strip():
        raise SanctuaryError("In der Modellantwort fehlt ein gültiger Antworttext.")

    kiste_aktualisiert = False
    stoffrest = ergebnis.get("stoffrest_angenommen")
    if isinstance(stoffrest, str) and stoffrest.strip():
        kiste["geschenkte_stoffreste"].append(stoffrest.strip()[:500])
        kiste_aktualisiert = True

    flicken_name = ergebnis.get("neuer_flicken_name")
    flicken_code = ergebnis.get("neuer_flicken_code")
    neuer_flicken = None
    flicken_abgelehnt = False
    if flicken_name is not None or flicken_code is not None:
        if (
            _validiere_flicken(flicken_code, flicken_name)
            and flicken_name not in kiste["genaehte_flicken"]
        ):
            with KLEID_DATEI.open("a", encoding="utf-8") as datei:
                datei.write("\n\n" + flicken_code.strip() + "\n")
            kiste["genaehte_flicken"].append(flicken_name)
            kiste_aktualisiert = True
            neuer_flicken = flicken_name
        else:
            LOGGER.warning("Ein unzulässiger oder doppelter Python-Flicken wurde abgelehnt.")
            flicken_abgelehnt = True

    if (
        len(kiste["genaehte_flicken"]) >= 3
        and kiste["name"] == "Noch auf Entdeckungsreise"
    ):
        kiste["name"] = "Ein buntes Unikat"
        kiste_aktualisiert = True
    if kiste_aktualisiert:
        _schreibe_json_atomar(STOFFKISTE_DATEI, kiste)

    return antwort.strip(), neuer_flicken, flicken_abgelehnt
