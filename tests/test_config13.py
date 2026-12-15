"""Проверки грамматики, вычисления констант и формата результата."""

from pathlib import Path
import tomllib
import unittest

from config13 import ConfigError, translate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "config13"


class ConfigTests(unittest.TestCase):
    """Вложенные конструкции, примеры и некорректный ввод."""

    def test_examples(self):
        def read(name):
            source = (EXAMPLES / (name + ".conf")).read_text(encoding="utf-8")
            return tomllib.loads(translate(source))

        self.assertEqual(read("weather")["interval"], 15.0)
        self.assertEqual(read("game")["world"]["spawn"], [128.0, 64.0])
        service = read("network")["services"][0]
        self.assertEqual(service["limits"]["attempts"], 4)

    def test_nested_values_and_comments(self):
        source = """' строка
        =begin
        } любой текст
        =end
        var item = { empty : []; };
        var default = .(item).;
        [ 7. [.(default).] {} ]
        """
        expected = {"value": [7.0, [{"empty": []}], {}]}
        self.assertEqual(tomllib.loads(translate(source)), expected)

    def test_errors_include_position(self):
        for source in (
            "1", "varx = 1.; {}", "[-2.]", "[1., 2.]",
            "{ x : 1. }", "{ 1x : 0.; }",
            "=begin\nбез конца", "{x: 1.; x: 2.;}", ".(unknown).",
            "var x = 1.; var x = 2.; {}", "var x = .(y).; var y = 1.;",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, r"\d+:\d+:"):
                    translate(source)
