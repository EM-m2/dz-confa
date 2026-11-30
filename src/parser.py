"""Синтаксический разбор учебного конфигурационного языка."""

from lark import Lark, Transformer, Tree


class _ConfigTransformer(Transformer):
    """Преобразовать узлы дерева Lark в значения Python."""

    def identifier(self, children):
        """Вернуть имя как строку."""
        return str(children[0])

    def number(self, children):
        """Преобразовать восьмеричное число в целое."""
        return int(children[0], base=8)

    def string(self, children):
        """Вернуть содержимое между q( и закрывающей скобкой."""
        return children[0][len("q("):-1]

    def entry(self, children):
        """Вернуть пару из имени и значения."""
        return tuple(children)

    def dictionary(self, children):
        """Собрать словарь из пар ключей и значений."""
        return dict(children)


def create_parser(start: str = "value") -> Lark:
    """Создать парсер с выбранным стартовым правилом."""
    return Lark.open(
        "grammar.lark", rel_to=__file__, parser="lalr", start=start
    )


def parse_text(text: str, start: str = "value") -> Tree:
    """Вернуть дерево разбора или передать исключение Lark."""
    return create_parser(start).parse(text)


def parse_config(text: str) -> dict:
    """Разобрать текст словаря и вернуть его представление в Python."""
    tree = parse_text(text, start="dictionary")
    return _ConfigTransformer().transform(tree)
