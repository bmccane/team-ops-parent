import contextlib
import importlib.machinery
import io
import json
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'yt'
yt = importlib.machinery.SourceFileLoader('yt_tags', str(SCRIPT)).load_module()

class TagServer:
    def __init__(self, current=None, catalog=None):
        self.tags = dict(current if current is not None else {'1':'one','2':'two'})
        self.catalog = dict(catalog if catalog is not None else {'1':'one','2':'two','3':'three'})
        self.calls = []
        self.fail = None
        self.concurrent = None
        self.reads = 0
    def __call__(self, base, token, method, path, params=None, payload=None):
        self.calls.append((method,path,payload))
        if self.fail and self.fail(method,path): raise SystemExit('403 simulated')
        if method == 'GET' and path == 'issues/ABC-1': return {'idReadable':'ABC-1'}
        if method == 'GET' and path == 'tags': return [{'id':k,'name':v} for k,v in self.catalog.items()]
        if method == 'GET' and path == 'issues/ABC-1/tags':
            self.reads += 1
            if self.reads == 2 and self.concurrent: self.concurrent(self.tags)
            return [{'id':k,'name':v} for k,v in self.tags.items()]
        if method == 'POST' and path == 'issues/ABC-1/tags':
            self.tags[payload['id']] = self.catalog[payload['id']]; return {}
        if method == 'DELETE' and path.startswith('issues/ABC-1/tags/'):
            self.tags.pop(path.rsplit('/',1)[1],None); return None
        raise AssertionError((method,path))

