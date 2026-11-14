"""Closed data contracts for renderer-owned visuals. No library options/source."""
import json
import math
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def safe_label(value):
    if (not isinstance(value, str) or len(value) > 120 or
            any(ord(c) < 32 for c in value) or any(c in value for c in '<>') or
            '%%' in value or re.search(r'(?:https?:|javascript:|data:|www\.)', value, re.I)):
        raise ValueError('Invalid visual label.')
    return value


class Closed(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)


class Point(Closed):
    x: float
    y: float


class Series(Closed):
    label: str = Field(min_length=1, max_length=120)
    values: list[float | Point] = Field(min_length=1, max_length=1000)
    _label = field_validator('label')(safe_label)

    @field_validator('values', mode='before')
    @classmethod
    def numbers(cls, values):
        if isinstance(values, list) and any(isinstance(v, bool) for v in values):
            raise ValueError('Boolean is not a chart number.')
        return values


class Chart(Closed):
    kind: Literal['bar', 'line', 'scatter']
    labels: list[str] = Field(max_length=1000)
    series: list[Series] = Field(min_length=1, max_length=8)

    @model_validator(mode='after')
    def validate_data(self):
        for value in self.labels: safe_label(value)
        if sum(len(s.values) for s in self.series) > 1000:
            raise ValueError('Chart point limit exceeded.')
        for s in self.series:
            if self.kind == 'scatter':
                if self.labels or any(not isinstance(v, Point) for v in s.values):
                    raise ValueError('Scatter requires XY points and empty labels.')
            elif not self.labels or len(s.values) != len(self.labels) or any(isinstance(v, Point) for v in s.values):
                raise ValueError('Chart values must match labels.')
            for v in s.values:
                numbers = (v.x, v.y) if isinstance(v, Point) else (v,)
                if any(not math.isfinite(n) or abs(n) > 1e12 for n in numbers):
                    raise ValueError('Chart number out of range.')
        return self


class Node(Closed):
    id: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,39}$')
    label: str = Field(min_length=1, max_length=120)
    _label = field_validator('label')(safe_label)


class Edge(Closed):
    source: str
    target: str
    label: str = Field(max_length=120)
    _label = field_validator('label')(safe_label)


class Graph(Closed):
    nodes: list[Node] = Field(min_length=1, max_length=100)
    edges: list[Edge] = Field(max_length=200)

    @model_validator(mode='after')
    def references(self):
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes) or any(e.source not in ids or e.target not in ids for e in self.edges):
            raise ValueError('Invalid graph references.')
        return self


def parse_visual(kind, content):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out: raise ValueError('Duplicate JSON key.')
            out[key] = value
        return out
    def invalid(_): raise ValueError('Non-finite JSON number.')
    data = json.loads(content, object_pairs_hook=unique, parse_constant=invalid)
    return {'chart': Chart, 'diagram': Graph}[kind].model_validate(data)

