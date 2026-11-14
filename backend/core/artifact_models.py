"""Closed F1 source contracts. No artifact code is interpreted or executed."""
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FILE_LIMIT=16*1024
SOURCE_LIMIT=32*1024
ARGUMENT_LIMIT=48*1024
BODY_LIMIT=96*1024
STORAGE_LIMIT=256*1024*1024
DATABASE_LIMIT=2*1024*1024*1024
MIMES={'.html':'text/html','.css':'text/css','.js':'text/javascript',
       '.json':'application/json','.md':'text/markdown','.txt':'text/plain'}


class ArtifactError(ValueError):
    def __init__(self, code='ARTIFACT_INVALID', status=422):
        self.code,self.status=code,status
        super().__init__(code)


def safe_path(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',value):
        raise ValueError('Invalid artifact file name.')
    base=value.split('.')[0].upper()
    if value.casefold()=='manifest.json' or value.endswith('.') or '..' in value or base in {'CON','PRN','AUX','NUL',
            *(f'COM{i}' for i in range(10)),*(f'LPT{i}' for i in range(10))}:
        raise ValueError('Invalid artifact file name.')
    if not any(value.lower().endswith(ext) for ext in MIMES):
        raise ValueError('Unsupported artifact file extension.')
    return value


def valid_conversation(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):
        raise ArtifactError('ARTIFACT_CONVERSATION_INVALID')
    return value


def valid_id(value):
    try:
        parsed=UUID(str(value))
        if str(parsed)!=value: raise ValueError()
    except (ValueError,TypeError,AttributeError):
        raise ArtifactError('ARTIFACT_ID_INVALID') from None
    return value


def compact(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def check_depth(value,depth=0):
    if depth>12: raise ArtifactError('ARTIFACT_DEPTH_LIMIT')
    if isinstance(value,dict):
        for item in value.values(): check_depth(item,depth+1)
    elif isinstance(value,list):
        for item in value: check_depth(item,depth+1)


class StrictArtifact(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)


class ArtifactFile(StrictArtifact):
    path:str
    media_type:str=Field(max_length=64)
    content:str

    @model_validator(mode='after')
    def validate_file(self):
        safe_path(self.path)
        ext='.'+self.path.rsplit('.',1)[-1].lower()
        if self.media_type!=MIMES[ext]: raise ValueError('Artifact media type does not match extension.')
        if len(self.content.encode('utf-8'))>FILE_LIMIT: raise ValueError('Artifact file limit exceeded.')
        return self


class ArtifactCreateInput(StrictArtifact):
    type:Literal['html_app','markdown','code','chart','diagram']
    title:str=Field(min_length=1,max_length=120)
    entrypoint:str
    files:list[ArtifactFile]=Field(min_length=1,max_length=8)

    @model_validator(mode='after')
    def validate_manifest(self):
        safe_path(self.entrypoint)
        if not self.title.strip() or any(ord(c)<32 for c in self.title): raise ValueError('Invalid title.')
        names=[f.path.casefold() for f in self.files]
        if len(names)!=len(set(names)): raise ValueError('Duplicate artifact file names.')
        if self.entrypoint not in [f.path for f in self.files]: raise ValueError('Entrypoint missing.')
        if self.type=='html_app' and self.entrypoint!='index.html': raise ValueError('HTML entrypoint must be index.html.')
        if self.type=='markdown' and not self.entrypoint.endswith(('.md','.txt')): raise ValueError('Invalid document entrypoint.')
        if self.type in {'chart','diagram'}:
            from backend.core.artifact_visuals import parse_visual
            if len(self.files)!=1 or self.entrypoint!='data.json' or self.files[0].media_type!='application/json':
                raise ValueError('Visuals require exactly one data.json file.')
            parse_visual(self.type,self.files[0].content)
        if sum(len(f.content.encode('utf-8')) for f in self.files)>SOURCE_LIMIT: raise ValueError('Artifact source limit exceeded.')
        if len(compact(self.model_dump()).encode())>ARGUMENT_LIMIT: raise ValueError('Artifact argument limit exceeded.')
        return self


class ArtifactReadInput(StrictArtifact):
    artifact_id:str
    version:int=Field(ge=1,le=50)
    path:str
    offset:int=Field(default=0,ge=0,le=SOURCE_LIMIT)
    limit:int=Field(default=3000,ge=1,le=3000)
    _id=field_validator('artifact_id')(valid_id)
    _path=field_validator('path')(safe_path)


class ArtifactUpdateInput(ArtifactCreateInput):
    artifact_id:str
    expected_version:int=Field(ge=1,le=50)
    change_summary:str=Field(default='',max_length=500)
    _id=field_validator('artifact_id')(valid_id)


class ArtifactUserUpdate(StrictArtifact):
    request_id:str
    expected_version:int=Field(ge=1,le=50)
    entrypoint:str
    files:list[ArtifactFile]=Field(min_length=1,max_length=8)
    change_summary:str=Field(default='',max_length=500)
    _request=field_validator('request_id')(valid_id)


class ArtifactRestore(StrictArtifact):
    request_id:str
    expected_version:int=Field(ge=1,le=50)
    version:int=Field(ge=1,le=50)
    confirmed:bool
    _request=field_validator('request_id')(valid_id)


class ArtifactReference(StrictArtifact):
    artifact_id:str
    version:int=Field(ge=1,le=50)
    _id=field_validator('artifact_id')(valid_id)


def canonical_digest(manifest):
    files=manifest.model_dump()['files'] if isinstance(manifest,ArtifactCreateInput) else manifest['files']
    return hashlib.sha256(compact(sorted(files,key=lambda f:f['path'])).encode()).hexdigest()


@dataclass(frozen=True)
class ArtifactContext:
    run_id:str
    conversation_id:str
    attempt_id:str | None
    action_id:str
    provider:str
    allow_artifacts:bool
    allow_artifact_source_disclosure:bool
    allowed_artifact_ids:tuple[str,...]=()
    allowed_artifact_versions:tuple[tuple[str,int],...]=()


@dataclass(frozen=True)
class PreparedArtifactAction:
    context:ArtifactContext
    operation:str
    canonical_arguments:dict
    digest:str
    expected_version:int | None=None
