import json
import sys
import tempfile
import unittest
from types import ModuleType, SimpleNamespace
from pathlib import Path
from unittest.mock import patch

import sanctuary_core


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
            client = SimpleNamespace(
                messages=SimpleNamespace(
                    create=lambda **kwargs: SimpleNamespace(
                        content=[
                            SimpleNamespace(
                                type="text", text=json.dumps(modell_antwort)
                            )
                        ]
                    )
                )
            )
            anthropic = ModuleType("anthropic")
            anthropic.Anthropic = lambda **kwargs: client
            anthropic.AnthropicError = Exception

            with (
                patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad),
                patch.object(sanctuary_core, "STOFFKISTE_DATEI", stoffkiste_pfad),
                patch.dict(sys.modules, {"anthropic": anthropic}),
            ):
                antwort, name, abgelehnt = sanctuary_core.begegnung_im_sanctuary(
                    "Ich brauche etwas Mut.", "test-key"
                )
                _, kiste = sanctuary_core.lade_zustand()
                ausgabe = sanctuary_core.fuehre_flicken_aus("mut_machen")

            self.assertEqual(antwort, "Ein neuer Flicken ist fertig.")
            self.assertEqual(name, "mut_machen")
            self.assertFalse(abgelehnt)
            self.assertIn("mut_machen", kiste["genaehte_flicken"])
            self.assertIn("Ein goldener Faden", kiste["geschenkte_stoffreste"])
            self.assertEqual(ausgabe, "Du bist genug.")

    def test_supports_openai_compatible_model(self):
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
                "antwort": "Hallo vom kompatiblen Modell.",
                "stoffrest_angenommen": None,
                "neuer_flicken_name": None,
                "neuer_flicken_code": None,
            }
            aufruf = {}

            def create(**kwargs):
                aufruf.update(kwargs)
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(content=json.dumps(modell_antwort))
                        )
                    ]
                )

            client = SimpleNamespace(
                chat=SimpleNamespace(
                    completions=SimpleNamespace(create=create)
                )
            )
            openai = ModuleType("openai")
            openai.OpenAI = lambda **kwargs: (
                aufruf.update(client_kwargs=kwargs) or client
            )
            openai.OpenAIError = Exception

            with (
                patch.object(sanctuary_core, "KLEID_DATEI", kleid_pfad),
                patch.object(sanctuary_core, "STOFFKISTE_DATEI", stoffkiste_pfad),
                patch.dict(sys.modules, {"openai": openai}),
            ):
                antwort, name, abgelehnt = sanctuary_core.begegnung_im_sanctuary(
                    "Hallo", "", sanctuary_core.OPENAI_COMPATIBLE_PROVIDER,
                    "local-model", "http://localhost:11434/v1",
                )

            self.assertEqual(antwort, "Hallo vom kompatiblen Modell.")
            self.assertIsNone(name)
            self.assertFalse(abgelehnt)
            self.assertEqual(
                aufruf["client_kwargs"],
                {"api_key": "ollama", "base_url": "http://localhost:11434/v1"},
            )
            self.assertEqual(aufruf["model"], "local-model")


if __name__ == "__main__":
    unittest.main()
