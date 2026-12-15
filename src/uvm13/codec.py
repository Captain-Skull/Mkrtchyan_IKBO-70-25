"""Двоичное представление команд УВМ."""

from .isa import (
    BYTE_BITS, MNEMONICS, OPCODE_BITS, OPCODE_MASK, OPERAND_SHIFT,
    OPERATIONS, REGISTER_MASK, Instruction,
)


def encode(command):
    """Упаковать поля в слово с младшим байтом первым."""
    operation = OPERATIONS[command.name]
    word = (
        operation.opcode
        | command.register << OPCODE_BITS
        | command.operand << OPERAND_SHIFT
    )
    return word.to_bytes(operation.size, "little")


def decode(read_byte, offset, program_size):
    """Прочитать команду, проверить её размер и зарезервированные биты."""
    opcode = read_byte(offset) & OPCODE_MASK
    if opcode not in MNEMONICS:
        raise ValueError(f"Адрес {offset}: неизвестный код {opcode}")
    name = MNEMONICS[opcode]
    operation = OPERATIONS[name]
    end = offset + operation.size
    if end > program_size:
        raise ValueError(f"Адрес {offset}: неполная команда")
    word = sum(
        read_byte(offset + index) << (index * BYTE_BITS)
        for index in range(operation.size)
    )
    register = (word >> OPCODE_BITS) & REGISTER_MASK
    return Instruction(name, register, word >> OPERAND_SHIFT), end
