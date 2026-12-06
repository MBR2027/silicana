"""G1.2 bounded JSON-report metric evaluation, NOT evidence authenticity/custody.

Metric values come from the exact report bytes whose SHA256 is bound to the
stage-evidence record. Report content is untrusted unless an external evidence
custodian independently qualifies its producer and origin.
"""
from __future__ import annotations
import base64
import binascii
import hashlib
import json
import math
from decimal import Decimal, InvalidOperation

COMPARISONS={'>=','>','<=','<','=='}
MAX_REPORT_BYTES=1024*1024

class EvidenceMetricError(ValueError): pass


def validate_metric_rule(rule):
    if rule=='PASS': return
    if isinstance(rule,dict) and rule.get('type')=='CONDITION_MATRIX':
        if set(rule)!={'type','conditions'} or not isinstance(rule['conditions'],list) or not rule['conditions']:
            raise EvidenceMetricError('Nonempty condition matrix required')
        seen=set()
        for condition in rule['conditions']:
            if not isinstance(condition,dict) or set(condition)!={'id','selectors','metric','comparison','threshold','unit'}:
                raise EvidenceMetricError('Malformed matrix condition')
            ident=condition['id']
            if not isinstance(ident,str) or not ident.strip() or ident in seen:
                raise EvidenceMetricError('Missing or duplicated matrix condition id')
            seen.add(ident)
            selectors=condition['selectors']
            if not isinstance(selectors,dict) or not selectors or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in selectors.items()):
                raise EvidenceMetricError('Condition selectors must be explicit nonempty strings')
            validate_metric_rule({**{k:condition[k] for k in ('metric','comparison','threshold','unit')},'type':'METRIC'})
        return
    if not isinstance(rule,dict) or set(rule)!={'type','metric','comparison','threshold','unit'}:
        raise EvidenceMetricError('Metric rule must specify type, metric, comparison, threshold, unit')
    if rule['type']!='METRIC' or rule['comparison'] not in COMPARISONS:
        raise EvidenceMetricError('Unknown metric rule or comparison')
    if any(not isinstance(rule[k],str) or not rule[k].strip() for k in ('metric','unit')):
        raise EvidenceMetricError('Metric name and unit required')
    scalar(rule['threshold'])


def scalar(value):
    if type(value) not in (float,int) or not math.isfinite(value):
        raise EvidenceMetricError('Metric and threshold must be finite numbers')
    try: return Decimal(str(value))
    except InvalidOperation as e: raise EvidenceMetricError('Invalid decimal quantity') from e


def _unique_object(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise EvidenceMetricError('Duplicate JSON report key')
        out[k]=v
    return out


def evaluate_metric_report(rule, record, expected_kind):
    validate_metric_rule(rule)
    if rule=='PASS':
        if record.get('result')!='PASS':raise EvidenceMetricError('PASS obligation requires PASS result')
        return {'outcome':'PASS','mode':'LEGACY_DECLARATION_ONLY'}
    is_matrix=isinstance(rule,dict) and rule.get('type')=='CONDITION_MATRIX'
    if record.get('result')!=('MATRIX_EVALUATED' if is_matrix else 'METRIC_EVALUATED'):
        raise EvidenceMetricError('Quantitative results cannot be established by PASS flags')
    payload=record.get('artifact_base64')
    if not isinstance(payload,str) or not payload or len(payload)>2*MAX_REPORT_BYTES:
        raise EvidenceMetricError('Metric report bytes required and bounded')
    try: raw=base64.b64decode(payload,validate=True)
    except (binascii.Error,ValueError) as e:raise EvidenceMetricError('Malformed base64 report') from e
    if not raw or len(raw)>MAX_REPORT_BYTES:raise EvidenceMetricError('Missing or oversized report')
    if hashlib.sha256(raw).hexdigest()!=record.get('artifact_digest'):
        raise EvidenceMetricError('Artifact digest does not match provided report bytes')
    try:
        report=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_object,
                          parse_constant=lambda v: (_ for _ in ()).throw(EvidenceMetricError('Non-finite JSON number')))
    except (UnicodeError,ValueError) as e:raise EvidenceMetricError('Invalid JSON engineering report') from e
    expected_fields={'report_type','conditions'} if is_matrix else {'report_type','metrics'}
    if not isinstance(report,dict) or set(report)!=expected_fields or report['report_type']!=expected_kind:
        raise EvidenceMetricError('Report type does not match obligated evidence kind')
    if is_matrix:
        actual=report['conditions']
        if not isinstance(actual,list) or len(actual)!=len(rule['conditions']):
            raise EvidenceMetricError('Missing or unexpected matrix conditions')
        table={}
        for item in actual:
            if not isinstance(item,dict) or set(item)!={'id','selectors','metrics'} or not isinstance(item.get('id'),str) or item['id'] in table:
                raise EvidenceMetricError('Duplicate or malformed condition record')
            table[item['id']]=item
        if set(table)!={c['id'] for c in rule['conditions']}:
            raise EvidenceMetricError('Condition ID coverage mismatch')
        outcomes=[]
        for cond in rule['conditions']:
            item=table[cond['id']]
            if item['selectors']!=cond['selectors']:
                raise EvidenceMetricError('Mode/corner selectors mismatch')
            if not isinstance(item['metrics'],dict) or cond['metric'] not in item['metrics']:
                raise EvidenceMetricError('Missing condition metric')
            measured=_check_quantity(item['metrics'][cond['metric']],cond)
            outcomes.append({'condition_id':cond['id'],'metric':cond['metric'],'measured':str(measured),'unit':cond['unit']})
        return {'outcome':'PASS','mode':'SIGNED_CONDITION_MATRIX_REQUIRED','conditions':outcomes}
    metrics=report['metrics']
    if not isinstance(metrics,dict) or rule['metric'] not in metrics:
        raise EvidenceMetricError('Required metric absent from report')
    measured=_check_quantity(metrics[rule['metric']],rule)
    return {'outcome':'PASS','mode':'DIGEST_BOUND_JSON_REPORT',
            'metric':rule['metric'],'measured':str(measured),'threshold':str(scalar(rule['threshold'])),'unit':rule['unit'],'comparison':rule['comparison']}


def _check_quantity(quantity, rule):
    if not isinstance(quantity,dict) or set(quantity)!={'value','unit'} or quantity['unit']!=rule['unit']:
        raise EvidenceMetricError('Metric unit mismatch or malformed quantity')
    measured=scalar(quantity['value']);threshold=scalar(rule['threshold'])
    op=rule['comparison']
    passes={'>=':lambda a,b:a>=b, '>':lambda a,b:a>b,
            '<=':lambda a,b:a<=b, '<':lambda a,b:a<b, '==':lambda a,b:a==b}[op](measured,threshold)
    if not passes:raise EvidenceMetricError(f'Metric {rule["metric"]} violates stage threshold')
    return measured
