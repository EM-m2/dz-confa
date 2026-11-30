"""Проверки запуска CLI и создания выходных файлов."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CliTests(unittest.TestCase):
    """Проверки преобразования через точку входа программы."""

    def setUp(self):
        """Подготовить временные пути для одного теста."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.input_path = Path(directory.name) / "input config.txt"
        self.output_path = Path(directory.name) / "result.json"
        self.arguments = (
            "--input", str(self.input_path),
            "--output", str(self.output_path),
        )

    def _run_cli(self, arguments):
        """Запустить модуль CLI и получить код и потоки процесса."""
        return subprocess.run(
            [sys.executable, "-m", "src.main", *arguments],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def _convert(self, source):
        """Преобразовать текст через CLI и прочитать JSON."""
        self.input_path.write_text(source, encoding="utf-8")
        process = self._run_cli(self.arguments)
        self.assertEqual(process.returncode, 0, process.stderr)
        with self.output_path.open(encoding="utf-8") as file:
            return json.load(file)

    def test_simple_configuration(self):
        """Команда преобразует словарь с одним полем."""
        source = "{ name = q(Server); }"
        self.assertEqual(self._convert(source), {"name": "Server"})

    def test_nested_dictionary(self):
        """Вложенные словари остаются вложенными в JSON."""
        source = "{ server = { settings = { mode = q(test); }; }; }"
        expected = {"server": {"settings": {"mode": "test"}}}
        self.assertEqual(self._convert(source), expected)

    def test_octal_number(self):
        """Восьмеричное значение сохраняется десятичным числом."""
        result = self._convert("{ port = 0o120; }")
        self.assertEqual(result, {"port": 80})
        self.assertIs(type(result["port"]), int)

    def test_constant_substitution(self):
        """В JSON сохраняется вычисленное значение константы."""
        source = "let port = 0o12\n{ server = { port = $port$; }; }"
        self.assertEqual(self._convert(source), {"server": {"port": 10}})

    def test_cyrillic_string(self):
        """Кириллица видна в самом файле JSON."""
        source = "{ name = q(Сервер); }"
        self.assertEqual(self._convert(source), {"name": "Сервер"})
        self.assertIn('"Сервер"', self.output_path.read_text(encoding="utf-8"))

    def test_missing_input_file(self):
        """Отсутствующий вход даёт ошибку в stderr и ненулевой код."""
        process = self._run_cli(self.arguments)
        self.assertEqual(process.returncode, 1)
        self.assertIn("не найден", process.stderr)
        self.assertIn(self.input_path.name, process.stderr)
        self.assertFalse(self.output_path.exists())

    def test_syntax_error(self):
        """Ошибка содержит позицию, старый JSON сохраняется."""
        self.input_path.write_text("{\n    port = 0o120\n}", encoding="utf-8")
        previous_json = '{"previous": true}\n'
        self.output_path.write_text(previous_json, encoding="utf-8")
        process = self._run_cli(self.arguments)
        self.assertEqual(process.returncode, 1)
        self.assertIn("Синтаксическая ошибка", process.stderr)
        self.assertIn("строка 3, столбец 1", process.stderr)
        self.assertEqual(
            self.output_path.read_text(encoding="utf-8"), previous_json
        )

    def test_unknown_constant(self):
        """Ошибка неизвестной константы содержит её имя."""
        self.input_path.write_text("{ port = $unknown$; }", encoding="utf-8")
        process = self._run_cli(self.arguments)
        self.assertEqual(process.returncode, 1)
        self.assertIn("Константа 'unknown' ещё не объявлена", process.stderr)
        self.assertFalse(self.output_path.exists())

    def test_missing_required_argument(self):
        """Argparse сообщает об отсутствии обязательного --output."""
        process = self._run_cli(self.arguments[:2])
        self.assertEqual(process.returncode, 2)
        self.assertIn("--output", process.stderr)
        self.assertFalse(self.output_path.exists())

    def test_json_file_format(self):
        """Отступ в JSON составляет четыре пробела."""
        self.assertEqual(self._convert("{ port = 0o12; }"), {"port": 10})
        formatted = '{\n    "port": 10\n}\n'
        self.assertEqual(
            self.output_path.read_text(encoding="utf-8"), formatted
        )
