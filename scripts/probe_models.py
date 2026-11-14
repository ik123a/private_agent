"""Explicit A2 probes. No key literals, auto candidates, retries, or defaults to live."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path


def arguments(argv=None):
    parser = argparse.ArgumentParser(description='Probe explicit models with synthetic prompts; persistent cap: 20 requests.')
    parser.add_argument('--provider',choices=['nvidia','custom'],default='nvidia')
    parser.add_argument('--model',action='append',default=[])
    parser.add_argument('--list-models',action='store_true')
    parser.add_argument('--base-url',help='Explicit custom provider destination, not a model family.')
    parser.add_argument('--key-env',help='Environment variable NAME, never a credential value.')
    parser.add_argument('--allow-network',action='store_true')
    parser.add_argument('--output',type=Path,default=Path('docs/evals/a2_probe.json'))
    result = parser.parse_args(argv)
    if len(result.model)>3:
        parser.error('Select at most three models per invocation.')
    if result.provider=='custom' and not result.base_url:
        parser.error('Custom probes require an explicit --base-url.')
    if result.provider=='nvidia' and result.base_url:
        parser.error('NVIDIA smoke uses its official endpoint; use custom for another destination.')
    return result


async def run(args):
    # Capture provenance BEFORE any backend import can load .env for legacy code.
    key_env = args.key_env or ('NVIDIA_API_KEY' if args.provider=='nvidia' else 'CUSTOM_API_KEY')
    inherited = bool(os.environ.get(key_env))
    if not args.allow_network:
        return {'status':'not_run','reason':'Explicit --allow-network is required.','requests_used_this_invocation':0}
    if args.provider=='nvidia' and (key_env!='NVIDIA_API_KEY' or not inherited):
        return {'status':'blocked','reason':'NVIDIA_API_KEY is absent from the inherited process environment.',
                'environment_key_verified':False,'requests_used_this_invocation':0,
                'models_returned':None,'tested_models':[]}
    if not args.model and not args.list_models:
        return {'status':'not_run','reason':'Select models or request --list-models.','requests_used_this_invocation':0}
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from backend.core.providers import NvidiaAdapter,OpenAICompatibleAdapter
    from backend.core.capabilities import CapabilityRegistry
    from backend.core.capability_probe import CapabilityProbe,RequestBudget,ProbeBudgetExhausted
    from backend.core.paths import DATA_DIR
    from backend.core.router import RateLimitError
    adapter = NvidiaAdapter(config_loader=lambda:{}) if args.provider=='nvidia' else OpenAICompatibleAdapter(
        provider='custom',base_url=args.base_url,key_env=key_env)
    registry = CapabilityRegistry(DATA_DIR/'model_capabilities.sqlite3')
    budget = RequestBudget(DATA_DIR/'a2_probe_budget.sqlite3')
    started = budget.used
    probe = CapabilityProbe(adapter,registry,budget)
    report = {'status':'running','provider':args.provider,'models_returned':None,'tested_models':[],
              'environment_key_verified':inherited,'requests_used_this_invocation':0,
              'request_cap':20,'requests_used_total':started,'candidate_selection':'manual; no evaluation model selected'}
    current_model = None
    try:
        if args.list_models:
            report['models_returned'] = await probe.list_models()
        for name in args.model:
            current_model = name
            record = await probe.probe(name)
            report['tested_models'].append(record.model_dump())
        report['status']='completed'
    except RateLimitError:
        report.update(status='rate_limited',reason='Stopped without retry or fallback; honor provider backoff.')
    except ProbeBudgetExhausted:
        report.update(status='budget_exhausted',reason='Persistent 20-request cap reached; no further request sent.')
    except Exception as error:
        # Do not serialize error bodies, request headers or exception text.
        report.update(status='failed',error_type=type(error).__name__,http_status=getattr(error,'status_code',None))
    finally:
        report.update(requests_used_this_invocation=budget.used-started,requests_used_total=budget.used,
                      credential_source=adapter.credential_source)
        if current_model and not any(record['model_id']==current_model for record in report['tested_models']):
            report['tested_models'].append(registry.get(args.provider,current_model).model_dump())
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


def main(argv=None):
    args = arguments(argv)
    report = asyncio.run(run(args))
    print(json.dumps(report,indent=2))
    return 0 if report['status']=='completed' else 2


if __name__=='__main__':
    raise SystemExit(main())
