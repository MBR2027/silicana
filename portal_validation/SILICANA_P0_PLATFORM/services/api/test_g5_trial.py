"""G5 fail-closed readiness and parsing tests; not claims of AI inference."""
import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from g5_trial import probe, parse_candidate

class G5TrialTests(unittest.TestCase):
 def test_unavailable_runtime_never_reports_inference(self):
  with patch.dict('os.environ',{'SILICANA_LOCAL_AI_ENABLED':'1','SILICANA_OLLAMA_MODEL':'nonexistent'},clear=False):
   with patch('g5_trial.urllib.request.urlopen',side_effect=OSError('connection refused')):
    result=probe()
  self.assertFalse(result['available']);self.assertFalse(result['real_inference_completed'])
  self.assertEqual(result['blocker'],'LOCAL_MODEL_RUNTIME_UNREACHABLE')
 def test_disabled_even_if_runtime_reachable(self):
  with patch.dict('os.environ',{'SILICANA_LOCAL_AI_ENABLED':'0','SILICANA_OLLAMA_MODEL':'x'},clear=False):
   with patch('g5_trial.urllib.request.urlopen',side_effect=OSError('connection refused')):
    result=probe()
  self.assertEqual(result['blocker'],'LOCAL_AI_DISABLED')
 def test_reject_nonobject_and_empty_outputs(self):
  for x in ('','[]','"hello"','not json'):
   with self.subTest(x=x),self.assertRaises((ValueError, __import__('json').JSONDecodeError)):
    parse_candidate(x)
 def test_accept_object_without_claiming_quality(self):
  self.assertEqual(parse_candidate('{"foo":1}'),{'foo':1})
 def test_no_ai_fallback_on_missing_model(self):
  from g5_trial import run_trial
  with patch('g5_trial.probe',return_value={'enabled':True,'available':False,'model':'x'}):
   result=run_trial(Path('/tmp/g5-dont-write'))
  self.assertEqual(result['outcome'],'BLOCKED_NO_LOCAL_MODEL')
  self.assertFalse(result['claims']['generative_ai_demonstrated'])
