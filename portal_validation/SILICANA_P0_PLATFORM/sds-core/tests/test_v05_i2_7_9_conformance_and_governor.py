"""I2.7–I2.9: source fidelity boundary and governor-facing acceptance tests."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from engineering import engineering_digest
from source_conformance import evaluate_source_conformance,SourceConformanceError,verify_source_bundle
from integration_closure import audit_integration,evaluate_change_impact
from factory_readiness import evaluate_governor_interface


def read(name):return json.loads((ROOT/'fixtures'/name).read_text())
def excerpt_bytes():return (ROOT/'fixtures'/'earlgrey_verified_excerpt.json').read_bytes()
def conformance(s=None, e=None, content=None, expected=None):
    blob=excerpt_bytes() if content is None else content
    return evaluate_source_conformance(read('opentitan_unified_candidate.json') if s is None else s,
         read('earlgrey_verified_excerpt.json') if e is None else e,excerpt_bytes=blob,
         expected_excerpt_sha256=hashlib.sha256(excerpt_bytes()).hexdigest() if expected is None else expected)
def sample():return read('I24_SYNTHETIC_TWO_SCOPE_NOT_HARDWARE_EVIDENCE.json')
SCOPES={'A':['BLOCK:A','IP:1'],'B':['BLOCK:B','IP:2']}

class TestI27SourceConformance(unittest.TestCase):
    def test_01_local_excerpt_digest_checked_and_upstream_not_qualified(self):
        r=conformance()
        self.assertEqual(r['local_excerpt_sha256'],hashlib.sha256(excerpt_bytes()).hexdigest())
        self.assertFalse(r['fully_qualified'])
        self.assertIn('UPSTREAM_SOURCE_UNPINNED',{f['code'] for f in r['findings']})
        self.assertIn('PARTIAL_ENGINEERING_COVERAGE',{f['code'] for f in r['findings']})
    def test_02_full_claims_are_not_silently_approved(self):
        r=conformance()
        self.assertEqual(r['source_status'],'CURATED_PARTIAL_EXCERPT_NOT_UPSTREAM_QUALIFIED')
        self.assertTrue(r['matched_excerpt_claims'])
        self.assertFalse(r['fully_qualified'])
    def test_03_mutated_clock_detected(self):
        d=read('opentitan_unified_candidate.json');next(n for n in d['nodes'] if n['id']=='SRC_CLK:main')['data']['frequency_hz']+=1
        r=conformance(s=d)
        self.assertIn('SOURCE_VALUE_MISMATCH',{f['code'] for f in r['findings']})
    def test_04_mutated_route_detected(self):
        d=read('opentitan_unified_candidate.json')
        e=next(x for x in d['edges'] if x['kind']=='ROUTE_TO'); e['dst']='EP:missing'
        self.assertIn('SOURCE_ROUTE_MISMATCH',{f['code'] for f in conformance(s=d)['findings']})
    def test_05_bad_excerpt_hash_detected(self):
        self.assertIn('EXCERPT_DIGEST_MISMATCH',{f['code'] for f in conformance(content=b'tamper')['findings']})
    def test_06_byte_pin_requires_bytes(self):
        with self.assertRaises(SourceConformanceError):
            evaluate_source_conformance({}, {}, expected_excerpt_sha256='0'*64)
    def test_07_source_locator_change_detected(self):
        d=read('opentitan_unified_candidate.json');d['source_catalog'][0]['locator']='not upstream'
        self.assertIn('SOURCE_LOCATOR_MISMATCH',{f['code'] for f in conformance(s=d)['findings']})
    def test_08_deterministic_and_not_mutating(self):
        d=read('opentitan_unified_candidate.json');e=read('earlgrey_verified_excerpt.json');a=copy.deepcopy(d)
        self.assertEqual(conformance(d,e),conformance(d,e)); self.assertEqual(d,a)

class TestI28ClosureAndImpact(unittest.TestCase):
    def test_09_extended_domains_unassessed_not_full_qualified(self):
        r=audit_integration(sample(),scope_node_ids=SCOPES['A'])
        self.assertGreater(r['unassessed_count'],0)
        self.assertFalse(r['full_semiconductor_closure_claim'])
    def test_10_missing_reset_diagnosed(self):
        d=sample();d['edges']=[e for e in d['edges'] if e['id']!='EB5']
        a=audit_integration(d,scope_node_ids=SCOPES['B'])
        self.assertIn('CONTRACT_RESET',{f['code'] for f in a['findings']})
    def test_11_upstream_change_affects_two_scopes(self):
        d=sample();new=copy.deepcopy(d);new['revision']+=1
        next(n for n in new['nodes'] if n['id']=='BLOCK:A')['name']='changed'
        new['engineering_digest']=engineering_digest(new)
        r=evaluate_change_impact(d,new,scopes=SCOPES)
        self.assertEqual(r['affected_scope_names'],['A','B'])
    def test_12_downstream_change_preserves_upstream_projection(self):
        d=sample();new=copy.deepcopy(d);new['revision']+=1
        next(n for n in new['nodes'] if n['id']=='BLOCK:B')['name']='changed'
        new['engineering_digest']=engineering_digest(new)
        r=evaluate_change_impact(d,new,scopes=SCOPES)
        self.assertEqual(r['affected_scope_names'],['B'])
    def test_13_same_revision_different_content_rejected(self):
        a=sample();b=copy.deepcopy(a);next(n for n in b['nodes'] if n['id']=='BLOCK:A')['name']='changed'
        with self.assertRaisesRegex(ValueError,'without new revision'):
            evaluate_change_impact(a,b,scopes=SCOPES)
    def test_14_conflict_is_diagnostic_only_no_mutation(self):
        d=sample();snapshot=copy.deepcopy(d)
        self.assertEqual(audit_integration(d,scope_node_ids=SCOPES['B']),audit_integration(d,scope_node_ids=SCOPES['B']))
        self.assertEqual(d,snapshot)

class TestI29Preflight(unittest.TestCase):
    def test_15_packages_exposed_and_no_dispatch(self):
        d=sample();r=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision'],
                                                   expected_engineering_digest=engineering_digest(d))
        self.assertEqual(sorted(r['work_package_definitions']),['A','B'])
        self.assertTrue(r['cross_pipeline_obligations'])
        self.assertTrue(r['summary']['bounded_specification_eligible'])
        self.assertFalse(r['summary']['dispatch_authorized']);self.assertFalse(r['summary']['factory_ready'])
    def test_16_unassessed_profiles_not_full_qualified(self):
        d=sample();r=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision'],
                                                   expected_engineering_digest=engineering_digest(d))
        self.assertFalse(r['summary']['all_extended_contract_domains_assessed'])
    def test_17_stale_pin_blocks_work(self):
        d=sample();r=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision']+1,
                                                   expected_engineering_digest=engineering_digest(d))
        self.assertFalse(r['summary']['bounded_specification_eligible'])
        self.assertFalse(r['summary']['source_revision_pins_valid'])
    def test_18_tamper_fails_closed(self):
        d=sample();next(t for t in reversed(d['authorization_log']) if t['gate']=='IMPLEMENTATION')['actor']='tamper'
        r=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision'],
                                      expected_engineering_digest=engineering_digest(d))
        self.assertFalse(r['summary']['bounded_specification_eligible'])
    def test_19_no_mutation_deterministic(self):
        d=sample();orig=copy.deepcopy(d)
        x=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision'],
                                      expected_engineering_digest=engineering_digest(d))
        y=evaluate_governor_interface(d,scopes=SCOPES,expected_revision=d['revision'],
                                      expected_engineering_digest=engineering_digest(d))
        self.assertEqual(x,y);self.assertEqual(d,orig)


class TestI27BundleProof(unittest.TestCase):
    def test_20_exact_mock_source_digest(self):
        blob=b'allowed source example'
        manifest={'sources':[{'id':'TOP','path':'hw/top.hjson','commit':'a'*40,
                              'sha256':hashlib.sha256(blob).hexdigest()}]}
        r=verify_source_bundle(manifest,{'hw/top.hjson':blob})
        self.assertTrue(r['bundle_complete']);self.assertEqual(r['byte_digest_verified_ids'],['TOP'])
    def test_21_changed_source_bytes_are_rejected(self):
        manifest={'sources':[{'id':'TOP','path':'hw/top.hjson','commit':'a'*40,'sha256':hashlib.sha256(b'good').hexdigest()}]}
        r=verify_source_bundle(manifest,{'hw/top.hjson':b'bad'})
        self.assertIn('SOURCE_DIGEST_MISMATCH',{f['code'] for f in r['findings']})
    def test_22_master_branch_not_immutable(self):
        blob=b'top';manifest={'sources':[{'id':'TOP','path':'hw/top.hjson','commit':'master',
                                        'sha256':hashlib.sha256(blob).hexdigest()}]}
        self.assertFalse(verify_source_bundle(manifest,{'hw/top.hjson':blob})['bundle_complete'])
    def test_23_missing_source_files_fail_closed(self):
        blob=b'top';manifest={'sources':[{'id':'TOP','path':'hw/top.hjson','commit':'a'*40,
                                        'sha256':hashlib.sha256(blob).hexdigest()}]}
        self.assertIn('SOURCE_BYTES_MISSING',{f['code'] for f in verify_source_bundle(manifest,{})['findings']})

if __name__=='__main__':unittest.main()
