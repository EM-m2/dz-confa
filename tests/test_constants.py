"""Проверки объявления и подстановки констант."""

import unittest

from lark.exceptions import UnexpectedInput

from src.parser import ConstantError, parse_config


class ConstantTests(unittest.TestCase):
    """Проверки значений, порядка объявлений и ошибок констант."""

    def test_number_constant(self):
        """Восьмеричная константа подставляется как целое число."""
        text = "let port = 0o120\n{ serverport = $port$; }"
        self.assertEqual(parse_config(text), {"serverport": 80})

    def test_string_constant(self):
        """Содержимое q(...) подставляется как строка Python."""
        text = "let company = q(TransportCompany)\n{ name = $company$; }"
        self.assertEqual(parse_config(text), {"name": "TransportCompany"})

    def test_dictionary_constant(self):
        """Константа может хранить словарь с вложенным словарём."""
        text = """
        let port = 0o12
        let settings = {
            port = $port$;
            options = { mode = q(test); };
        }
        { server = $settings$; }
        """
        expected = {"server": {"port": 10, "options": {"mode": "test"}}}
        self.assertEqual(parse_config(text), expected)

    def test_reference_in_dictionary(self):
        """В одном словаре могут быть ссылки и обычные значения."""
        text = "let port = 0O12\n{ port = $port$; label = q($port$); }"
        self.assertEqual(parse_config(text), {"port": 10, "label": "$port$"})

    def test_reference_in_nested_dictionary(self):
        """Константа доступна на любом уровне вложенности."""
        text = """
        let country = q(Russia)
        { company = { office = { location = $country$; }; }; }
        """
        expected = {"company": {"office": {"location": "Russia"}}}
        self.assertEqual(parse_config(text), expected)

    def test_multiple_constants(self):
        """Несколько объявлений доступны в одной конфигурации."""
        text = """
        let port = 0o120
        let name = q(TestServer)
        { server = { hostname = $name$; serverport = $port$; }; }
        """
        expected = {"server": {"hostname": "TestServer", "serverport": 80}}
        self.assertEqual(parse_config(text), expected)

    def test_reference_to_earlier_constant(self):
        """В объявлении доступна ссылка на предыдущую константу."""
        text = "let first = 0o12\nlet second = $first$\n{ value = $second$; }"
        self.assertEqual(parse_config(text), {"value": 10})

    def test_repeated_reference(self):
        """Одна константа-словарь подставляется в несколько записей."""
        text = """
        let settings = { port = 0o12; }
        { first = $settings$; second = $settings$; }
        """
        result = parse_config(text)
        expected = {"first": {"port": 10}, "second": {"port": 10}}
        self.assertEqual(result, expected)
        self.assertIs(result["first"], result["second"])

    def test_unused_constant(self):
        """Объявление не добавляет запись в выходной словарь."""
        text = "let unused = q(служебное)\n{ port = 0o12; }"
        self.assertEqual(parse_config(text), {"port": 10})

    def test_unknown_constant(self):
        """В ошибке обращения указан ключ неизвестной константы."""
        message = r"^Константа 'unknown' ещё не объявлена\.$"
        with self.assertRaisesRegex(ConstantError, message):
            parse_config("{ port = $unknown$; }")

    def test_duplicate_declaration(self):
        """Повторное объявление приводит к ошибке с именем константы."""
        text = "let port = 0o12\nlet port = 0o20\n{ value = $port$; }"
        message = r"^Константа 'port' уже объявлена\.$"
        with self.assertRaisesRegex(ConstantError, message):
            parse_config(text)

    def test_reference_before_declaration(self):
        """Объявления обрабатываются в порядке появления."""
        text = "let second = $first$\nlet first = 0o12\n{ value = $second$; }"
        message = r"^Константа 'first' ещё не объявлена\.$"
        with self.assertRaisesRegex(ConstantError, message):
            parse_config(text)

    def test_invalid_declaration(self):
        """Ошибки синтаксиса и расположения объявления выявляются."""
        cases = (
            "let port 0o12\n{}",
            "let port =\n",
            "let port = 0o12;\n{}",
            "letport = 0o12\n{}",
            "{ let port = 0o12; }",
            "{}\nlet port = 0o12",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(UnexpectedInput):
                    parse_config(text)

    def test_invalid_constant_name(self):
        """В объявлении и ссылке допустимы строчные латинские буквы."""
        for text in ("let Port = 0o12\n{}", "{ value = $Port$; }"):
            with self.subTest(text=text):
                with self.assertRaises(UnexpectedInput):
                    parse_config(text)

    def test_unclosed_reference(self):
        """Ссылка требует закрывающего знака доллара."""
        with self.assertRaises(UnexpectedInput):
            parse_config("{ value = $port; }")

    def test_constants_are_local_to_configuration(self):
        """Каждый вызов начинает с пустой таблицы констант."""
        text = "let port = 0o12\n{ value = $port$; }"
        self.assertEqual(parse_config(text), {"value": 10})
        with self.assertRaises(ConstantError):
            parse_config("{ value = $port$; }")

    def test_configuration_without_constants(self):
        """Прежний синтаксис словаря сохраняется."""
        text = "{ name = q(Server); port = 0o120; }"
        self.assertEqual(parse_config(text), {"name": "Server", "port": 80})
