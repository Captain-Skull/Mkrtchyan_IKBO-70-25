"""Перевод учебного конфигурационного языка в TOML."""

from pathlib import Path

from lark import Lark, Tree, UnexpectedInput
from tomli_w import dumps

PARSER = Lark.open(
    Path(__file__).with_name("syntax.lark"), parser="lalr"
)


class ConfigError(ValueError):
    """Ошибка исходной конфигурации."""


def fail(token, message):
    """Привязать семантическую ошибку к позиции имени."""
    raise ConfigError(f"{token.line}:{token.column}: {message}")


def evaluate(node, constants):
    """Вычислить значение узла, используя уже объявленные константы."""
    if node.data == "number":
        return float(node.children[0])
    if node.data == "array":
        return [evaluate(child, constants) for child in node.children]
    if node.data == "mapping":
        return mapping(node, constants)
    name = node.children[0]
    if name not in constants:
        fail(name, f"неизвестная константа {name}")
    return constants[name]


def mapping(node, constants):
    """Вычислить словарь и проверить уникальность ключей."""
    result = {}
    for entry in node.children:
        name, value = entry.children
        if name in result:
            fail(name, f"повтор ключа {name}")
        result[str(name)] = evaluate(value, constants)
    return result


def document(syntax: Tree):
    """Обработать объявления слева направо и вычислить корень."""
    constants = {}
    for node in syntax.children:
        if node.data != "declaration":
            result = evaluate(node, constants)
            return result if isinstance(result, dict) else {"value": result}
        name, value = node.children
        if name in constants:
            fail(name, f"повтор объявления {name}")
        constants[name] = evaluate(value, constants)
    return {}


def translate(source):
    """Вернуть TOML или сообщить позицию ошибки исходного текста."""
    try:
        syntax = PARSER.parse(source)
    except UnexpectedInput as error:
        position = f"{error.line}:{error.column}"
        context = error.get_context(source).rstrip()
        message = f"{position}: ошибка синтаксиса\n{context}"
        raise ConfigError(message) from error
    return dumps(document(syntax))