class TestTags(unittest.TestCase):
    def run_tags(self, server, action, tag=None, clear=False, confirm=False, error=False):
        args=types.SimpleNamespace(issue='ABC-1',tag_action=action,tag=tag,clear=clear,confirm_non_atomic=confirm)
        out, err=io.StringIO(),io.StringIO()
        with patch.object(yt,'api_request',side_effect=server), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if error:
                with self.assertRaises(SystemExit): yt.cmd_tags(args,'local','dummy')
            else: yt.cmd_tags(args,'local','dummy')
        return (json.loads(out.getvalue()) if out.getvalue() else None,err.getvalue())

    def test_list_and_invalid_issue(self):
        server=TagServer(); result,_=self.run_tags(server,'list')
        self.assertEqual(result['visible_tags'],server.tags)
        server=TagServer(); server.fail=lambda m,p: p=='issues/ABC-1'
        self.run_tags(server,'list',error=True)
        self.assertEqual(len(server.calls),1)

    def test_add_remove_preserve_other_tags_and_exact_paths(self):
        s=TagServer(); self.run_tags(s,'add','three')
        self.assertEqual(s.tags,{'1':'one','2':'two','3':'three'})
        self.assertIn(('POST','issues/ABC-1/tags',{'id':'3'}),s.calls)
        self.run_tags(s,'remove','one'); self.assertEqual(s.tags,{'2':'two','3':'three'})
        self.assertIn(('DELETE','issues/ABC-1/tags/1',None),s.calls)

    def test_duplicate_add_and_absent_remove_are_noops(self):
        s=TagServer(); self.run_tags(s,'add','one'); self.run_tags(s,'remove','three')
        self.assertFalse(any(c[0] in ('POST','DELETE') for c in s.calls))

    def test_replace_plan_add_first_and_clear(self):
        s=TagServer(); _,err=self.run_tags(s,'replace',['three'],confirm=True)
        writes=[c for c in s.calls if c[0] in ('POST','DELETE')]
        self.assertEqual([c[0] for c in writes],['POST','DELETE','DELETE'])
        self.assertIn('non-atomic',err); self.assertIn('Observed plan',err)
        self.assertEqual(s.tags,{'3':'three'})
        self.run_tags(s,'replace',[],clear=True,confirm=True); self.assertEqual(s.tags,{})

    def test_confirmation_bad_clear_ambiguous_unavailable(self):
        for action, tags, clear, confirm, catalog in [('replace',['three'],False,False,None),('replace',[],False,True,None),('replace',['three'],True,True,None),('add','missing',False,False,None),('add','one',False,False,{'1':'one','5':'one'}),('add','',False,False,None)]:
            with self.subTest(action=action,tags=tags,catalog=catalog):
                s=TagServer(catalog=catalog); self.run_tags(s,action,tags,clear,confirm,error=True)
                self.assertFalse(any(c[0] in ('POST','DELETE') for c in s.calls))

    def test_add_failure_stops_before_removal(self):
        s=TagServer(); s.fail=lambda m,p: m=='POST'
        result,_=self.run_tags(s,'replace',['three'],confirm=True,error=True)
        self.assertEqual(result['failed']['action'],'add'); self.assertEqual(result['completed'],[])
        self.assertFalse(any(c[0]=='DELETE' for c in s.calls)); self.assertEqual(s.tags,{'1':'one','2':'two'})

    def test_remove_failure_reports_partial_and_stops(self):
        s=TagServer(); s.fail=lambda m,p: m=='DELETE' and p.endswith('/1')
        result,_=self.run_tags(s,'replace',['three'],confirm=True,error=True)
        self.assertEqual(result['completed'][0]['action'],'add'); self.assertEqual(result['failed']['id'],'1')
        self.assertFalse(any(c[1].endswith('/2') for c in s.calls)); self.assertEqual(result['observed_visible_tags'],s.tags)

    def test_concurrent_changes_report_mismatch_and_do_not_remove_new_tag(self):
        s=TagServer(); s.concurrent=lambda tags: tags.update({'4':'concurrent'})
        result,_=self.run_tags(s,'replace',['three'],confirm=True,error=True)
        self.assertEqual(result['observed_visible_tags'],{'3':'three','4':'concurrent'})
        self.assertFalse(any(c[0]=='DELETE' and c[1].endswith('/4') for c in s.calls))
        s=TagServer(); s.concurrent=lambda tags: tags.pop('3',None)
        result,_=self.run_tags(s,'add','three',error=True); self.assertNotIn('3',result['observed_visible_tags'])

    def test_final_read_failure_reports_uncertainty(self):
        s=TagServer(); original=s.__call__
        def api(base,token,method,path,params=None,payload=None):
            if method=='GET' and path=='issues/ABC-1/tags' and s.reads: raise SystemExit('403 simulated')
            return original(base,token,method,path,params,payload)
        args=types.SimpleNamespace(issue='ABC-1',tag_action='add',tag='three',clear=False,confirm_non_atomic=False)
        out=io.StringIO()
        with patch.object(yt,'api_request',side_effect=api),contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit): yt.cmd_tags(args,'local','dummy')
        result=json.loads(out.getvalue()); self.assertIsNone(result['observed_visible_tags']); self.assertIn('403',result['observation_error'])

    def test_filtered_visibility_never_claims_complete_set(self):
        s=TagServer(current={'1':'one'})
        result,_=self.run_tags(s,'replace',[],clear=True,confirm=True)
        self.assertIn('permission-filtered',result['visibility'])
        self.assertEqual(result['observed_visible_tags'],{})
        self.assertEqual([c for c in s.calls if c[0]=='DELETE'], [('DELETE','issues/ABC-1/tags/1',None)])

    def test_pagination_reads_every_page(self):
        first=[{'id':str(i),'name':str(i)} for i in range(42)]
        with patch.object(yt,'api_request',side_effect=[first,[{'id':'last','name':'last'}]]) as api:
            tags=yt.tag_pages('local','dummy','tags')
        self.assertEqual(len(tags),43)
        self.assertEqual(api.call_args.kwargs['params']['$skip'],'42')

    def test_cli_missing_and_invalid_arguments(self):
        for args in (['tags','BAD','list'],['tags','ABC-1','add'],['tags','ABC-1']):
            p=subprocess.run([sys.executable,str(SCRIPT),'--agent','eng-dev',*args],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)

if __name__ == '__main__': unittest.main()
