"""Проверки интерпретатора, общей памяти и XML."""

from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as xml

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
        self.assertEqual([machine.cell(i) for i in range(1000, 1003)], [3, 5, 8])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "copy.xml"
            dump_memory(machine, 1009, 1012, path)
            cells = xml.parse(path).findall("cell")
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
