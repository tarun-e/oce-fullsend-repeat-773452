import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from summarize_job_results import MAX_INPUT_BYTES, main


class SummarizeJobResultsTests(unittest.TestCase):
    def run_cli(self, content):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "results.json"
            input_path.write_bytes(content)
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = main([str(input_path)])
        return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_mixed_results_print_totals_in_fixed_order(self):
        records = [
            {"job": "compile", "status": "passed"},
            {"job": "unit tests", "status": "failed"},
            {"job": "package", "status": "passed"},
        ]

        exit_code, stdout, stderr = self.run_cli(json.dumps(records).encode())

        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout, "passed: 2\nfailed: 1\n")
        self.assertEqual(stderr, "")

    def test_empty_array_reports_zero_totals(self):
        exit_code, stdout, stderr = self.run_cli(b"[]")

        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout, "passed: 0\nfailed: 0\n")
        self.assertEqual(stderr, "")

    def test_malformed_record_is_rejected_without_disclosing_job_name(self):
        records = [{"job": "private-job-name", "status": "passed"}, "not a record"]

        exit_code, stdout, stderr = self.run_cli(json.dumps(records).encode())

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("error: record 1 must be an object", stderr)
        self.assertNotIn("private-job-name", stderr)

    def test_unknown_status_is_rejected_without_disclosing_job_name(self):
        records = [{"job": "private-job-name", "status": "queued"}]

        exit_code, stdout, stderr = self.run_cli(json.dumps(records).encode())

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("unknown status", stderr)
        self.assertNotIn("private-job-name", stderr)

    def test_non_string_status_is_rejected_with_concise_diagnostic(self):
        records = [{"job": "private-job-name", "status": ["passed"]}]

        exit_code, stdout, stderr = self.run_cli(json.dumps(records).encode())

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("unknown status", stderr)
        self.assertNotIn("Traceback", stderr)
        self.assertNotIn("private-job-name", stderr)

    def test_empty_document_is_rejected(self):
        exit_code, stdout, stderr = self.run_cli(b"")

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("valid UTF-8 JSON", stderr)

    def test_input_over_one_mib_is_rejected(self):
        contents = b" " * (MAX_INPUT_BYTES + 1)

        exit_code, stdout, stderr = self.run_cli(contents)

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("1 MiB limit", stderr)


if __name__ == "__main__":
    unittest.main()
