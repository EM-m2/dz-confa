"""Проверки синтаксиса словарей и преобразования в Python."""

import unittest

from lark.exceptions import UnexpectedInput

from src.parser import parse_config


class DictionaryTests(unittest.TestCase):
    """Проверки простых и вложенных словарей."""

    def test_empty_dictionary(self):
        """Словарь может не содержать записей."""
        self.assertEqual(parse_config("{}"), {})

    def test_single_entry(self):
        """Словарь из одной записи сохраняет её ключ и значение."""
        text = "{ name = q(Server); }"
        self.assertEqual(parse_config(text), {"name": "Server"})

    def test_multiple_entries(self):
        """Сохраняются все записи с разными ключами."""
        text = "{ name = q(Server); port = 0o120; host = q(localhost); }"
        expected = {"name": "Server", "port": 80, "host": "localhost"}
        self.assertEqual(parse_config(text), expected)

    def test_octal_number(self):
        """Оба варианта префикса дают целое число Python."""
        text = "{ port = 0o120; timeout = 0O36; }"
        self.assertEqual(parse_config(text), {"port": 80, "timeout": 30})

    def test_string_value(self):
        """Пробелы, кириллица и знаки внутри строки сохраняются."""
        text = "{ name = q( Сервер ; {тест} ); }"
        self.assertEqual(parse_config(text), {"name": " Сервер ; {тест} "})

    def test_nested_dictionary(self):
        """Значением записи может быть словарь."""
        text = "{ app = { name = q(Test); port = 0o12; }; }"
        expected = {"app": {"name": "Test", "port": 10}}
        self.assertEqual(parse_config(text), expected)

    def test_multiple_nesting_levels(self):
        """Словари преобразуются рекурсивно на каждом уровне."""
        text = """
        {
            database = {
                host = q(localhost);
                settings = { timeout = 0o36; };
            };
        }
        """
        expected = {
            "database": {"host": "localhost", "settings": {"timeout": 30}}
        }
        self.assertEqual(parse_config(text), expected)

    def test_comments(self):
        """Оба вида комментариев пропускаются внутри словаря."""
        text = "{ \\ Проверка\n name /* первый\nключ */ = q(Server); }"
        self.assertEqual(parse_config(text), {"name": "Server"})

    def test_missing_semicolon(self):
        """Каждая запись должна заканчиваться точкой с запятой."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ name = q(Server) }")

    def test_missing_equal_sign(self):
        """Между именем и значением требуется знак равенства."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ name q(Server); }")

    def test_invalid_name(self):
        """В ключе словаря недопустимы цифры."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ server1 = q(Test); }")

    def test_unclosed_dictionary(self):
        """Нельзя опустить закрывающую скобку внешнего словаря."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ server = { name = q(Test); };")

    def test_invalid_number(self):
        """Словарь допускает только восьмеричные числа."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ port = 123; }")
