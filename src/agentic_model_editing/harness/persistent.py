"""Rebuild shell sessions from a checked tool journal; next read task_file.py."""
from contextlib import contextmanager
import copy
import json
import os
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from dataclasses import asdict
from .. import __version__
from ..runner import prepare, finish
from ..checkpoint import atomic_json
from . import VERSION
from .clients import Redactor
from .trajectory import Trajectory, events, replay_tools, digest
from .protocol import execute, schemas


@contextmanager
def locked(directory):
    """Reject concurrent mutations of one persistent session directory."""
    directory = Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    lock = directory/'.session-lock'
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError('session is busy; if its process died, remove .session-lock before retrying') from None
    try:
        yield
    finally:
        lock.rmdir()


def close(context):
    """Release an optional backend resource owned by the runner context."""
    subject = context['subject']
    if hasattr(subject,'close'):
        subject.close()


def portable_config(config, directory):
    """Keep reload paths relative to the session directory, outside exported records."""
    config = copy.deepcopy(config)
    config.pop('out',None)
    if isinstance(config.get('problem'),dict) and 'file' in config['problem']:
        config['problem']['file'] = list(Path(os.path.relpath(Path(config['problem']['file']).resolve(),directory)).parts)
    if 'model' in config.get('subject',{}):
        config['subject']['model'] = list(Path(os.path.relpath(Path(config['subject']['model']).resolve(),directory)).parts)
    config['plugins'] = [list(Path(os.path.relpath(Path(p).resolve(),directory)).parts) if p.endswith('.py') else p for p in config.get('plugins',[])]
    return config


def restored_config(directory, out=None):
    """Resolve saved relative input references before rebuilding the session."""
    directory = Path(directory).resolve()
    config = json.loads((directory/'session.json').read_text())['config']
    if isinstance(config.get('problem'),dict) and 'file' in config['problem']:
        config['problem']['file'] = str(directory.joinpath(*config['problem']['file']).resolve())
    if 'model' in config.get('subject',{}):
        config['subject']['model'] = str(directory.joinpath(*config['subject']['model']).resolve())
    config['plugins'] = [str(directory.joinpath(*p).resolve()) if isinstance(p,list) else p for p in config.get('plugins',[])]
    config['out'] = str(out if out is not None else directory)
    return config


def start(config, *, provider='shell', model='', base_url='', caps=None, task_prompts=(), price=None, confirm_on_cap=False, redact=None):
    """Prepare a fresh session, persist reload settings and write its header."""
    directory = Path(config['out']).resolve()
    if (directory/'traj.jsonl').exists() or (directory/'result.json').exists():
        raise ValueError('output already contains a run; choose a fresh directory')
    context = prepare(config)
    log = Trajectory(directory/'traj.jsonl',redact)
    stored = portable_config(config,directory)
    session_id = uuid.uuid4().hex
    atomic_json(directory/'session.json',log.redact(dict(config=stored,session_id=session_id)))
    log.write('header',session_id=session_id,format='ame-traj-1',harness_version=VERSION,framework_version=__version__,
              provider=provider,model=model,base_url_host=urlsplit(base_url).hostname if base_url else None,
              caps=asdict(caps) if caps else None,price=price,confirm_on_cap=confirm_on_cap,
              prompt_hashes=[digest(p) for p in task_prompts],prompts=list(task_prompts),
              problem=context['problem_component'].name,seed=context['session'].seed,
              tools_sha256=digest(schemas(context['session'])),data_sha256=context['provenance']['data_sha256'])
    return context,log


def shell_call(directory, call):
    """Replay under a lock, execute exactly one new request, then flush it."""
    with locked(directory):
        rows = events(Path(directory)/'traj.jsonl')
        context = prepare(restored_config(directory))
        session = context['session']
        try:
            replay_tools(rows,session)
            log = Trajectory(Path(directory)/'traj.jsonl')
            call = log.redact(call)
            result = execute(session,call,log.redact)
            log.tool(session,call,result,source='shell')
            if session.closed and not any(row['type']=='exit' for row in rows):
                record = finish(context)
                log.write('exit',reason='confirmed',status=record['status'],verdict=record['verdict'])
            return result
        finally:
            close(context)
