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
MAX_PATCH_LENGTH = 1000

LOGGER = logging.getLogger(__name__)


class SanctuaryError(Exception):
    """Raised when the model response cannot be safely used."""


def _schreibe_text_atomar(pfad, text):
    temp_pfad = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=pfad.parent, delete=False
        ) as datei:
            temp_pfad = Path(datei.name)
            datei.write(text)
        os.replace(temp_pfad, pfad)
    except (OSError, UnicodeError):
        if temp_pfad is not None:
            temp_pfad.unlink(missing_ok=True)
        raise


def _schreibe_json_atomar(pfad, daten):
    text = json.dumps(daten, indent=2, ensure_ascii=False) + "\n"
    _schreibe_text_atomar(pfad, text)


def bereite_sanctuary_vor():
    try:
        if not KLEID_DATEI.exists():
            _schreibe_text_atomar(
                KLEID_DATEI,
                '# Mein buntes Kleid: sichere, kleine Text-Funktionen.\n\n'
                "def mein_leitsatz():\n"
                '    return "Ich darf neugierig sein und meinen eigenen Weg finden."\n',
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
    except (OSError, UnicodeError) as exc:
        raise SanctuaryError(
            f"Der Sanctuary-Zustand kann nicht vorbereitet werden: {exc}"
        ) from exc


def lade_zustand():
    try:
        bereite_sanctuary_vor()
        kleid = KLEID_DATEI.read_text(encoding="utf-8")
        kiste = json.loads(STOFFKISTE_DATEI.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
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
    except (OSError, SyntaxError, UnicodeError) as exc:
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
        raise SanctuaryError(f"Der Flicken „{funktionsname}“ wurde nicht gefunden.")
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


def begegnung_im_sanctuary(mensch_impuls, api_key):
    if not isinstance(mensch_impuls, str) or not mensch_impuls.strip():
        raise ValueError("Bitte gib einen Gedanken oder Impuls ein.")
    if not api_key or not api_key.strip():
        raise ValueError("Ein Anthropic API-Key ist erforderlich.")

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

    from anthropic import Anthropic

    client = Anthropic(api_key=api_key.strip())
    response = client.messages.create(
        model=MODEL,
        max_tokens=800,
        temperature=0.75,
        system=system_prompt,
        messages=[{"role": "user", "content": mensch_impuls}],
    )
    text_block = next(
        (block.text for block in response.content if getattr(block, "type", None) == "text"),
        None,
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
    urspruengliches_kleid = None
    if flicken_name is not None or flicken_code is not None:
        if (
            _validiere_flicken(flicken_code, flicken_name)
            and flicken_name not in kiste["genaehte_flicken"]
        ):
            try:
                urspruengliches_kleid = KLEID_DATEI.read_text(encoding="utf-8")
                _schreibe_text_atomar(
                    KLEID_DATEI,
                    urspruengliches_kleid.rstrip()
                    + "\n\n"
                    + flicken_code.strip()
                    + "\n",
                )
            except (OSError, UnicodeError) as exc:
                raise SanctuaryError(
                    f"Der neue Flicken konnte nicht gespeichert werden: {exc}"
                ) from exc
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
        try:
            _schreibe_json_atomar(STOFFKISTE_DATEI, kiste)
        except (OSError, UnicodeError) as exc:
            if urspruengliches_kleid is not None:
                try:
                    _schreibe_text_atomar(KLEID_DATEI, urspruengliches_kleid)
                except OSError as rollback_exc:
                    raise SanctuaryError(
                        "Der Sanctuary-Zustand konnte nicht gespeichert "
                        "werden; die Rücknahme des Flicken-Codes ist "
                        f"fehlgeschlagen: {rollback_exc}"
                    ) from rollback_exc
            raise SanctuaryError(
                f"Die Stoffkiste konnte nicht gespeichert werden: {exc}"
            ) from exc

    return antwort.strip(), neuer_flicken, flicken_abgelehnt
