import io
import json
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from presidio_analyzer import AnalyzerEngine, RecognizerResult

from presidio_ro_anonymizer import (
    RomanianCnpRecognizer,
    anonymize_text,
    build_analyzer,
    cnp_checksum_valid,
    main,
)


class CnpTests(unittest.TestCase):
    def test_new_and_resident_codes_with_checksum(self):
        for value in ("5240229703216", "7850412220899", "8850412220890", "9850412220892"):
            with self.subTest(value=value):
                self.assertTrue(cnp_checksum_valid(value))

    def test_invalid_calendar_date_or_checksum(self):
        self.assertFalse(cnp_checksum_valid("5230229703218"))  # 29 February 2023
        self.assertFalse(cnp_checksum_valid("5240229703217"))  # wrong checksum
        self.assertFalse(cnp_checksum_valid("５２４０２２９７０３２１６"))

    def test_grouped_cnp_does_not_consume_adjacent_text(self):
        value = "5 24-02-29 70 321 6"
        text = f"CNP: {value}, document de test"
        results = RomanianCnpRecognizer().analyze(text, entities=["CNP_RO"])
        self.assertEqual([text[result.start:result.end] for result in results], [value])


class RedactionTests(unittest.TestCase):
    def test_partial_and_nested_overlaps_keep_the_whole_detected_span(self):
        text = "before 0123456789 after"
        analyzer = Mock(spec=AnalyzerEngine)
        analyzer.analyze.return_value = [
            RecognizerResult("PERSON", 7, 12, 0.85),
            RecognizerResult("PHONE_NUMBER", 9, 17, 0.4),
            RecognizerResult("LOCATION", 13, 16, 0.85),
        ]
        output, entities = anonymize_text(analyzer, text)
        self.assertEqual(output, "before <PHONE_NUMBER_1> after")
        self.assertEqual(entities, [{"text": "0123456789", "type": "PHONE_NUMBER",
                                     "start": 7, "end": 17, "score": 0.4,
                                     "placeholder": "<PHONE_NUMBER_1>"}])

    def test_repeated_values_and_line_breaks(self):
        text = "Ana\r\nAna, clinică"
        analyzer = Mock(spec=AnalyzerEngine)
        analyzer.analyze.return_value = [
            RecognizerResult("PERSON", 5, 8, 0.85),
            RecognizerResult("PERSON", 0, 3, 0.85),
        ]
        self.assertEqual(anonymize_text(analyzer, text)[0], "<PERSON_1>\r\n<PERSON_1>, clinică")
        analyzer.analyze.return_value = [RecognizerResult("PERSON", 0, 8, 0.85)]
        self.assertEqual(anonymize_text(analyzer, text)[0], "<PERSON_1>\r\n, clinică")

    def test_missing_model_has_an_offline_error(self):
        with patch("spacy.util.is_package", return_value=False), patch("spacy.cli.download") as download:
            with self.assertRaisesRegex(RuntimeError, "python -m spacy download ro_core_news_lg"):
                build_analyzer()
            download.assert_not_called()


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "input"
        self.source.mkdir()
        self.document = self.source / "sample.txt"
        self.document.write_bytes(b"Contact: test@example.com\r\n")
        self.analyzer = Mock(spec=AnalyzerEngine)
        self.analyzer.analyze.return_value = [RecognizerResult("EMAIL_ADDRESS", 9, 25, 1.0)]

    def invoke(self, *args):
        with (
            patch.object(sys, "argv", ["anonymizer", *map(str, args)]),
            redirect_stderr(io.StringIO()),
            patch("presidio_ro_anonymizer.build_analyzer", return_value=self.analyzer),
        ):
            main()

    def test_single_file_folder_and_private_report_by_default(self):
        destination = self.root / "output"
        self.invoke(self.source, "-o", destination, "--json")
        self.assertEqual((destination / "sample.txt").read_bytes(), b"Contact: <EMAIL_ADDRESS_1>\r\n")
        report = destination / "sample_entities.json"
        entities = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(entities[0]["placeholder"], "<EMAIL_ADDRESS_1>")
        self.assertNotIn("text", entities[0])
        self.assertNotIn("test@example.com", report.read_text(encoding="utf-8"))

        self.invoke(self.document, "-o", destination, "--json", "--include-original")
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))[0]["text"], "test@example.com")

    def test_input_file_cannot_be_overwritten(self):
        for input_path, output_path in ((self.document, self.document), (self.source, self.source)):
            with self.subTest(input_path=input_path), self.assertRaises(SystemExit) as failure:
                self.invoke(input_path, "-o", output_path)
            self.assertEqual(failure.exception.code, 2)
            self.assertEqual(self.document.read_bytes(), b"Contact: test@example.com\r\n")
        self.analyzer.analyze.assert_not_called()


if __name__ == "__main__":
    unittest.main()
