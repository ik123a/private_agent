"""Lazy, loopback-only trusted-asset listener; never serves artifact source."""
import hashlib
import json
import secrets
import socket
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn
from backend.api.preview_assets import build_preview_app
from backend.core.paths import FRONTEND_DIR
from backend.core.artifact_models import compact


class PreviewManager:
    def __init__(self,asset_dir=None):
        self.asset_dir=Path(asset_dir or FRONTEND_DIR/'vendor'/'artifacts')
        self._servers={}
        self._lock=threading.RLock()

    @property
    def origins(self):
        with self._lock:return tuple(value[0] for value in self._servers.values())

    def _assets(self,parent_origin):
        try:
            if (self.asset_dir/'manifest.json').stat().st_size>1024*1024:raise ValueError()
            manifest=json.loads((self.asset_dir/'manifest.json').read_text(encoding='utf-8'))
            if manifest.get('profile')!='restricted-dom-v1':raise ValueError()
            blobs={}
            for name in ('renderer.html','renderer.template.js','worker.js'):
                if (self.asset_dir/name).stat().st_size>4*1024*1024:raise ValueError()
                value=(self.asset_dir/name).read_bytes()
                if hashlib.sha256(value).hexdigest()!=manifest['assets'][name]['sha256']:raise ValueError()
                blobs[name]=value
            if sum(map(len,blobs.values()))>4*1024*1024:raise ValueError()
            worker_hash=hashlib.sha256(blobs['worker.js']).hexdigest()
            renderer=blobs['renderer.template.js'].decode().replace('__PARENT_ORIGIN__',json.dumps(parent_origin)).replace('__WORKER_SHA256__',json.dumps(worker_hash)).encode()
            return {'renderer.html':(blobs['renderer.html'],'text/html'),'renderer.js':(renderer,'text/javascript'),
                    'worker.js':(blobs['worker.js'],'text/javascript')}
        except (OSError,ValueError,KeyError,TypeError):raise ValueError('PREVIEW_ASSET_UNAVAILABLE') from None

    def open(self,source,parent_origin):
        parent=urlsplit(parent_origin)
        if parent.scheme!='http' or parent.hostname not in {'127.0.0.1','localhost','::1'} or not parent.port:
            raise ValueError('PREVIEW_ORIGIN_UNSUPPORTED')
        with self._lock:
            if parent_origin not in self._servers:
                if len(self._servers)>=4:raise ValueError('PREVIEW_ORIGIN_LIMIT')
                assets=self._assets(parent_origin);sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                try:
                    sock.bind(('127.0.0.2',0));sock.listen(64)
                    authority='127.0.0.2:'+str(sock.getsockname()[1]);origin='http://'+authority
                    hashes={name:hashlib.sha256(body).hexdigest() for name,(body,_) in assets.items()}
                    app=build_preview_app(assets=assets,hashes=hashes,authority=authority,parent_origin=parent_origin)
                    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.2',port=sock.getsockname()[1],access_log=False,log_config=None,log_level='critical',ws='none',limit_concurrency=32,timeout_keep_alive=2,timeout_graceful_shutdown=2))
                    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True,name='artifact-assets')
                    thread.start();deadline=time.monotonic()+5
                    while not server.started and thread.is_alive() and time.monotonic()<deadline:time.sleep(.01)
                    if not server.started:server.should_exit=True;thread.join(timeout=3);raise ValueError('PREVIEW_BIND_FAILED')
                    self._servers[parent_origin]=(origin,server,thread,sock)
                except Exception:
                    sock.close();raise ValueError('PREVIEW_BIND_FAILED') from None
            if source is None:return {'origin':self._servers[parent_origin][0]}
            wire=compact(source)
            if len(wire.encode())>96*1024:raise ValueError('PREVIEW_SOURCE_LIMIT')
            origin=self._servers[parent_origin][0]
            return {'origin':origin,'url':origin+'/renderer.html','nonce':secrets.token_hex(32),
                    'generation':secrets.token_hex(16),'sha256':hashlib.sha256(wire.encode()).hexdigest(),
                    'digest':source['source_digest'],'artifact_id':source['artifact_id'],'version':source['version'],'wire':wire}

    def ensure_origin(self,parent_origin):
        return self.open(None,parent_origin)['origin']

    def available(self):
        try:self._assets('http://127.0.0.1:1');return True
        except ValueError:return False

    def close(self):
        with self._lock:
            servers=list(self._servers.values());self._servers.clear()
        for _,server,thread,sock in servers:
            server.should_exit=True;thread.join(timeout=4);sock.close()


preview_manager=PreviewManager()
