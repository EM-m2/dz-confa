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
        cases = (
            ("0o0", 0), ("0o7", 7), ("0o10", 8), ("0o17", 15),
            ("0o120", 80), ("0O120", 80), ("0O36", 30), ("0o777", 511),
        )
        for number, expected in cases:
            with self.subTest(number=number):
                result = parse_config(f"{{ value = {number}; }}")
                self.assertEqual(result, {"value": expected})
                self.assertIs(type(result["value"]), int)

    def test_string_value(self):
        """Пробелы, кириллица и знаки внутри строки сохраняются."""
        text = "{ name = q( Сервер ; {тест} ); empty = q(); }"
        expected = {"name": " Сервер ; {тест} ", "empty": ""}
        self.assertEqual(parse_config(text), expected)

    def test_nested_dictionary(self):
        """Значением записи может быть словарь."""
        text = "{ app = { name = q(Test); port = 0o12; }; }"
        expected = {"app": {"name": "Test", "port": 10}}
        self.assertEqual(parse_config(text), expected)

    def test_multiple_nesting_levels(self):
        """Словари преобразуются рекурсивно на каждом уровне."""
        text = """
        {
            company = {
                name = q(Transport);
                settings = {
                    timeout = 0o36;
                    database = { host = q(localhost); port = 0o120; };
                };
            };
        }
        """
        expected = {
            "company": {
                "name": "Transport",
                "settings": {
                    "timeout": 30,
                    "database": {"host": "localhost", "port": 80},
                },
            },
        }
        self.assertEqual(parse_config(text), expected)

    def test_sibling_dictionaries(self):
        """Несколько вложенных словарей могут быть соседними."""
        text = "{ server = { port = 0o12; }; settings = {}; }"
        expected = {"server": {"port": 10}, "settings": {}}
        self.assertEqual(parse_config(text), expected)

    def test_comments(self):
        """Оба вида комментариев пропускаются внутри словаря."""
        text = r"""
        \ Перед словарём
        /* Первый блок */
        /* Второй
           блок */
        {
            name /* Перед знаком
                    равенства */ = q(Server);
            \ Между записями
            child = { /* Во вложенном словаре */ port = 0o12; };
        }
        """
        expected = {"name": "Server", "child": {"port": 10}}
        self.assertEqual(parse_config(text), expected)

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

    def test_invalid_dictionary_syntax(self):
        """Парсер отклоняет лишние скобки и некорректный текст."""
        cases = (
            ("лишняя закрывающая скобка", "{} }"),
            ("незакрытая строка", "{ name = q(Hello; }"),
            ("незакрытый комментарий", "{ name = q(Server); } /* без конца"),
            ("недопустимый символ", "{ port = @; }"),
        )
        for cause, text in cases:
            with self.subTest(cause=cause):
                with self.assertRaises(UnexpectedInput):
                    parse_config(text)
