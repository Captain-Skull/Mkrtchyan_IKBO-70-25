"""Командная строка транслятора."""

import argparse
from pathlib import Path

from . import ConfigError, translate


def main():
    """Прочитать исходник и записать результат в указанный файл."""
    parser = argparse.ArgumentParser(description="Перевод конфигурации в TOML")
    parser.add_argument("-i", "--input", required=True, type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        result = translate(source)
        args.output.write_text(result, encoding="utf-8")
    except (OSError, UnicodeError, ConfigError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
