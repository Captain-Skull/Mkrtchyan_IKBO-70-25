"""Командная строка интерпретатора и экспорт памяти."""

import argparse
from pathlib import Path
from xml.etree import ElementTree

from .isa import ADDRESS_LIMIT
from .machine import Machine

MAX_DUMP_CELLS = 100_000


def dump_memory(machine, start, end, target):
    """Записать в XML все ячейки диапазона, включая границы и нули."""
    if not 0 <= start <= end < ADDRESS_LIMIT:
        raise ValueError("Неверные границы дампа памяти")
    if end - start + 1 > MAX_DUMP_CELLS:
        raise ValueError(f"Диапазон превышает {MAX_DUMP_CELLS} ячеек")
    root = ElementTree.Element("memory", start=str(start), end=str(end))
    for address in range(start, end + 1):
        node = ElementTree.SubElement(root, "cell", address=str(address))
        node.text = str(machine.cell(address))
    ElementTree.indent(root)
    tree = ElementTree.ElementTree(root)
    tree.write(target, encoding="utf-8", xml_declaration=True)


def main():
    """Исполнить бинарную программу и записать дамп памяти."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    args = parser.parse_args()
    try:
        machine = Machine(args.input.read_bytes())
        machine.run()
        dump_memory(machine, args.start, args.end, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
