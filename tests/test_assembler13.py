"""Проверки разбора команд и эталонных полей."""

from pathlib import Path
import unittest

from uvm13.assembler import parse_program

SPEC = Path(__file__).resolve().parents[1] / "examples" / "uvm13" / "spec.asm"


class AssemblerTests(unittest.TestCase):
    """Эталонные команды и проверка операндов."""

    def test_reference_fields(self):
        commands = parse_program(SPEC.read_text(encoding="utf-8"))
        self.assertEqual([command.fields() for command in commands], [
            "A=1, B=55, C=7",
            "A=6, B=8, C=189",
            "A=5, B=43, C=24",
            "A=4, B=61, C=54",
        ])

    def test_bad_arguments(self):
        for line in (
            "load r64, 0", "read r0, 2147483648", "load r0, 16777216",
            "sqrt r1, r64", "sqrt r1, 0", "write r1, r0", "other r0, 0",
        ):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "Строка 2"):
                    parse_program("; комментарий\n" + line)

    def test_reference_bytes(self):
        from uvm13.codec import encode

        commands = parse_program(SPEC.read_text(encoding="utf-8"))
        self.assertEqual([encode(command).hex(" ") for command in commands], [
            "b9 0f 00 00 00",
            "46 7a 01 00 00",
            "5d 31 00 00 00",
            "ec 6d",
        ])
