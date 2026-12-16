"""Проверки интерпретатора, общей памяти и XML."""

from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from uvm13.assembler import parse_program
from uvm13.codec import encode
from uvm13.interpreter import dump_memory
from uvm13.machine import Machine

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "uvm13"


def run_example(name):
    """Собрать и выполнить пример из репозитория."""
    source = (EXAMPLES / (name + ".asm")).read_text(encoding="utf-8")
    machine = Machine(b"".join(map(encode, parse_program(source))))
    machine.run()
    return machine


class MachineTests(unittest.TestCase):
    """Проверки поведения виртуальной машины."""

    def test_copy_and_dump(self):
        machine = run_example("copy")
        source = [machine.cell(i) for i in range(1000, 1003)]
        self.assertEqual(source, [3, 5, 8])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "copy.xml"
            dump_memory(machine, 1009, 1012, path)
            cells = ElementTree.parse(path).findall("cell")
        self.assertEqual([cell.get("address") for cell in cells],
                         ["1009", "1010", "1011", "1012"])
        self.assertEqual([cell.text for cell in cells], ["0", "3", "5", "8"])

    def test_execution_uses_live_shared_memory(self):
        source = "load r0, 9\nwrite r0, 10\nload r0, 9\nread r2, 0"
        machine = Machine(b"".join(map(encode, parse_program(source))))
        machine.run()
        self.assertEqual(machine.registers[1], 9)
        self.assertEqual(machine.registers[2], 1)

    def test_invalid_bytecode(self):
        for binary in (bytes.fromhex("00"), bytes.fromhex("01"),
                       bytes.fromhex("01 00 00 00 80")):
            with self.subTest(binary=binary):
                with self.assertRaises(ValueError):
                    Machine(binary).run()

    def test_sqrt_loads_indirect_operand(self):
        machine = run_example("sqrt")
        self.assertEqual(machine.cell(1000), 2)
        self.assertAlmostEqual(machine.cell(1001), 1.4142135623730951)
        self.assertEqual(machine.registers[2], 1000)

    def test_sqrt_rejects_fractional_address(self):
        source = (EXAMPLES / "sqrt.asm").read_text(encoding="utf-8")
        source += "\nsqrt r4, r3\n"
        binary = b"".join(map(encode, parse_program(source)))
        with self.assertRaisesRegex(ValueError, "Дробный адрес"):
            Machine(binary).run()

    def test_three_vectors_are_updated_in_place(self):
        for name, expected in {
            "squares": [0, 1, 2, 3, 4, 5, 6],
            "mixed": [1.414214, 1.732051, 2.236068, 2.645751,
                      3.162278, 8, 9],
            "large": [10, 12, 16, 32, 64, 256, 4095.999878],
        }.items():
            with self.subTest(name=name):
                machine = run_example(name)
                for address, result in enumerate(expected, 1000):
                    self.assertAlmostEqual(machine.cell(address), result,
                                           places=5)
