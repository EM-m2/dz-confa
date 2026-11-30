"""Точка входа конфигурационного транслятора."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from lark.exceptions import UnexpectedInput

from src.parser import ConstantError, parse_config

JSON_INDENT = 4


class ConversionError(Exception):
    """Ошибка чтения, разбора или сохранения конфигурации."""


def parse_args() -> argparse.Namespace:
    """Получить пути входного и выходного файлов из командной строки."""
    parser = argparse.ArgumentParser(
        description="Преобразует учебный конфигурационный язык в JSON.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--input", type=Path, required=True,
        help="путь к исходному файлу конфигурации в UTF-8",
    )
    parser.add_argument(
        "--output", type=Path, required=True,
        help="путь к выходному JSON-файлу",
    )
    return parser.parse_args()


def _read_input(input_path: Path) -> str:
    """Прочитать исходный файл как текст в кодировке UTF-8."""
    try:
        return input_path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise ConversionError(
            f"Входной файл '{input_path}' не найден."
        ) from error
    except UnicodeDecodeError as error:
        raise ConversionError(
            f"Входной файл '{input_path}' должен быть в кодировке UTF-8."
        ) from error
    except OSError as error:
        raise ConversionError(
            f"Не удалось прочитать '{input_path}': {error.strerror or error}"
        ) from error


def _write_json(output_path: Path, result: dict) -> None:
    """Записать JSON во временный файл и заменить им выходной файл."""
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output_path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            json.dump(result, file, ensure_ascii=False, indent=JSON_INDENT)
            file.write("\n")
        temporary_path.replace(output_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def convert_file(input_path: Path, output_path: Path) -> None:
    """Преобразовать конфигурационный файл в JSON."""
    text = _read_input(input_path)
    try:
        result = parse_config(text)
    except UnexpectedInput as error:
        context = error.get_context(text).rstrip()
        raise ConversionError(
            f"Синтаксическая ошибка в '{input_path}', строка {error.line}, "
            f"столбец {error.column}.\n{context}"
        ) from error

    try:
        destination = output_path
        if output_path.exists() or output_path.is_symlink():
            destination = output_path.resolve(strict=True)
            if not destination.is_file():
                raise ConversionError(
                    f"Выходной путь '{output_path}' должен указывать на файл."
                )
            if input_path.samefile(destination):
                raise ConversionError("Входной и выходной файлы совпадают.")
            if not os.access(destination, os.W_OK):
                raise ConversionError(
                    f"Нет разрешения на запись в '{output_path}'."
                )
        _write_json(destination, result)
    except OSError as error:
        raise ConversionError(
            f"Не удалось записать JSON в '{output_path}': "
            f"{error.strerror or error}"
        ) from error
    except ValueError as error:
        raise ConversionError(
            f"Не удалось сформировать JSON: {error}"
        ) from error


def main() -> int:
    """Запустить транслятор и вернуть код завершения."""
    args = parse_args()
    try:
        convert_file(args.input, args.output)
    except (ConversionError, ConstantError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print("Конфигурация успешно преобразована.")
    print(f"Результат сохранён: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
