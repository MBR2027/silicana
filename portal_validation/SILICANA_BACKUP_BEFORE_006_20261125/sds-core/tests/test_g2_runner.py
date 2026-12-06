"""G2 runner tests: stub tools are never presented as real RTL executions."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from runner_g2 import execute_test_run, make_pr_scorecard, RunnerError, sha256_file, tool_inventory
from engineering import sha256_hex

SRC=Path(__file__).resolve().parents[1]/'fixtures'/'g2_dma_controller'
H='a'*64

def setup(tmp,variant='dma_controller.v'):
    p=Path(tmp)
    for name in (variant,'tb_dma.v'):
        (p/name).write_bytes((SRC/name).read_bytes())
    pkg={'format':'silicana-sds-work-package-definition-v0.1',
         'source':{'revision':5,'engineering_digest':H,'scope_fingerprint':H},
         'package_digest':H,'governance':{'state':'SPECIFICATION_ELIGIBLE'}}
    pkg['package_digest']=sha256_hex({k:v for k,v in pkg.items() if k!='package_digest'})
    m={'execution_class':'NON_DISPATCHING_RESEARCH_TEST','governor_test_ack':True,
       'rtl':variant,'testbench':'tb_dma.v','rtl_sha256':sha256_file(p/variant),
       'testbench_sha256':sha256_file(p/'tb_dma.v'),'sds_revision':5,
       'sds_engineering_digest':H,'scope_fingerprint':H,'stage_contract_digest':H,
       'work_package_digest':pkg['package_digest']}
    return m,pkg

class TestG2(unittest.TestCase):
    def test_unavailable_tools_never_pass(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d)
            with patch('runner_g2.shutil.which',return_value=None):
                r=execute_test_run(d,m,work_package=p)
            self.assertFalse(r['technical_checks_passed'])
            self.assertEqual([x['status'] for x in r['steps']],['UNAVAILABLE','SKIPPED','UNAVAILABLE'])
            self.assertFalse(make_pr_scorecard(r)['merge_eligible'])
    def test_package_content_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d);p['governance']['state']='BLOCKED'
            with self.assertRaisesRegex(RunnerError,'content digest invalid'):execute_test_run(d,m,work_package=p)
    def test_hash_mutation_fails(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d);(Path(d)/m['rtl']).write_text('tampered')
            with self.assertRaisesRegex(RunnerError,'hash mismatch'):execute_test_run(d,m,work_package=p)
    def test_work_package_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d);m['sds_revision']=6
            with self.assertRaisesRegex(RunnerError,'pin mismatch'):execute_test_run(d,m,work_package=p)
    def test_blocked_package_not_executed(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d);p['governance']['state']='BLOCKED'
            p['package_digest']=sha256_hex({k:v for k,v in p.items() if k!='package_digest'})
            m['work_package_digest']=p['package_digest']
            with self.assertRaisesRegex(RunnerError,'not eligible'):execute_test_run(d,m,work_package=p)
    def test_no_ack(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d);m['governor_test_ack']=False
            with self.assertRaisesRegex(RunnerError,'acknowledgment'):execute_test_run(d,m,work_package=p)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d)
            with patch('runner_g2.shutil.which',return_value=None):
                execute_test_run(d,m,work_package=p)
                with self.assertRaisesRegex(RunnerError,'overwrite'):execute_test_run(d,m,work_package=p)
    def test_stubbed_results_never_qualified(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d)
            exe=Path(d)/'stub'; exe.write_text('#!/bin/sh\nexit 0\n');exe.chmod(0o700)
            with patch('runner_g2.shutil.which',return_value=None):
                r=execute_test_run(d,m,work_package=p,
                    permitted_tool_paths={'iverilog':str(exe),'vvp':str(exe),'yosys':str(exe)})
            self.assertFalse(r['technical_checks_passed'])
            self.assertEqual(r['execution_class'],'TEST_STUB')
            self.assertFalse(make_pr_scorecard(r)['merge_eligible'])
    def test_bad_variant_distinct_pin(self):
        with tempfile.TemporaryDirectory() as d:
            m,p=setup(d,'dma_controller_bad.v')
            self.assertNotEqual(m['rtl_sha256'],hashlib.sha256((SRC/'dma_controller.v').read_bytes()).hexdigest())
    def test_tool_inventory_shape(self):
        self.assertIn('iverilog',tool_inventory())
        self.assertIn('yosys',tool_inventory())

if __name__ == '__main__': unittest.main()
