"""Exercise poller routing with in-memory shell stubs, never real yt/OpenClaw/locks."""
import os
from pathlib import Path
import subprocess
import unittest

POLLER = Path(__file__).resolve().parents[1] / 'yt-poll'

class UATPollerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = POLLER.read_text()
        lock = 'exec 9>"$LOCKFILE"\nif ! flock -n 9; then'
        if source.count(lock) != 1 or source.count('exec openclaw agent') != 1:
            raise AssertionError('poller structure changed; inspect stubs before testing')
        # Stub only locking and actual process execution; use the repository's query/prompt logic.
        cls.source = source.replace(lock, 'if [[ "${MOCK_BUSY:-0}" == 1 ]]; then').replace('exec openclaw agent', 'openclaw agent')
        cls.stubs = r'''
yt() {
    [[ "$1" == --agent && "$3" == list && "$4" == --query ]] || return 91
    printf 'QUERY:%s\n' "$5" >&2
    if [[ "$2" == "$CASE_OWNER" && "$5" == *"{$CASE_STAGE}"* ]]; then
        printf '[{"idReadable":"TEST-1"}]'
    else
        printf '[]'
    fi
}
openclaw() {
    [[ "$1" == agent && "$2" == --agent && "$4" == --message ]] || return 92
    printf 'WAKE:%s\nPROMPT:%s\n' "$3" "$5"
}
'''
    def run_case(self, agent, owner, stage, busy=False):
        env = os.environ.copy()
        env.update(CASE_OWNER=owner, CASE_STAGE=stage, MOCK_BUSY='1' if busy else '0')
        return subprocess.run(['bash', '-c', self.stubs + '\n' + self.source, 'poller', agent],
                              env=env, text=True, capture_output=True)
    def test_reviewer_actionable_stages_only(self):
        for stage in ('Ready for Review', 'In Review'):
            with self.subTest(stage=stage):
                p=self.run_case('eng-reviewer','eng-reviewer',stage)
                self.assertEqual(p.returncode,0,p.stderr)
                self.assertIn('WAKE:eng-reviewer',p.stdout)
                self.assertIn('Ready for UAT and assign bmccane',p.stdout)
                self.assertIn('Only Brian moves it to Ready for Deploy',p.stdout)
        for stage in ('Ready for UAT','Ready for Deploy','Blocked','To Do','Done'):
            with self.subTest(stage=stage):
                p=self.run_case('eng-reviewer','eng-reviewer',stage)
                self.assertEqual(p.returncode,0,p.stderr); self.assertIn('IDLE',p.stdout); self.assertNotIn('WAKE:',p.stdout)
    def test_assignee_is_required_and_human_not_auto_promoted(self):
        for stage in ('Ready for Review','In Review','Ready for UAT','Ready for Deploy'):
            p=self.run_case('eng-reviewer','bmccane',stage)
            self.assertEqual(p.returncode,0,p.stderr); self.assertNotIn('WAKE:',p.stdout)
    def test_pm_and_developer_queues_preserved(self):
        for agent,yes,no in [('eng-dev','To Do','Ready for Review'),('eng-pm','In Review','Ready for UAT')]:
            with self.subTest(agent=agent):
                self.assertIn('WAKE:'+agent,self.run_case(agent,agent,yes).stdout)
                self.assertNotIn('WAKE:',self.run_case(agent,agent,no).stdout)
    def test_no_direct_stage_or_assignment_operations(self):
        self.assertNotIn('yt --agent "$AGENT" state', self.source)
        self.assertNotIn('yt --agent "$AGENT" assign', self.source)
        self.assertNotIn('sessions_send', self.source.split('case "$AGENT"',1)[0])
    def test_busy_run_skips_wake(self):
        p=self.run_case('eng-reviewer','eng-reviewer','In Review',busy=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('SKIP (previous run still active)',p.stdout)
        self.assertNotIn('WAKE:',p.stdout)

if __name__ == '__main__':
    unittest.main()
