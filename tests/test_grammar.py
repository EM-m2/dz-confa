"""Проверки распознавания базовых конструкций грамматикой Lark."""

import unittest

from lark.exceptions import UnexpectedInput

from src.parser import parse_text


class GrammarTests(unittest.TestCase):
    """Проверки отдельных значений и идентификаторов."""

    def test_octal_number(self):
        """Распознаются числа со строчной буквой o."""
        for text in ("0o0", "0o7", "0o17", "0o777"):
            with self.subTest(text=text):
                tree = parse_text(text)
                self.assertEqual(tree.data, "number")
                self.assertEqual(tree.children, [text])

    def test_uppercase_octal_prefix(self):
        """Распознаётся число с заглавной буквой O."""
        tree = parse_text("0O120")
        self.assertEqual(tree.data, "number")
        self.assertEqual(tree.children, ["0O120"])

    def test_invalid_octal_number(self):
        """Отклоняются неверные цифры и числа в других форматах."""
        for text in ("0o8", "0o19", "0o78", "0x10", "123", "0o"):
            with self.subTest(text=text):
                with self.assertRaises(UnexpectedInput):
                    parse_text(text)

    def test_q_string(self):
        """Обычная, пустая и содержащая пробел строка распознаются."""
        for text in ("q(Hello)", "q(Test Server)", "q()"):
            with self.subTest(text=text):
                tree = parse_text(text)
                self.assertEqual(tree.data, "string")
                self.assertEqual(tree.children, [text])

    def test_cyrillic_string(self):
        """В строке распознаются кириллические буквы."""
        for text in ("q(Привет)", "q(Привет, мир)"):
            with self.subTest(text=text):
                tree = parse_text(text)
                self.assertEqual(tree.data, "string")
                self.assertEqual(tree.children, [text])

    def test_identifier(self):
        """Распознаётся имя из строчных латинских букв."""
        for text in ("name", "server", "database"):
            with self.subTest(text=text):
                tree = parse_text(text, start="identifier")
                self.assertEqual(tree.data, "identifier")
                self.assertEqual(tree.children, [text])

    def test_invalid_identifier(self):
        """Недопустимы заглавные буквы, цифры и подчёркивания."""
        for text in ("Name", "server1", "my_name", "SERVER"):
            with self.subTest(text=text):
                with self.assertRaises(UnexpectedInput):
                    parse_text(text, start="identifier")

    def test_line_comment(self):
        """Однострочный комментарий пропускается до конца строки."""
        text = "\\ Проверка числа\n0o120"
        self.assertEqual(parse_text(text), parse_text("0o120"))

    def test_block_comment(self):
        """Многострочный комментарий пропускается целиком."""
        text = "/*\nПроверка многострочного комментария\n*/\nq(Server)"
        self.assertEqual(parse_text(text), parse_text("q(Server)"))

    def test_unclosed_string(self):
        """Незакрытая строка вызывает синтаксическую ошибку Lark."""
        with self.assertRaises(UnexpectedInput):
            parse_text("q(Hello")
