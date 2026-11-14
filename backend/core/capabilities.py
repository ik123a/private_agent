"""Evidence-backed capability records; provider identity is not model family."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Support = Literal['unknown', 'supported', 'unsupported']


class ProbeEvidence(BaseModel):
    model_config = ConfigDict(extra='forbid')
    check: Literal['native_tool_calling','tool_roundtrip','multiple_tool_calls','streaming']
    outcome: Literal['observed','not_observed','error','rate_limited']
    tested_at: str
    observed_call_count: int | None = Field(default=None,ge=0)
    http_status: int | None = Field(default=None,ge=100,le=599)
    requests_consumed: int = Field(ge=0,le=20)


class ModelCapabilities(BaseModel):
    model_config = ConfigDict(extra='forbid')
    provider: str = Field(min_length=1, max_length=100)
    model_id: str = Field(min_length=1, max_length=200)
    local_cloud: Literal['unknown', 'local', 'cloud'] = 'unknown'
    native_tool_calling: Support = 'unknown'
    structured_output: Support = 'unknown'
    streaming: Support = 'unknown'
    reasoning_effort: Support = 'unknown'
    provider_reasoning: Support = 'unknown'
    reasoning_display_allowed: bool = False
    multiple_tool_calling: Support = 'unknown'
    multiple_tool_calls_observed: bool | None = None
    probe_evidence: list[ProbeEvidence] = Field(default_factory=list)
    input_modalities: list[str] | None = None
    context_window: int | None = Field(default=None, gt=0)
    evidence_source: str = Field(default='', max_length=2000)
    verification_status: Literal['unverified', 'configured', 'documented', 'probed'] = 'unverified'

    @model_validator(mode='after')
    def evidence_required(self):
        known = any(getattr(self, field) != 'unknown' for field in (
            'local_cloud','native_tool_calling','structured_output','streaming','reasoning_effort','provider_reasoning','multiple_tool_calling'))
        known = known or self.context_window is not None or self.input_modalities is not None
        known = known or self.multiple_tool_calls_observed is not None or bool(self.probe_evidence)
        known = known or self.reasoning_display_allowed
        if known and (not self.evidence_source.strip() or self.verification_status == 'unverified'):
            raise ValueError('Known capabilities require an evidence source and verification status.')
        return self

    def supports_native_tools(self):
        return self.native_tool_calling == 'supported' and self.verification_status != 'unverified'


class CapabilityRegistry:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS models(provider TEXT, model_id TEXT, record TEXT NOT NULL, PRIMARY KEY(provider,model_id))')

    def get(self, provider, model_id):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute('SELECT record FROM models WHERE provider=? AND model_id=?', (provider,model_id)).fetchone()
        return ModelCapabilities.model_validate_json(row[0]) if row else ModelCapabilities(provider=provider, model_id=model_id)

    def put(self, record):
        record = ModelCapabilities.model_validate(record)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR REPLACE INTO models VALUES (?,?,?)', (record.provider,record.model_id,record.model_dump_json()))
        return record

    def list(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute('SELECT record FROM models ORDER BY provider,model_id')]
