"""Поля команд УВМ варианта 13."""

from dataclasses import dataclass

OPCODE_BITS = 3
REGISTER_BITS = 6
OPERAND_SHIFT = OPCODE_BITS + REGISTER_BITS
WORD_BYTES = 5
SQRT_BYTES = 2
LITERAL_BITS = 24
ADDRESS_BITS = 31
BYTE_BITS = 8
REGISTER_COUNT = 1 << REGISTER_BITS
ADDRESS_LIMIT = 1 << ADDRESS_BITS
OPCODE_MASK = (1 << OPCODE_BITS) - 1
REGISTER_MASK = REGISTER_COUNT - 1


@dataclass(frozen=True)
class Operation:
    """Код, размер команды и ширина поля C."""

    opcode: int
    size: int
    operand_bits: int


OPERATIONS = {
    "load": Operation(1, WORD_BYTES, LITERAL_BITS),
    "read": Operation(6, WORD_BYTES, ADDRESS_BITS),
    "write": Operation(5, WORD_BYTES, ADDRESS_BITS),
    "sqrt": Operation(4, SQRT_BYTES, REGISTER_BITS),
}
MNEMONICS = {operation.opcode: name for name, operation in OPERATIONS.items()}


@dataclass(frozen=True)
class Instruction:
    """Внутреннее представление команды и её операндов."""

    name: str
    register: int
    operand: int

    def __post_init__(self):
        """Проверить, что операнды помещаются в свои поля."""
        operation = OPERATIONS[self.name]
        if not 0 <= self.register < REGISTER_COUNT:
            raise ValueError(f"Недопустимый регистр r{self.register}")
        if not 0 <= self.operand < (1 << operation.operand_bits):
            raise ValueError(f"Операнд вне диапазона: {self.operand}")

    def fields(self):
        """Представить команду полями спецификации."""
        opcode = OPERATIONS[self.name].opcode
        return f"A={opcode}, B={self.register}, C={self.operand}"
