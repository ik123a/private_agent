"""Bounded output acceptance, deliberately not a natural-language success oracle."""
import hashlib
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class AcceptanceCheck(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['file_created', 'artifact_created']
    path: str | None = Field(default=None, min_length=1, max_length=1024)
    sha256: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')

    @model_validator(mode='after')
    def valid_fields(self):
        if self.type == 'file_created' and self.path is None:
            raise ValueError('file_created requires a path')
        if self.type == 'artifact_created' and (self.path is not None or self.sha256 is not None):
            raise ValueError('artifact_created has no path or sha256')
        return self


def checks_for(goal, explicit=None, artifacts=False):
    if explicit is not None:
        if not isinstance(explicit, list) or len(explicit) > 10:
            raise ValueError('At most ten acceptance checks are supported.')
        checks=[AcceptanceCheck.model_validate(c).model_dump(exclude_none=True) for c in explicit]
    else:
        checks=[]
    # A narrow convenience grammar; everything outside it needs an explicit
    # contract. Never let model-generated plan/final text define acceptance.
    match=re.match(r'^\s*(?:please\s+)?(?:create|write|save)\s+(?:(?:a|the|new)\s+)*(?:file\s+)?(?:[`"\']([^`"\']+\.[\w-]+)[`"\']|([^\s`"\']+\.[\w-]+))',goal,re.I)
    if match:
        path=match[1] or match[2]
        if not any(c['type']=='file_created' and c.get('path')==path for c in checks):
            checks.append({'type':'file_created','path':path})
    if artifacts and re.match(r'^\s*(?:please\s+)?(?:create|build|generate)\b',goal,re.I) and re.search(r'\b(?:artifact|chart|diagram|dashboard|html|interface|flowchart)\b',goal,re.I):
        if not any(c['type']=='artifact_created' for c in checks):checks.append({'type':'artifact_created'})
    return checks


def verify_outputs(run, registry, final):
    checks=run.get('acceptance_checks')
    if checks is None:checks=checks_for(run['goal'],artifacts=run.get('allow_artifacts',False))
    observations=run.get('observations',[])
    writes={o['output'].get('path'):o['output'] for o in observations if o.get('tool')=='write_file' and o.get('output',{}).get('verified')}
    receipts={}
    for name,receipt in writes.items():
        try:receipts[registry.path(name)]=receipt
        except (OSError,ValueError,PermissionError,TypeError):pass
    results=[]
    # Recheck every write receipt, even when the request specified no checks.
    paths=set(writes) | {c['path'] for c in checks if c['type']=='file_created'}
    for name in sorted(paths):
        passed=False
        try:
            path=registry.path(name)
            receipt=receipts.get(path)
            if receipt and path.is_file() and path.stat().st_size<=5_000_000:
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                expected=[]
                for check in checks:
                    if check['type']!='file_created' or not check.get('sha256'):continue
                    try:
                        if registry.path(check['path'])==path:expected.append(check['sha256'])
                    except (OSError,ValueError,PermissionError):pass
                passed=digest==receipt['sha256'] and all(digest==h for h in expected)
        except (OSError,ValueError,PermissionError,KeyError):pass
        results.append({'type':'file_created','path':name,'verified':passed})
    mutations=[o for o in observations if o.get('tool') in {'artifact_create','artifact_update'} and o.get('output',{}).get('verified')]
    if any(c['type']=='artifact_created' for c in checks):
        results.append({'type':'artifact_created','verified':bool(mutations)})
    # Broad claims without any effect receipt must not masquerade as verified
    # execution. This is a conservative guard, not general language verification.
    # MCP verified=True establishes a protocol receipt, not the claimed effect.
    # It must not exempt a model's own unsupported execution claim. Attributed
    # reports remain response-only and never become verified output acceptance.
    if not writes and not mutations and re.match(r'^\s*(?:(?:I|we)\s+(?:have\s+)?|Successfully\s+)?(?:created|wrote|saved|updated|generated|deleted|published|sent|executed)\b',final,re.I):
        results.append({'type':'unsupported_effect_claim','verified':False})
    passed=all(r['verified'] for r in results)
    return passed, bool(results) and passed, results
