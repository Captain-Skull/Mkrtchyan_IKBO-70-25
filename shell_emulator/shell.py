"""Разбор строки и исполнение команд без привязки к GUI."""

from dataclasses import dataclass
from pathlib import Path

from vfs import VFS, VFSError

SINGLE_PATH = 1
MOVE_PATHS = 2


class ShellError(Exception):
    """Ожидаемая ошибка команды, которую нужно показать пользователю."""


@dataclass
class Result:
    output: str = ""
    clear: bool = False
    exit: bool = False
    error: bool = False


def parse_command(line: str) -> tuple[str, list[str]]:
    parts = line.split()
    return (parts[0], parts[1:]) if parts else ("", [])


class Shell:
    def __init__(self, vfs=None):
        self.vfs = vfs if vfs is not None else VFS()
        self.cwd = "/"
        self.commands = {
            "exit": self.exit,
            "vfs-save": self.vfs_save,
            "ls": self.ls,
            "cd": self.cd,
            "echo": self.echo,
            "clear": self.clear,
            "rev": self.rev,
            "mv": self.mv,
        }

    @property
    def prompt(self) -> str:
        return f"student@vfs:{self.cwd}$ "

    def execute(self, line: str) -> Result:
        """Разобрать ввод и вызвать обработчик команды."""
        command, args = parse_command(line)
        if not command:
            return Result()
        handler = self.commands.get(command)
        try:
            if handler is None:
                raise ShellError(f"{command}: неизвестная команда")
            return handler(args)
        except (ShellError, VFSError) as exc:
            return Result(f"Ошибка: {exc}\n", error=True)

    def exit(self, args):
        if args:
            raise ShellError("exit: аргументы не поддерживаются")
        return Result(exit=True)

    def vfs_save(self, args):
        if len(args) != SINGLE_PATH:
            raise ShellError(
                "vfs-save: ожидается один путь в файловой системе ОС"
            )
        self.vfs.save(Path(args[0]))
        return Result(f"VFS сохранена: {args[0]}\n")

    def ls(self, args):
        show_hidden = "-a" in args
        paths = [arg for arg in args if arg != "-a"]
        if (
            args.count("-a") > SINGLE_PATH
            or len(paths) > SINGLE_PATH
            or any(arg.startswith("-") for arg in paths)
        ):
            raise ShellError("ls: использование: ls [-a] [путь]")
        path = self.vfs.resolve(paths[0] if paths else ".", self.cwd)
        names = self.vfs.list_directory(path, show_hidden)
        return Result("".join(name + "\n" for name in names))

    def cd(self, args):
        if len(args) > SINGLE_PATH:
            raise ShellError("cd: ожидается не более одного пути")
        path = self.vfs.resolve(args[0] if args else "/", self.cwd)
        if self.vfs.nodes[path].kind != "dir":
            raise ShellError(f"cd: не каталог: {path}")
        self.cwd = path
        return Result()

    def echo(self, args):
        no_newline = bool(args and args[0] == "-n")
        text = " ".join(args[1:] if no_newline else args)
        return Result(text + ("" if no_newline else "\n"))

    def clear(self, args):
        if args:
            raise ShellError("clear: аргументы не поддерживаются")
        return Result(clear=True)

    def rev(self, args):
        if not args:
            raise ShellError(
                "rev: ожидается хотя бы один путь к текстовому файлу"
            )
        output = []
        for arg in args:
            text = self.vfs.read_text(self.vfs.resolve(arg, self.cwd))
            for line in text.splitlines(keepends=True):
                body = line.rstrip("\r\n")
                output.append(body[::-1] + line[len(body):])
        return Result("".join(output))

    def mv(self, args):
        if len(args) != MOVE_PATHS:
            raise ShellError(
                "mv: использование: mv источник назначение"
            )
        source, target = self.vfs.move(args[0], args[1], self.cwd)
        if self.cwd == source or self.cwd.startswith(source + "/"):
            self.cwd = target + self.cwd[len(source):]
        return Result()
