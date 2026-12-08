"""Bounded publication redaction; never logs credential values."""
import json
import os
import re

MASK = '[REDACTED]'
SENSITIVE = re.compile(r'(?i)(password|secret|api[_-]?key|authorization|access[_-]?token|settingKey|backendToken)')
PATTERN = re.compile(r'(?i)(?:bearer\s+[^\s,;"\']+|(?:nvapi-|sk-|oc_sk_|kgat_)[\w-]+|(?:password|api[_-]?key|access[_-]?token)\s*[:=]\s*["\']?[^\s,;"\']+)')


class RedactionPolicy:
    def __init__(self, secrets=()):
        if any(len(s)>16384 for s in secrets):
            raise ValueError('Credential exceeds safe publication limit.')
        variants=set(s for s in secrets if s)
        variants.update(json.dumps(s)[1:-1] for s in tuple(variants))
        self.secrets=tuple(sorted(variants,key=len,reverse=True))

    def text(self,value):
        for secret in self.secrets:
            value=value.replace(secret,MASK)
        return PATTERN.sub(MASK,value)

    def project(self,value):
        if isinstance(value,str): return self.text(value)
        if isinstance(value,list): return [self.project(v) for v in value]
        if isinstance(value,dict):
            return {self.text(str(k)):MASK if SENSITIVE.search(str(k)) else self.project(v) for k,v in value.items()}
        return value

    def contains_secret(self,value):
        return self.project(value)!=value

    def stream(self): return StreamRedactor(self)


class StreamRedactor:
    def __init__(self,policy):
        self.policy=policy
        self.pending=''
        self.suppress=False
        self.hold=max([256]+[len(s) for s in policy.secrets])

    def feed(self,text):
        if self.suppress:
            match=re.search(r'\s',text)
            if not match: return ''
            text=text[match.start():]
            self.suppress=False
        self.pending+=text
        cut=max(0,len(self.pending)-self.hold)
        # Cut only at a lexical boundary and never through a known secret.
        boundaries=list(re.finditer(r'\s',self.pending[:cut]))
        cut=boundaries[-1].end() if boundaries else 0
        previous=None
        while previous!=cut:
            previous=cut
            for secret in self.policy.secrets:
                start=self.pending.find(secret,max(0,cut-len(secret)+1))
                if start>=0 and start<cut<start+len(secret): cut=start
            for match in PATTERN.finditer(self.pending):
                if match.start()<cut<match.end(): cut=match.start()
        if cut:
            out=self.policy.text(self.pending[:cut])
            self.pending=self.pending[cut:]
            return out
        if len(self.pending)>self.hold+4096:
            self.pending=''
            self.suppress=True
            return MASK
        return ''

    def finish(self):
        text=self.pending
        for secret in self.policy.secrets:
            for length in range(min(len(secret)-1,len(text)),0,-1):
                if text.endswith(secret[:length]):
                    text=text[:-length]+MASK
                    break
        self.discard()
        return self.policy.text(text)

    def discard(self):
        self.pending=''
        self.suppress=False


def load_redaction_policy():
    from backend.core.credentials import load_settings, SECRET_FIELDS
    settings=load_settings()
    names=('NVIDIA_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY','CUSTOM_API_KEY','OPENCODE_API_KEY','PRIVATE_AGENT_API_TOKEN')
    return RedactionPolicy(tuple(v for v in [*(os.getenv(n) for n in names),
        *(settings.get(n) for n in SECRET_FIELDS)] if isinstance(v,str) and v))
