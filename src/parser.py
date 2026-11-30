"""Синтаксический разбор учебного конфигурационного языка."""

from lark import Lark, Transformer, Tree
from lark.exceptions import VisitError


class ConstantError(ValueError):
    """Ошибка объявления или использования константы."""


class _ConfigTransformer(Transformer):
    """Преобразовать узлы дерева Lark в значения Python."""

    def __init__(self):
        """Создать таблицу констант для одной конфигурации."""
        super().__init__()
        self.constants = {}

    def config(self, children):
        """Вернуть основной словарь после обработки объявлений."""
        return children[-1]

    def constant_declaration(self, children):
        """Сохранить вычисленное значение под новым именем."""
        name, value = children
        if name in self.constants:
            raise ConstantError(f"Константа '{name}' уже объявлена.")
        self.constants[name] = value

    def constant_reference(self, children):
        """Подставить значение ранее объявленной константы."""
        name = children[0][1:-1]
        if name not in self.constants:
            raise ConstantError(f"Константа '{name}' ещё не объявлена.")
        return self.constants[name]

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
    """Вернуть словарь Python с подставленными значениями констант."""
    tree = parse_text(text, start="config")
    try:
        return _ConfigTransformer().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ConstantError):
            raise error.orig_exc from None
        raise
