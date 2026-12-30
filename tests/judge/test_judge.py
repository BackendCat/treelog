"""Run python3 tests/judge/test_judge.py with Go on PATH. All inputs are made up."""
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path


class Judge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.work = Path(folder.name)
        cls.judge = cls.work / "judge"
        subprocess.run(["go", "build", "-o", cls.judge, "."], cwd=Path(__file__).parent, check=True)
        (cls.work / "lookup").write_bytes(b"0\nrecord\n\nold\n")

    def setUp(self):
        (self.work / "latest").write_bytes(b"test log\nyYdAfwAAAAB\n")
        self.generate = [self.judge, "cases", self.work, "1", "1"]

    def check_answer(self, question, answer, accepted):
        questions, answers = self.work / "questions", self.work / "answers"
        questions.write_text(question + "\n")
        answers.write_text(answer + "\n")

        done = subprocess.run([self.judge, "check", questions, answers], capture_output=True)

        self.assertEqual(done.returncode, 0 if accepted else 1, done)

    def test_exact_tree_heads(self):
        cases = subprocess.check_output(self.generate, text=True).splitlines()
        root = hashlib.sha256(b"").hexdigest()
        for size in (0, 1 << 63, (1 << 64) - 1):
            with self.subTest(size=size):
                body = f"go.sum database tree\n{size}\n47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=\n\n"
                case, = (line for line in cases if line.startswith("head ") and
                         bytes.fromhex(line.split()[-1]).startswith(body.encode()))

                self.check_answer(case, f"{size} {root}", True)
                self.check_answer(case, "no", False)
                self.check_answer(case, f"{1 << 63} garbage", False)
                self.check_answer(case, f"{size} {'0' * 64}", False)

    def test_duplicate_signature(self):
        cases = subprocess.check_output(self.generate, text=True).splitlines()
        body = b"twice\n"
        case, = (line for line in cases if line.startswith("note ") and
                 bytes.fromhex(line.split()[-1]).startswith(body))
        prefix, encoded = case.rsplit(" ", 1)
        first = bytes.fromhex(encoded).splitlines(keepends=True)[2]
        repeated = prefix + " " + (body + b"\n" + first + first).hex()

        self.check_answer(case, "no", True)
        self.check_answer(repeated, body.hex(), True)
        self.check_answer(repeated, "no", False)


if __name__ == "__main__":
    unittest.main()
