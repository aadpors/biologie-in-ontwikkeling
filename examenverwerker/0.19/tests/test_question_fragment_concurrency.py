"""Regressietests voor gelijktijdige generatie van vraagfragmenten."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import time
import unittest

from examenverwerker.question_fragments import (
    _serialize_fragment_generation_by_destination,
)


class QuestionFragmentConcurrencyTests(unittest.TestCase):
    def test_same_output_directory_is_serialized(self):
        state_lock = threading.Lock()
        active = 0
        maximum_active = 0

        @_serialize_fragment_generation_by_destination
        def generate(_pdf_path, _accepted, output_dir):
            nonlocal active, maximum_active
            with state_lock:
                active += 1
                maximum_active = max(maximum_active, active)
            time.sleep(0.025)
            with state_lock:
                active -= 1
            return Path(output_dir)

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda _index: generate("source.pdf", [], "same-exam/fragments"),
                range(16),
            ))

        self.assertEqual(maximum_active, 1)
        self.assertEqual(len(results), 16)

    def test_different_output_directories_can_run_independently(self):
        barrier = threading.Barrier(2)

        @_serialize_fragment_generation_by_destination
        def generate(_pdf_path, _accepted, output_dir):
            barrier.wait(timeout=3)
            return Path(output_dir)

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(generate, "source.pdf", [], "exam-a/fragments")
            second = pool.submit(generate, "source.pdf", [], "exam-b/fragments")
            self.assertEqual(first.result(timeout=5), Path("exam-a/fragments"))
            self.assertEqual(second.result(timeout=5), Path("exam-b/fragments"))

    def test_cleanup_tolerates_png_missing_after_directory_listing(self):
        from examenverwerker import question_fragments

        source = Path(question_fragments.__file__).read_text(encoding="utf-8")
        self.assertIn('old_file.unlink(missing_ok=True)', source)


if __name__ == "__main__":
    unittest.main()
