"""Ассемблер учебной виртуальной машины."""

import argparse
from pathlib import Path
import re

from .codec import encode
from .isa import Instruction

LINE = re.compile(
    r"(load|read|write|sqrt)\s+r([0-9]+)\s*,\s*(r?)([0-9]+)",
    re.ASCII,
)


def parse_line(line):
    """Преобразовать одну команду в промежуточное представление."""
    match = LINE.fullmatch(line)
    if not match:
        raise ValueError("ожидается команда вида load r0, 25")
    name, register, prefix, operand = match.groups()
    if (name == "sqrt") != bool(prefix):
        raise ValueError("второй операнд sqrt — регистр, остальных — число")
    return Instruction(name, int(register), int(operand))


def parse_program(source):
    """Разобрать программу и дополнить ошибки номером строки."""
    commands = []
    for number, line in enumerate(source.splitlines(), start=1):
        command = line.partition(";")[0].strip()
        if command:
            try:
                commands.append(parse_line(command))
            except ValueError as error:
                raise ValueError(f"Строка {number}: {error}") from error
    return commands


def main():
    """Прочитать текстовую программу и записать машинный код."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("--test", action="store_true", help="показать байты")
    parser.add_argument("--fields", action="store_true", help="показать A/B/C")
    args = parser.parse_args()
    try:
        commands = parse_program(args.input.read_text(encoding="utf-8-sig"))
        words = [encode(command) for command in commands]
        binary = b"".join(words)
        args.output.write_bytes(binary)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")
    print(f"Размер двоичного файла: {len(binary)} байт")
    if args.test:
        for word in words:
            print(", ".join(f"0x{byte:02X}" for byte in word))
    if args.fields:
        for command in commands:
            print(command.fields())


if __name__ == "__main__":
    main()
