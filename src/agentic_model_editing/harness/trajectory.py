"""Flushed event journal and deterministic checks; next read persistent.py."""
import hashlib
import json
from pathlib import Path
from ..leaf_store import pack_leaves, read_events
from ..records import scrub
from .clients import Redactor


def digest(value):
    """Hash canonical JSON for trajectory integrity checks."""
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


class Trajectory:
    """Append credential-redacted JSON events with a flush after every write."""
    def __init__(self, path, redact=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.redact = redact or Redactor()

    def write(self, kind, **values):
        """Append one typed event after redacting credentials and private paths."""
        event = scrub(self.redact(dict(type=kind,**values)))
        with self.path.open('a') as stream:
            stream.write(json.dumps(event,sort_keys=True,allow_nan=False)+'\n')
            stream.flush()
        return event

    def tool(self, session, call, result, source='api', executed=True):
        """Record a call, its result hash, execution status and cumulative passes."""
        result = scrub(self.redact(result))
        # The hash is of the per-item result, as before 0.8.1; the line keeps each distinct leaf once.
        return self.write('tool',call=call,result=pack_leaves(result),result_sha256=digest(result),
                          passes_used=session.passes_used,source=source,executed=executed)


def events(path):
    """Read complete JSON lines from a recorded trajectory, each evaluation with its per-item `leaves`."""
    return read_events(path)


def replay_tools(rows, session):
    """Reissue recorded tools and verify result hashes and logical pass counts."""
    from .protocol import execute
    for row in rows:
        if row['type'] != 'tool':
            continue
        result = execute(session,row['call']) if row.get('executed',True) else row['result']
        if digest(scrub(result)) != row['result_sha256'] or session.passes_used != row['passes_used']:
            raise ValueError('replay tool result or pass count mismatch: '+row['call']['name'])
