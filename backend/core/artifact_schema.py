"""Additive artifact schema; caller owns the transaction and durability policy."""
STATEMENTS=(
    'CREATE TABLE IF NOT EXISTS artifact_schema(version INTEGER PRIMARY KEY)',
    'CREATE TABLE IF NOT EXISTS artifact_conversations(conversation_id TEXT PRIMARY KEY, created_at REAL NOT NULL)',
    '''CREATE TABLE IF NOT EXISTS artifacts(id TEXT PRIMARY KEY,
       conversation_id TEXT NOT NULL REFERENCES artifact_conversations(conversation_id),
       parent_run_id TEXT NOT NULL REFERENCES runs(id), type TEXT NOT NULL, title TEXT NOT NULL,
       current_version INTEGER NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL)''',
    '''CREATE TABLE IF NOT EXISTS artifact_versions(artifact_id TEXT REFERENCES artifacts(id),
       version INTEGER NOT NULL, digest TEXT NOT NULL, source_bytes INTEGER NOT NULL,
       metadata TEXT NOT NULL, PRIMARY KEY(artifact_id,version))''',
    '''CREATE TABLE IF NOT EXISTS artifact_files(artifact_id TEXT NOT NULL,version INTEGER NOT NULL,
       path TEXT NOT NULL,media_type TEXT NOT NULL,content_utf8 TEXT NOT NULL,sha256 TEXT NOT NULL,
       PRIMARY KEY(artifact_id,version,path), FOREIGN KEY(artifact_id,version)
       REFERENCES artifact_versions(artifact_id,version))''',
    '''CREATE TABLE IF NOT EXISTS artifact_drafts(id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES runs(id),
       attempt_id TEXT,action_id TEXT NOT NULL UNIQUE,digest TEXT NOT NULL,payload TEXT NOT NULL,
       state TEXT NOT NULL,created_at REAL NOT NULL,source_bytes INTEGER NOT NULL)''',
    '''CREATE TABLE IF NOT EXISTS artifact_mutations(action_id TEXT PRIMARY KEY,
       run_id TEXT NOT NULL REFERENCES runs(id),draft_id TEXT NOT NULL REFERENCES artifact_drafts(id),
       digest TEXT NOT NULL,receipt TEXT NOT NULL)''',
    '''CREATE TABLE IF NOT EXISTS artifact_render_results(artifact_id TEXT NOT NULL,version INTEGER NOT NULL,
       preview_session_id TEXT NOT NULL,policy_version TEXT NOT NULL,status TEXT NOT NULL,
       error_code TEXT,safe_message TEXT,updated_at REAL NOT NULL,
       PRIMARY KEY(artifact_id,version,preview_session_id), FOREIGN KEY(artifact_id,version)
       REFERENCES artifact_versions(artifact_id,version))''',
    'CREATE INDEX IF NOT EXISTS artifacts_conversation ON artifacts(conversation_id,created_at,id)',
    '''CREATE TABLE IF NOT EXISTS artifact_user_mutations(request_id TEXT PRIMARY KEY,
       artifact_id TEXT NOT NULL REFERENCES artifacts(id),digest TEXT NOT NULL,receipt TEXT NOT NULL)''',
)


def migrate(db):
    for statement in STATEMENTS: db.execute(statement)
    rows=db.execute('SELECT version FROM artifact_schema').fetchall()
    if rows not in ([],[(1,)],[(2,)]): raise ValueError('Unsupported artifact schema version.')
    db.execute('DELETE FROM artifact_schema')
    db.execute('INSERT INTO artifact_schema(version) VALUES (2)')
