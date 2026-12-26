import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class WorktreeIsolationTest(unittest.TestCase):
    def test_separate_checked_out_scripts(self):
        with tempfile.TemporaryDirectory(prefix='ope5-worktree-test-') as tmp:
            root = Path(tmp)
            repo, first, second = root / 'repo', root / 'first', root / 'second'
            repo.mkdir()
            def git(*args):
                return subprocess.run(['git', '-C', str(repo), *args], check=True,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout
            git('init')
            git('config', 'user.name', 'Test')
            git('config', 'user.email', 'test@example.invalid')
            (repo / 'scripts').mkdir()
            script = repo / 'scripts' / 'yt'
            script.write_text('#!/bin/sh\nprintf "base\\n"\n')
            script.chmod(0o755)
            git('add', 'scripts/yt')
            git('commit', '-m', 'fixture')
            git('worktree', 'add', '-b', 'first', str(first), 'HEAD')
            git('worktree', 'add', '-b', 'second', str(second), 'HEAD')
            (first / 'scripts' / 'yt').write_text('#!/bin/sh\nprintf "first\\n"\n')
            (second / 'scripts' / 'yt').write_text('#!/bin/sh\nprintf "second\\n"\n')
            def run(where):
                return subprocess.check_output([str(where / 'scripts' / 'yt')], text=True).strip()
            self.assertEqual((run(first), run(second), run(repo)), ('first', 'second', 'base'))
            self.assertIn('scripts/yt', subprocess.check_output(['git', '-C', str(first), 'status', '--short'], text=True))
            self.assertIn('scripts/yt', subprocess.check_output(['git', '-C', str(second), 'status', '--short'], text=True))
            self.assertEqual(git('status', '--short'), '')


if __name__ == '__main__':
    unittest.main()
