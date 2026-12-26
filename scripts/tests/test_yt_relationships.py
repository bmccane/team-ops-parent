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

    def test_link_and_view_combined(self):
        links = [
            {'id': 'out', 'direction': 'OUTWARD', 'linkType': {'name': 'Subtask', 'sourceToTarget': 'parent for'}},
            {'id': 'in', 'direction': 'INWARD', 'linkType': {'name': 'Subtask', 'sourceToTarget': 'parent for'}},
        ]
        relationships = {'OPE-1': {'out': [], 'in': []}, 'OPE-2': {'out': [], 'in': []}}
        def api(base, token, method, path, params=None, payload=None):
            if path.endswith('/links'):
                return links
            if method == 'GET' and path == 'issues/OPE-2':
                return {'id': '2-3', 'idReadable': 'OPE-2'}
            if method == 'POST' and path == 'issues/OPE-1/links/out/issues':
                self.assertEqual(payload, {'id': '2-3'})
                relationships['OPE-1']['out'].append({'idReadable': 'OPE-2'})
                relationships['OPE-2']['in'].append({'idReadable': 'OPE-1'})
                return {}
            for issue in relationships:
                for direction in ('out', 'in'):
                    if path == f'issues/{issue}/links/{direction}/issues':
                        return relationships[issue][direction]
            self.fail(f'unexpected request: {method} {path}')
        with patch.object(YT, 'api_request', side_effect=api), contextlib.redirect_stdout(io.StringIO()) as output:
            YT.cmd_link_subtask(types.SimpleNamespace(parent='OPE-1', child='OPE-2'), 'local', 'test')
            output.seek(0); output.truncate()
            YT.cmd_relationships(types.SimpleNamespace(issue='OPE-1'), 'local', 'test')
            self.assertEqual(json.loads(output.getvalue())['subtasks'][0]['idReadable'], 'OPE-2')
            output.seek(0); output.truncate()
            YT.cmd_relationships(types.SimpleNamespace(issue='OPE-2'), 'local', 'test')
            self.assertEqual(json.loads(output.getvalue())['parent'][0]['idReadable'], 'OPE-1')

if __name__ == '__main__':
    unittest.main()
