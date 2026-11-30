"""Синтаксический разбор учебного конфигурационного языка."""

from lark import Lark, Tree


def create_parser(start: str = "value") -> Lark:
    """Создать парсер с выбранным стартовым правилом."""
    return Lark.open(
        "grammar.lark", rel_to=__file__, parser="lalr", start=start
    )


def parse_text(text: str, start: str = "value") -> Tree:
    """Вернуть дерево разбора или передать исключение Lark."""
    return create_parser(start).parse(text)
