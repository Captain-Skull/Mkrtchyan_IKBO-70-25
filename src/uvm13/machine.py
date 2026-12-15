"""Исполнение команд УВМ с общей памятью кода и данных."""

from math import sqrt

from .codec import decode
from .isa import ADDRESS_LIMIT, BYTE_BITS, REGISTER_COUNT

BYTE_LIMIT = 1 << BYTE_BITS


class Machine:
    """Регистры и разреженная память с нулевыми пустыми ячейками."""

    def __init__(self, binary):
        """Загрузить байты программы в начальные адреса общей памяти."""
        if len(binary) > ADDRESS_LIMIT:
            raise ValueError("Программа не помещается в память")
        self.memory = dict(enumerate(binary))
        self.program_size = len(binary)
        self.registers = [0] * REGISTER_COUNT
        self.actions = {
            "load": self.load,
            "read": self.read,
            "write": self.write,
            "sqrt": self.square_root,
        }

    def cell(self, address):
        """Прочитать ячейку памяти по 31-битному адресу."""
        if not 0 <= address < ADDRESS_LIMIT:
            raise ValueError(f"Недопустимый адрес {address}")
        return self.memory.get(address, 0)

    def fetch_byte(self, address):
        """Прочитать байт команды из той же памяти, что и данные."""
        value = self.cell(address)
        if not isinstance(value, int) or not 0 <= value < BYTE_LIMIT:
            raise ValueError(f"Адрес {address}: ячейка кода не содержит байт")
        return value

    def load(self, register, operand):
        """Загрузить непосредственное значение в регистр."""
        self.registers[register] = operand

    def read(self, register, operand):
        """Загрузить ячейку памяти в регистр."""
        self.registers[register] = self.cell(operand)

    def write(self, register, operand):
        """Записать значение регистра в память."""
        self.memory[operand] = self.registers[register]

    def square_root(self, register, operand):
        """Прочитать операнд по адресу из регистра и вычислить корень."""
        address = self.registers[operand]
        if isinstance(address, float) and address.is_integer():
            address = int(address)
        if not isinstance(address, int):
            raise ValueError(f"Дробный адрес памяти: {address}")
        self.registers[register] = sqrt(self.cell(address))

    def run(self):
        """Считать, декодировать и выполнить каждую команду по порядку."""
        offset = 0
        while offset < self.program_size:
            command, offset = decode(
                self.fetch_byte, offset, self.program_size
            )
            self.actions[command.name](command.register, command.operand)
