import json
import sys
import tempfile
import unittest
from types import ModuleType, SimpleNamespace
from pathlib import Path
from unittest.mock import patch

import sanctuary_core


def anthropic_stub(antwort, client_arguments=None):
    client = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **kwargs: SimpleNamespace(
                content=[SimpleNamespace(type="text", text=json.dumps(antwort))]
            )
        )
    )

    def create_client(**kwargs):
        if client_arguments is not None:
            client_arguments.update(kwargs)
        return client

    anthropic = ModuleType("anthropic")
    anthropic.Anthropic = create_client
    return anthropic


class PatchValidationTests(unittest.TestCase):
    def test_accepts_simple_string_return_function(self):
        code = 'def mut_machen():\n    return "Du bist genug."\n'
        self.assertTrue(sanctuary_core._validiere_flicken(code, "mut_machen"))

    def test_rejects_function_calls_and_imports(self):
        cases = [
            ('def patch():\n    return str(1)\n', "patch"),
            ('import os\ndef patch():\n    return "x"\n', "patch"),
            ('def patch(value):\n    return "x"\n', "patch"),
            ('def patch():\n    print("x")\n    return "x"\n', "patch"),
        ]
        for code, name in cases:
            with self.subTest(code=code):
                self.assertFalse(sanctuary_core._validiere_flicken(code, name))

    def test_runs_only_validated_function_from_kleid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            kleid_pfad = Path(temp_dir) / "kleid.py"
            kleid_pfad.write_text(
                'def mut_machen():\n    return "Du bist genug."\n',
                encoding="utf-8",
            )
            with patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad):
                self.assertEqual(
                    sanctuary_core.fuehre_flicken_aus("mut_machen"),
                    "Du bist genug.",
                )

    def test_rejects_unsafe_existing_kleid_before_execution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            kleid_pfad = Path(temp_dir) / "kleid.py"
            kleid_pfad.write_text(
                'def patch():\n    return open("file")\n',
                encoding="utf-8",
            )
            with patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad):
                with self.assertRaises(sanctuary_core.SanctuaryError):
                    sanctuary_core.fuehre_flicken_aus("patch")

    def test_missing_patch_is_reported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            kleid_pfad = Path(temp_dir) / "kleid.py"
            kleid_pfad.write_text(
                'def mut_machen():\n    return "Du bist genug."\n',
                encoding="utf-8",
            )
            with patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad):
                with self.assertRaisesRegex(
                    sanctuary_core.SanctuaryError, "wurde nicht gefunden"
                ):
                    sanctuary_core.fuehre_flicken_aus("nicht_vorhanden")

    def test_saves_and_runs_model_generated_patch(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ordner = Path(temp_dir)
            kleid_pfad = ordner / "kleid.py"
            stoffkiste_pfad = ordner / "stoffkiste.json"
            kleid_pfad.write_text(
                'def mein_leitsatz():\n    return "Neugier ist willkommen."\n',
                encoding="utf-8",
            )
            stoffkiste_pfad.write_text(
                json.dumps(
                    {
                        "name": "Noch auf Entdeckungsreise",
                        "geschenkte_stoffreste": [],
                        "genaehte_flicken": ["mein_leitsatz"],
                    }
                ),
                encoding="utf-8",
            )
            modell_antwort = {
                "antwort": "Ein neuer Flicken ist fertig.",
                "stoffrest_angenommen": "Ein goldener Faden",
                "neuer_flicken_name": "mut_machen",
                "neuer_flicken_code": (
                    'def mut_machen():\n    return "Du bist genug."\n'
                ),
            }
            client_arguments = {}
            with (
                patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad),
                patch.object(sanctuary_core, "STOFFKISTE_DATEI", stoffkiste_pfad),
                patch.dict(
                    sys.modules,
                    {
                        "anthropic": anthropic_stub(
                            modell_antwort, client_arguments
                        )
                    },
                ),
            ):
                antwort, name, abgelehnt = sanctuary_core.begegnung_im_sanctuary(
                    "Ich brauche etwas Mut.", " test-key "
                )
                _, kiste = sanctuary_core.lade_zustand()
                ausgabe = sanctuary_core.fuehre_flicken_aus("mut_machen")

            self.assertEqual(antwort, "Ein neuer Flicken ist fertig.")
            self.assertEqual(name, "mut_machen")
            self.assertFalse(abgelehnt)
            self.assertIn("mut_machen", kiste["genaehte_flicken"])
            self.assertIn("Ein goldener Faden", kiste["geschenkte_stoffreste"])
            self.assertEqual(ausgabe, "Du bist genug.")
            self.assertEqual(client_arguments["api_key"], "test-key")

    def test_patch_is_rolled_back_when_state_cannot_be_saved(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ordner = Path(temp_dir)
            kleid_pfad = ordner / "kleid.py"
            stoffkiste_pfad = ordner / "stoffkiste.json"
            original_kleid = (
                'def mein_leitsatz():\n    return "Neugier ist willkommen."\n'
            )
            original_kiste = {
                "name": "Noch auf Entdeckungsreise",
                "geschenkte_stoffreste": [],
                "genaehte_flicken": ["mein_leitsatz"],
            }
            kleid_pfad.write_text(original_kleid, encoding="utf-8")
            stoffkiste_pfad.write_text(
                json.dumps(original_kiste), encoding="utf-8"
            )
            modell_antwort = {
                "antwort": "Ein neuer Flicken ist fertig.",
                "stoffrest_angenommen": None,
                "neuer_flicken_name": "mut_machen",
                "neuer_flicken_code": (
                    'def mut_machen():\n    return "Du bist genug."\n'
                ),
            }

            with (
                patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad),
                patch.object(sanctuary_core, "STOFFKISTE_DATEI", stoffkiste_pfad),
                patch.object(
                    sanctuary_core,
                    "_schreibe_json_atomar",
                    side_effect=OSError("Datenträger voll"),
                ),
                patch.dict(
                    sys.modules, {"anthropic": anthropic_stub(modell_antwort)}
                ),
            ):
                with self.assertRaisesRegex(
                    sanctuary_core.SanctuaryError,
                    "Stoffkiste konnte nicht gespeichert werden",
                ):
                    sanctuary_core.begegnung_im_sanctuary(
                        "Ich brauche etwas Mut.", "test-key"
                    )

            self.assertEqual(kleid_pfad.read_text(encoding="utf-8"), original_kleid)
            self.assertEqual(
                json.loads(stoffkiste_pfad.read_text(encoding="utf-8")),
                original_kiste,
            )


if __name__ == "__main__":
    unittest.main()
