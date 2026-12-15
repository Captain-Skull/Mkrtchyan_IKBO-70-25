"""CSV хранится на диске; после загрузки дерево существует только в памяти."""

import base64
import binascii
import csv
import posixpath
from dataclasses import dataclass
from pathlib import Path


class VFSError(Exception):
    """Ошибка формата, доступа или операции с виртуальным деревом."""


@dataclass(frozen=True)
class Node:
    kind: str
    data: bytes = b""


def decode_row(row):
    """Проверить поля записи CSV и восстановить содержимое узла."""
    path, kind, content = row["path"], row["type"], row["content"]
    if None in row or None in (path, kind, content):
        raise VFSError("нужно ровно три поля")
    validate_path(path)
    if kind not in ("dir", "file") or (path == "/" and kind != "dir"):
        raise VFSError(f"неверный тип узла: {path}")
    if kind == "dir":
        if content:
            raise VFSError(f"каталог не должен содержать данные: {path}")
        return path, Node(kind)
    try:
        return path, Node(kind, base64.b64decode(content, validate=True))
    except (binascii.Error, ValueError) as exc:
        raise VFSError(f"неверный base64: {path}") from exc


def validate_path(path):
    """Проверить абсолютный путь из CSV."""
    if (
        not path.startswith("/") or path.startswith("//")
        or posixpath.normpath(path) != path or "\x00" in path
    ):
        raise VFSError(f"некорректный абсолютный путь: {path!r}")


class VFS:
    def __init__(self):
        self.nodes = {"/": Node("dir")}

    @classmethod
    def load(cls, source: Path):
        vfs = cls()
        seen = set()
        try:
            with source.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, strict=True)
                if reader.fieldnames != ["path", "type", "content"]:
                    raise VFSError("ожидается заголовок path,type,content")
                for row in reader:
                    try:
                        path, node = decode_row(row)
                    except VFSError as exc:
                        number = reader.line_num
                        raise VFSError(f"строка {number}: {exc}") from exc
                    if path in seen:
                        raise VFSError(f"повторяющийся путь: {path}")
                    vfs.nodes[path] = node
                    seen.add(path)
        except (OSError, UnicodeError, csv.Error) as exc:
            raise VFSError(f"не удалось загрузить {source}: {exc}") from exc
        vfs.validate_parents()
        return vfs

    def validate_parents(self):
        """Проверить наличие каталогов для всех вложенных элементов."""
        for path in self.nodes:
            if path != "/":
                parent = self.nodes.get(posixpath.dirname(path))
                if parent is None or parent.kind != "dir":
                    raise VFSError(f"отсутствует родительский каталог: {path}")

    def save(self, target: Path):
        try:
            with target.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["path", "type", "content"])
                for path, node in sorted(self.nodes.items()):
                    content = (
                        base64.b64encode(node.data).decode("ascii")
                        if node.kind == "file" else ""
                    )
                    writer.writerow([path, node.kind, content])
        except OSError as exc:
            raise VFSError(f"не удалось сохранить {target}: {exc}") from exc

    def resolve(
        self, path: str, cwd: str = "/", allow_missing: bool = False
    ) -> str:
        """Проверяем каждый компонент: file/.. не является корректным путём."""
        current = "/" if path.startswith("/") else cwd
        parts = [part for part in path.split("/") if part]
        allow_missing = allow_missing and not path.endswith("/")
        last_part = len(parts) - 1
        for index, part in enumerate(parts):
            current = self.resolve_part(current, part)
            if current not in self.nodes:
                if index == last_part and allow_missing:
                    return current
                raise VFSError(f"путь не найден: {current}")
        if path.endswith("/"):
            self.require_directory(current)
        return current

    def require_directory(self, path):
        """Сообщить об ошибке, если узел не является каталогом."""
        if self.nodes[path].kind != "dir":
            raise VFSError(f"не каталог: {path}")

    def resolve_part(self, current, part):
        """Перейти к следующей части виртуального пути."""
        self.require_directory(current)
        if part == ".":
            return current
        if part == "..":
            return posixpath.dirname(current) or "/"
        return posixpath.join(current, part)

    def list_directory(self, path: str, show_hidden: bool = False) -> list[str]:
        if self.nodes[path].kind == "file":
            return [posixpath.basename(path)]
        names = ["./", "../"] if show_hidden else []
        for child, node in self.nodes.items():
            if child == "/" or posixpath.dirname(child) != path:
                continue
            name = posixpath.basename(child)
            if show_hidden or not name.startswith("."):
                names.append(name + ("/" if node.kind == "dir" else ""))
        return sorted(names)

    def read_text(self, path: str) -> str:
        node = self.nodes[path]
        if node.kind != "file":
            raise VFSError(f"это каталог: {path}")
        try:
            return node.data.decode("utf-8")
        except UnicodeError as exc:
            raise VFSError(f"файл не является текстом UTF-8: {path}") from exc

    def move(self, source: str, destination: str, cwd: str) -> tuple[str, str]:
        source = self.resolve(source, cwd)
        target = self.resolve(destination, cwd, allow_missing=True)
        if source == "/":
            raise VFSError("нельзя перемещать корень VFS")
        if target in self.nodes and self.nodes[target].kind == "dir":
            target = posixpath.join(target, posixpath.basename(source))
        if source == target:
            raise VFSError("источник и назначение совпадают")
        if target.startswith(source + "/"):
            raise VFSError("нельзя переместить каталог внутрь самого себя")
        self.validate_replacement(source, target)
        self.relocate(source, target)
        return source, target

    def validate_replacement(self, source, target):
        """Проверить, можно ли заменить уже существующее назначение."""
        if target in self.nodes:
            if self.nodes[source].kind != self.nodes[target].kind:
                raise VFSError(
                    "нельзя заменить файл каталогом или каталог файлом"
                )
            if self.nodes[target].kind == "dir" and any(
                path.startswith(target + "/") for path in self.nodes
            ):
                raise VFSError(f"каталог назначения не пуст: {target}")

    def relocate(self, source, target):
        """Заменить пути узлов поддерева, сохранив данные в памяти."""
        moved = {
            target + path[len(source):]: node
            for path, node in self.nodes.items()
            if path == source or path.startswith(source + "/")
        }
        remaining = {
            path: node for path, node in self.nodes.items()
            if path != source and not path.startswith(source + "/")
        }
        remaining.update(moved)
        self.nodes = remaining
