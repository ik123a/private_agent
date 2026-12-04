"""Operator-reviewed literal edits to a single existing workspace file."""
import difflib
import os
import secrets
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import APIRouter, HTTPException
from pydantic import Field

from backend.core.paths import workspace_root
from backend.core.tool_registry import PathInput, ToolRegistry


class EditRequest(PathInput):
    find: str = Field(min_length=1, max_length=4096, pattern=r'^[^\r\n]+$')
    replacement: str = Field(max_length=4096, pattern=r'^[^\r\n]*$')


@dataclass
class Review:
    path: str
    original: bytes
    changed: bytes
    expires: float
    applied: bool = False


LIMIT = 200_000
REVIEW_LIFETIME = 3600


def target(registry, name):
    try:
        path = registry.path(name)
        if not path.is_file() or path.stat().st_size > LIMIT:
            raise ValueError
        return path
    except (PermissionError, ValueError, OSError, RuntimeError):
        raise HTTPException(400, 'Choose an existing workspace text file under 200 KB.') from None


def build_file_edit_router():
    router = APIRouter(prefix='/api/file-edits')
    registry = ToolRegistry(workspace_root())
    reviews = {}
    lock = Lock()

    def active_review(token):
        review = reviews.get(token)
        if review is None or review.expires <= monotonic():
            reviews.pop(token, None)
            raise HTTPException(409, 'Review expired or closed. Start a new preview.')
        return review

    @router.post('/preview')
    def preview(request: EditRequest):
        path = target(registry, request.path)
        with path.open('rb') as stream:
            original = stream.read(LIMIT + 1)
        try:
            content = original.decode('utf-8')
        except UnicodeDecodeError:
            raise HTTPException(400, 'Choose a UTF-8 text file.') from None
        if len(original) > LIMIT or '\0' in content or '\0' in request.replacement:
            raise HTTPException(400, 'Choose a UTF-8 text file under 200 KB.')
        if content.count(request.find) != 1 or request.find == request.replacement:
            raise HTTPException(400, 'Find text must match once and the replacement must differ.')
        changed = content.replace(request.find, request.replacement, 1)
        encoded = changed.encode('utf-8')
        if len(encoded) > LIMIT:
            raise HTTPException(400, 'Edited file exceeds 200 KB.')
        name = path.relative_to(registry.root).as_posix()
        patch = '\n'.join(difflib.unified_diff(content.split('\n'), changed.split('\n'),
                                              'a/' + name, 'b/' + name, lineterm=''))
        with lock:
            now = monotonic()
            for expired in [key for key, review in reviews.items() if review.expires <= now]:
                del reviews[expired]
            if len(reviews) >= 64:
                raise HTTPException(409, 'Discard or undo an open review to start another.')
            token = secrets.token_urlsafe(24)
            reviews[token] = Review(name, original, encoded, now + REVIEW_LIFETIME)
        return {'id': token, 'patch': patch}

    def apply_change(token, undo):
        with lock:
            review = active_review(token)
            if review.applied != undo:
                raise HTTPException(409, 'Review is no longer available for this action.')
            path = target(registry, review.path)
            expected, desired = (review.changed, review.original) if undo else (review.original, review.changed)
            stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
            staged = Path(stream.name)
            try:
                with stream:
                    stream.write(desired)
                staged.chmod(stat.S_IMODE(path.stat().st_mode))
                path = target(registry, review.path)
                with path.open('rb') as current:
                    if current.read(LIMIT + 1) != expected:
                        raise HTTPException(409, 'File changed since review. Your current file was preserved.')
                os.replace(staged, path)
            finally:
                staged.unlink(missing_ok=True)
            if undo:
                del reviews[token]
            else:
                review.applied = True
                review.expires = monotonic() + REVIEW_LIFETIME
            return {'applied': not undo}

    @router.post('/{token}/approve')
    def approve(token: str):
        return apply_change(token, False)

    @router.post('/{token}/verify')
    def verify(token: str):
        with lock:
            review = active_review(token)
            if not review.applied:
                raise HTTPException(409, 'Approve the patch before verification.')
            path = target(registry, review.path)
            with path.open('rb') as current:
                if current.read(LIMIT + 1) != review.changed:
                    raise HTTPException(409, 'File differs from the approved patch.')
            return {'verified': True}

    @router.post('/{token}/undo')
    def undo_edit(token: str):
        return apply_change(token, True)

    @router.delete('/{token}')
    def discard(token: str):
        with lock:
            reviews.pop(token, None)
        return {'discarded': True}

    return router
