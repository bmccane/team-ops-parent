import contextlib
import importlib.machinery
import io
import json
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import call, patch

SCRIPT = Path(__file__).resolve().parents[1] / 'yt'
yt = importlib.machinery.SourceFileLoader('yt_subtasks', str(SCRIPT)).load_module()
LINKS = [{'id': 'link-out', 'direction': 'OUTWARD', 'linkType': {'name': 'Subtask', 'sourceToTarget': 'parent for'}},
         {'id': 'link-in', 'direction': 'INWARD', 'linkType': {'name': 'Subtask', 'sourceToTarget': 'parent for'}}]

class SubtaskTests(unittest.TestCase):
    def test_direction_endpoint_and_payload(self):
        with patch.object(yt, 'api_request', side_effect=[LINKS, {'id':'2-3','idReadable':'OPE-2'}, {}]) as api, contextlib.redirect_stdout(io.StringIO()):
            yt.cmd_link_subtask(types.SimpleNamespace(parent='OPE-1', child='OPE-2'), 'local', 'fake')
        self.assertEqual(api.call_args_list[0], call('local','fake','GET','issues/OPE-1/links',params={'fields':'id,direction,linkType(name,sourceToTarget)'}))
        self.assertEqual(api.call_args_list[-1], call('local','fake','POST','issues/OPE-1/links/link-out/issues',payload={'id':'2-3'}))

    def test_create_then_link(self):
        args=types.SimpleNamespace(parent='OPE-1', project='OPE',summary='child',description='',state='To Do',assignee=None)
        with patch.object(yt,'api_request',side_effect=[LINKS, {'id':'2-7','idReadable':'OPE-7','summary':'child'}, {}]) as api, contextlib.redirect_stdout(io.StringIO()):
            yt.cmd_create(args,'local','fake')
        self.assertEqual(api.call_args_list[-1],call('local','fake','POST','issues/OPE-1/links/link-out/issues',payload={'id':'2-7'}))

    def test_partial_create_failure_reports_id_without_retry(self):
        args=types.SimpleNamespace(parent='OPE-1',project='OPE',summary='child',description='',state='To Do',assignee=None)
        with patch.object(yt,'api_request',side_effect=[LINKS,{'id':'2-7','idReadable':'OPE-7'},SystemExit('403')]) as api:
            with self.assertRaisesRegex(SystemExit,'OPE-7 was created.*Inspect'):
                yt.cmd_create(args,'local','fake')
        self.assertEqual(api.call_count,3)

    def test_metadata_and_permission_errors(self):
        args=types.SimpleNamespace(parent='OPE-1',child='OPE-2')
        for responses in ([[]], [SystemExit('401 Unauthorized')], [LINKS,SystemExit('404 Not Found')], [LINKS,{'id':'2-3','idReadable':'OPE-2'},SystemExit('403 Forbidden')]):
            with self.subTest(responses=responses), patch.object(yt,'api_request',side_effect=responses):
                with self.assertRaises(SystemExit): yt.cmd_link_subtask(args,'local','fake')

    def test_same_issue_rejected_before_api(self):
        with patch.object(yt,'api_request') as api:
            with self.assertRaises(SystemExit): yt.cmd_link_subtask(types.SimpleNamespace(parent='OPE-1',child='ope-1'),'local','fake')
            api.assert_not_called()

    def test_plain_create_preserves_existing_payload_and_output(self):
        args=types.SimpleNamespace(parent=None,project='OPE',summary='ordinary',description='',state='To Do',assignee=None)
        with patch.object(yt,'api_request',return_value={'idReadable':'OPE-8','summary':'ordinary'}) as api, contextlib.redirect_stdout(io.StringIO()) as out:
            yt.cmd_create(args,'local','fake')
        self.assertEqual(api.call_count, 1)
        self.assertEqual(api.call_args.kwargs['params'], {'fields':'idReadable,summary'})
        self.assertIn('OPE-8',out.getvalue())

    def test_parent_denied_prevents_creation(self):
        args=types.SimpleNamespace(parent='OPE-1',project='OPE',summary='x',description='',state='To Do',assignee=None)
        with patch.object(yt,'api_request',side_effect=SystemExit('403 Forbidden')) as api:
            with self.assertRaises(SystemExit): yt.cmd_create(args,'local','fake')
        self.assertEqual(api.call_count,1)

    def test_timeout_in_real_transport_after_create_reports_issue(self):
        class Response:
            def __init__(self, data): self.data = data
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps(self.data).encode()
        responses = [Response(LINKS), Response({'id':'2-7','idReadable':'OPE-7'}), TimeoutError('simulated timeout')]
        args=types.SimpleNamespace(parent='OPE-1',project='OPE',summary='x',description='',state='To Do',assignee=None)
        with patch.object(yt.urllib.request, 'urlopen', side_effect=responses) as transport:
            with self.assertRaisesRegex(SystemExit, 'OPE-7 was created.*outcome is unknown.*do not recreate'):
                yt.cmd_create(args, 'http://localhost', 'fake')
        self.assertEqual(transport.call_count, 3)

    def test_malformed_link_response_reports_created_issue(self):
        class Response:
            def __init__(self, data): self.data = data
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return self.data
        responses = [Response(json.dumps(LINKS).encode()),
                     Response(b'{"id":"2-7","idReadable":"OPE-7"}'),
                     Response(b'not json')]
        args=types.SimpleNamespace(parent='OPE-1',project='OPE',summary='x',description='',state='To Do',assignee=None)
        with patch.object(yt.urllib.request, 'urlopen', side_effect=responses):
            with self.assertRaisesRegex(SystemExit, 'OPE-7 was created.*do not recreate'):
                yt.cmd_create(args, 'http://localhost', 'fake')

    def test_stateful_transport_parent_and_child_semantics(self):
        class Response:
            def __init__(self, data): self.data = data
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps(self.data).encode()
        relationships = {'OPE-1': {'parent': [], 'subtasks': []},
                         'OPE-2': {'parent': [], 'subtasks': []}}
        def server(req, timeout):
            path = yt.urllib.parse.urlparse(req.full_url).path
            if req.method == 'GET' and path == '/api/issues/OPE-1/links': return Response(LINKS)
            if req.method == 'GET' and path == '/api/issues/OPE-2': return Response({'id':'2-3','idReadable':'OPE-2'})
            if req.method == 'POST' and path == '/api/issues/OPE-1/links/link-out/issues':
                self.assertEqual(json.loads(req.data), {'id':'2-3'})
                relationships['OPE-1']['subtasks'].append('OPE-2')
                relationships['OPE-2']['parent'].append('OPE-1')
                return Response({})
            self.fail(f'unexpected {req.method} {path}')
        with patch.object(yt.urllib.request, 'urlopen', side_effect=server), contextlib.redirect_stdout(io.StringIO()):
            yt.cmd_link_subtask(types.SimpleNamespace(parent='OPE-1', child='OPE-2'), 'http://localhost', 'fake')
        self.assertEqual(relationships['OPE-1'], {'parent': [], 'subtasks': ['OPE-2']})
        self.assertEqual(relationships['OPE-2'], {'parent': ['OPE-1'], 'subtasks': []})

    def test_cli_rejects_invalid_or_missing_arguments(self):
        for args in (['link-subtask','--parent','OPE-1'], ['link-subtask','--parent','../x','--child','OPE-2'], ['create','--project','OPE','--summary','x','--parent',''], ['link-subtask','--parent','OPE-0','--child','OPE-2']):
            with self.subTest(args=args):
                result=subprocess.run([sys.executable,str(SCRIPT),'--agent','eng-dev',*args],capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0)
                self.assertIn('error:',result.stderr)

if __name__ == '__main__': unittest.main()
