import os
from datetime import datetime
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest

MAKEFILE = Path(__file__).resolve().parents[2] / 'Makefile'


def fixture_runner():
    runner = os.environ.get('OPE15_TEST_RUNNER', '')
    if runner not in ('eng-dev', 'eng-reviewer', 'eng-pm', 'human'):
        raise RuntimeError('Set OPE15_TEST_RUNNER to your actual role: eng-dev, eng-reviewer, eng-pm, or human')
    return runner


def manifest_entry(path, when, runner):
    return f'{path} | {when.isoformat()} | {runner} | OPE-15 isolated test fixtures\n'


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.runner = fixture_runner()
        self.root = Path(tempfile.mkdtemp(prefix='ope15-install-'))
        self.preserved = self.root / 'preserved'
        self.preserved.mkdir()
        self.counter = 0
        self.repo = self.root / 'source with spaces'
        self.repo.mkdir()
        (self.repo / 'scripts').mkdir()
        shutil.copyfile(MAKEFILE, self.repo / 'Makefile')
        self.source = self.repo / 'scripts' / 'yt'
        self.source.write_text('#!/bin/sh\necho fixture\n')
        self.source.chmod(0o755)
        (self.repo / '.gitignore').write_text('ignored\n')
        self.git('init', '-q')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('add', 'Makefile', 'scripts/yt', '.gitignore')
        self.git('commit', '-qm', 'fixture')
        self.home = self.root / 'home with spaces'
        self.home.mkdir()
        self.dest = self.home / '.local/bin/yt'
    def tearDown(self):
        now = datetime.now().astimezone()
        trash = Path('/home/pi/.openclaw/workspace/.trash')
        day = trash / now.strftime('%Y-%m-%d')
        day.mkdir(parents=True, exist_ok=True)
        target = day / self.root.name
        shutil.move(str(self.root), str(target))
        with (trash / 'manifest.log').open('a') as manifest:
            manifest.write(manifest_entry(self.root, now, self.runner))
    def keep(self, path, move=False):
        self.counter += 1
        dest = self.preserved / str(self.counter)
        (shutil.move if move else shutil.copy2)(str(path), str(dest))
    def git(self,*args):
        return subprocess.run(['git','-C',str(self.repo),*args],check=True,capture_output=True,text=True)
    def run_make(self):
        env=os.environ.copy(); env['HOME']=str(self.home); env.pop('MAKEFILES',None)
        return subprocess.run(['make','-f',str(self.repo / 'Makefile'),'install'],cwd=self.root,env=env,capture_output=True,text=True)
    def setup_dest(self, age):
        self.dest.parent.mkdir(parents=True,exist_ok=True)
        if self.dest.exists(): self.keep(self.dest, move=True)
        self.dest.write_text('previous')
        src_ns=self.source.stat().st_mtime_ns
        os.utime(self.dest,ns=(src_ns+age,src_ns+age))
    def test_missing_and_permissions_and_other_cwd(self):
        p=self.run_make(); self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.dest.read_bytes(),self.source.read_bytes())
        self.assertEqual(stat.S_IMODE(self.dest.stat().st_mode),0o755)
        self.assertIn('Installed:',p.stdout)
    def test_timestamp_older_equal_newer(self):
        for age in (-2_000_000_000,0,2_000_000_000):
            with self.subTest(age=age):
                self.setup_dest(age); p=self.run_make(); self.assertEqual(p.returncode,0,p.stderr)
                self.assertEqual(self.dest.read_text(),self.source.read_text() if age<0 else 'previous')
                self.assertIn('Installed:' if age<0 else 'Skipped:',p.stdout)
    def test_staged_unstaged_and_untracked_refuse_without_writes(self):
        for mode in ('unstaged','staged','untracked'):
            with self.subTest(mode=mode):
                self.setup_dest(-2_000_000_000)
                if mode=='untracked': (self.repo/'untracked').write_text('fixture')
                else:
                    self.keep(self.source)
                    self.source.write_text('#!/bin/sh\necho changed\n')
                    if mode=='staged': self.git('add','scripts/yt')
                p=self.run_make(); self.assertNotEqual(p.returncode,0); self.assertIn('installation refused',p.stderr)
                self.assertEqual(self.dest.read_text(),'previous')
                if mode=='untracked': self.keep(self.repo/'untracked', move=True)
                else:
                    self.keep(self.source)
                    self.git('reset','-q','HEAD','--','scripts/yt')
                    self.git('checkout','--','scripts/yt')
    def test_ignored_only_is_allowed(self):
        (self.repo/'ignored').write_text('ignored fixture')
        p=self.run_make(); self.assertEqual(p.returncode,0,p.stderr); self.assertTrue(self.dest.exists())
    def test_dirty_checkout_does_not_create_destination_directory(self):
        (self.repo/'untracked').write_text('fixture')
        p=self.run_make(); self.assertNotEqual(p.returncode,0)
        self.assertFalse((self.home/'.local').exists())
    def test_symlink_destination_rejected(self):
        self.dest.parent.mkdir(parents=True); target=self.root/'external'; target.write_text('unique')
        self.dest.symlink_to(target)
        p=self.run_make(); self.assertNotEqual(p.returncode,0); self.assertEqual(target.read_text(),'unique')
    def test_destination_directory_error(self):
        (self.home/'.local').write_text('not a directory')
        p=self.run_make(); self.assertNotEqual(p.returncode,0); self.assertEqual((self.home/'.local').read_text(),'not a directory')


class RunnerAttributionTest(unittest.TestCase):
    def test_reviewer_attribution_format(self):
        when = datetime.fromisoformat('2026-12-29T12:00:00-06:00')
        self.assertIn(' | eng-reviewer | ', manifest_entry('/fixture', when, 'eng-reviewer'))

    def test_missing_or_invalid_runner_fails_before_fixtures(self):
        from unittest.mock import patch
        for value in ('', 'unknown', 'eng-reviewer\neng-dev'):
            with self.subTest(value=value), patch.dict(os.environ, {'OPE15_TEST_RUNNER': value}):
                with self.assertRaisesRegex(RuntimeError, 'actual role'): fixture_runner()

if __name__=='__main__': unittest.main()
