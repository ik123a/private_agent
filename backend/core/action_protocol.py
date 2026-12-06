"""Validated JSON actions, with a bounded compatibility parser."""
import json
import xml.etree.ElementTree as ET
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

PLAN_INSTRUCTION = (
    'Work as a read-only planner. If the goal asks to inspect a file and its contents '
    'are missing from the observations and selected workspace excerpts, your next response must request a workspace '
    'inspection tool. Finish once the requested evidence is available. Use it to propose '
    'steps, assumptions, and verification checks. Do not perform the proposed work.'
)


class Action(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tool: Optional[str] = None
    arguments: dict = Field(default_factory=dict)
    final: Optional[str] = Field(default=None, max_length=100_000)
    plan: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode='after')
    def one_action(self):
        if any(len(step) > 1000 for step in self.plan):
            raise ValueError('Plan steps exceed the context limit.')
        if (self.tool is None) == (self.final is None):
            raise ValueError('Return exactly one tool action or final response.')
        if self.final is not None and self.arguments:
            raise ValueError('A final response cannot have tool arguments.')
        return self


def parse_action(text):
    if len(text) > 220_000:
        raise ValueError('Action exceeds protocol limit.')
    text = text.strip()
    if text.startswith('```json') and text.endswith('```'):
        text = text[7:-3].strip()
    if text.startswith('{'):
        return Action.model_validate(json.loads(text))
    if text.startswith('<'):
        element = ET.fromstring(text)
        if element.tag == 'file_action':
            operation = element.attrib.get('action')
            if operation not in ('read', 'write'):
                raise ValueError('Unsupported legacy file operation.')
            arguments = {'path': element.attrib.get('path', '')}
            if operation == 'write':
                arguments['content'] = element.text or element.attrib.get('content', '')
            return Action(tool=operation + '_file', arguments=arguments)
        # Never interpret unsupported tags as successful final responses.
        raise ValueError('Legacy tool unavailable in the scoped runner.')
    raise ValueError('Expected a JSON action object.')
