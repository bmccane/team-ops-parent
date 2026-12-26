from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile
import unittest


class WorktreeIsolationTest(unittest.TestCase):
    def test_two_repositories_parallel_changes(self):
        with tempfile.TemporaryDirectory(prefix='ope5-two-repos-') as tmp:
            root = Path(tmp)
            repos = [root / 'alpha', root / 'beta']
            worktrees = []
            for index, repo in enumerate(repos):
                repo.mkdir()
                def git(*args):
                    return subprocess.run(['git', '-C', str(repo), *args], check=True,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout
                git('init')
                git('config', 'user.name', 'Test')
                git('config', 'user.email', 'test@example.invalid')
                (repo / 'fixture').write_text(f'baseline-{index}')
                git('add', 'fixture')
                git('commit', '-m', 'fixture')
                pair = [root / f'agent-{index}-{agent}' for agent in ('one', 'two')]
                for agent, worktree in enumerate(pair):
                    git('worktree', 'add', '-b', f'branch-{agent}', str(worktree), 'HEAD')
                worktrees.append(pair)
            def change(item):
                index, agent, path = item
                (path / 'fixture').write_text(f'change-{index}-{agent}')
            items = [(i, j, wt) for i, pair in enumerate(worktrees) for j, wt in enumerate(pair)]
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(change, items))
            for index, agent, path in items:
                self.assertEqual((path / 'fixture').read_text(), f'change-{index}-{agent}')
            for index, repo in enumerate(repos):
                self.assertEqual((repo / 'fixture').read_text(), f'baseline-{index}')
                self.assertEqual(subprocess.check_output(['git', '-C', str(repo), 'status', '--short'], text=True), '')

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
