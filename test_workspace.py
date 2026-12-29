import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from workspace import Project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.file = self.root / 'demo.py'
        self.file.write_bytes(b'a\r\n')
        self.project = Project(self.root)

    def review(self):
        change = self.project.review('demo.py', 'a\r\n', 'b\n')
        self.assertIn('+b', change['diff'])
        return change['token']

    def test_review_apply_undo(self):
        token = self.review()
        self.assertEqual(self.file.read_bytes(), b'a\r\n')
        with self.assertRaises(ValueError):
            self.project.apply('bad-token')
        self.project.apply(token)
        self.assertEqual(self.file.read_bytes(), b'b\r\n')
        with self.assertRaises(ValueError):
            self.project.apply(token)
        self.project.undo('demo.py')
        self.assertEqual(self.file.read_bytes(), b'a\r\n')

    def test_new_file(self):
        token = self.project.review('new.py', None, 'hello')['token']
        self.project.apply(token)
        self.assertTrue((self.root/'new.py').exists())
        self.project.undo('new.py')
        self.assertFalse((self.root/'new.py').exists())

    def test_stale_review(self):
        token = self.review()
        self.file.write_bytes(b'outside change')
        with self.assertRaises(ValueError):
            self.project.apply(token)
        self.assertEqual(self.file.read_bytes(), b'outside change')

    def test_stale_undo(self):
        self.project.apply(self.review())
        self.file.write_bytes(b'outside change')
        with self.assertRaises(ValueError):
            self.project.undo('demo.py')
        self.assertEqual(self.file.read_bytes(), b'outside change')

    def test_restricted_paths(self):
        for path in ('../x.py', '/x.py', 'C:/demo.py', '.git/config.py', '.env',
                     'x.key', 'credentials.json', 'missing/x.py', 'x.py:more.py'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.project.inspect(path)

    def test_link(self):
        try:
            (self.root/'link.py').symlink_to(self.file)
        except OSError:
            self.skipTest('Symlinks unavailable')
        with self.assertRaises(ValueError):
            self.project.inspect('link.py')

    @unittest.skipUnless(shutil.which('git'), 'Requires Git')
    def test_git_comparison(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        subprocess.run(['git', 'add', 'demo.py'], cwd=self.root, check=True)
        self.file.write_bytes(b'changed\n')
        self.assertIn('+changed', self.project.inspect('demo.py')['indexDiff'])
