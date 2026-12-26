import contextlib
import importlib.machinery
import io
import json
import pathlib
import types
import unittest
from unittest.mock import patch

YT = importlib.machinery.SourceFileLoader('yt', str(pathlib.Path(__file__).resolve().parents[1] / 'yt')).load_module()

class RelationshipTests(unittest.TestCase):
    def run_command(self, responses):
        output = io.StringIO()
        with patch.object(YT, 'api_request', side_effect=responses) as request, contextlib.redirect_stdout(output):
            YT.cmd_relationships(types.SimpleNamespace(issue='OPE-3'), 'http://localhost', 'test')
        return json.loads(output.getvalue()), request

    def test_parent_subtasks_and_unrelated_link(self):
        links = [{'id': 'p', 'direction': 'INWARD', 'linkType': {'name': 'Subtask'}},
                 {'id': 'c', 'direction': 'OUTWARD', 'linkType': {'name': 'Subtask'}},
                 {'id': 'x', 'direction': 'OUTWARD', 'linkType': {'name': 'Depend'}}]
        parent = {'idReadable': 'OPE-1', 'summary': 'Parent', 'customFields': [{'name': 'Stage', 'value': {'name': 'Blocked'}}]}
        child = {'idReadable': 'OPE-2', 'summary': 'Child', 'customFields': [{'name': 'Assignee', 'value': {'login': 'eng-dev'}}]}
        result, request = self.run_command([links, [parent], [child]])
        self.assertEqual(result['parent'][0]['state'], {'name': 'Blocked'})
        self.assertEqual(result['subtasks'][0]['assignee'], {'login': 'eng-dev'})
        self.assertEqual(request.call_count, 3)

    def test_empty_relationships(self):
        result, _ = self.run_command([[]])
        self.assertEqual(result, {'parent': [], 'subtasks': []})

    def test_pagination(self):
        links = [{'id': 'c', 'direction': 'OUTWARD', 'linkType': {'name': 'Subtask'}}]
        result, request = self.run_command([links, [{'idReadable': str(i)} for i in range(100)], []])
        self.assertEqual(len(result['subtasks']), 100)
        self.assertEqual(request.call_args.kwargs['params']['$skip'], '100')

    def test_auth_failure_propagates_without_success_output(self):
        out = io.StringIO()
        with patch.object(YT, 'api_request', side_effect=SystemExit('YouTrack API error (401 Unauthorized)')), contextlib.redirect_stdout(out):
            with self.assertRaisesRegex(SystemExit, '401'):
                YT.cmd_relationships(types.SimpleNamespace(issue='OPE-3'), 'http://localhost', 'test')
        self.assertEqual(out.getvalue(), '')

if __name__ == '__main__':
    unittest.main()
