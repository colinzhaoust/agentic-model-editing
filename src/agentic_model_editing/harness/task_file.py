"""Write instructions for a shell-using coding agent; next read persistent.py."""
import json
from dataclasses import asdict
from string import Template
from pathlib import Path
import shlex
from .protocol import schemas

ACTIONS = {'problem': 'Describe this problem: its splits, cases, pass costs and the passes that remain.',
           'evaluate': 'Score a policy on dev (or practice) from the unedited model; costs passes.',
           'commit': 'Fix the policy the referee will judge; [] means no edit.',
           'confirm': 'Run the sealed referee once on the committed policy, print its verdict and close the session.',
           'status': 'Show the passes that remain and whether a policy is committed or confirmed.',
           'items': 'List the public practice or dev items.'}
USAGE = ['## How the commands work', '',
         'Every command prints one JSON value on stdout; an error prints {"error": {...}} and exits with status 1.',
         '`ame session confirm DIR` prints the referee\'s verdict table instead of JSON.',
         'Arguments are JSON: `--json` carries a tool\'s arguments and `--policy` a policy. Each takes inline JSON',
         'or the path of a JSON file, which suits long vectors (keep such files inside DIR).',
         'Add `--save-as NAME` to `ame session call` to keep a result under a name. The reply is then',
         '{"$ref": "NAME", "summary": ...}; any later list or object argument may be {"$ref": "NAME"}, and',
         '`ame session show DIR NAME` prints the stored result in full.',
         '`ame session evaluate DIR --policy ... --reuse` is evaluate(reuse=true) below.', '']


def example(spec):
    """Choose a JSON example value from one parameter schema."""
    if 'default' in spec:
        return spec['default']
    if 'enum' in spec:
        return spec['enum'][0]
    if 'anyOf' in spec:
        return example(spec['anyOf'][0])
    return {'string':'example','integer':1,'number':1.,'array':[],'object':{},'boolean':False}.get(spec.get('type'))


def dividing_word(session):
    """A word of this problem's own practice prompts that splits them most evenly, or None."""
    import re
    from collections import Counter
    from ..chat import text_field
    items = session.problem.items_by_split['practice']
    texts = [text_field(session.problem.render(i),'last_user_message') or '' for i in items]
    counts = Counter(w for t in texts for w in set(re.findall(r'\w+',t.lower())) if w.isalpha() and len(w) > 2)
    words = sorted(w for w,n in counts.items() if n < len(texts))
    return max(words,key=lambda w:min(counts[w],len(texts)-counts[w])) if words else None


def route_example(session, names):
    """One route that runs on this problem: a zero-cost text score chooses between two leaves."""
    word = dividing_word(session)
    if word is None or not {'text.bow_score','prompt.system'} <= set(names):
        return []
    score = dict(tool='text.bow_score',args=dict(vocabulary=[word],weights=[1.],field='last_user_message'))
    policy = {'route':dict(score=score,threshold=.5,above=[dict(tool='prompt.system',args={})],below=[],missing='below')}
    return ['## Routes', '',
            'A policy is a list of edit steps, or one route. A route gives every question a score from a read step:',
            'questions scoring above `threshold` get the `above` policy and the others get `below`. [] means no',
            'edit, and a branch may itself be a route. The route supplies the prompts to the read step, so its',
            f'arguments omit `prompts`. In this example a question whose last message contains "{word}" gets the',
            'default system instruction, and every other question is left unedited:', '',
            '```sh', 'ame session evaluate DIR --policy '+shlex.quote(json.dumps(policy,sort_keys=True)), '```', '',
            'It costs two passes, one generation per branch in use; the text score is free. A read step that reads',
            'activations (probe.score, probe.linear_score) costs one more pass.', '']


def command(name, schema):
    """One runnable shell command per tool, with required arguments filled in."""
    args = {key:example(value) for key,value in schema['properties'].items() if key in schema.get('required',[])}
    if '.' in name:
        from ..registry import get
        args.update(get(name,'tool').example or {})
    if name in ('status','confirm'):
        return 'ame session '+name+' DIR'
    if name == 'items':
        return 'ame session items DIR --split dev'
    if name in ('commit','evaluate'):
        return 'ame session '+name+" DIR --policy '[]'"
    return 'ame session call DIR '+name+' --json '+shlex.quote(json.dumps(args))


def write_task_file(session, directory, problem):
    """Write budget, rules, schemas and shell examples into TASK.md."""
    lines = [f'# Model-editing task: {problem}', '',
             'Improve correctness on this problem by selecting a reversible policy from public practice and dev measurements.',
             f'Controller pass budget: {session.remaining}. Use one tool per command.',
             'Fit with practice and select with dev. Confirmation happens once and closes the session.',
             'The referee compares your edit with the unedited model, a matched placebo, and the best prompt baseline.',
             'Committing [] is allowed and scores as the unedited model. Missing controls forbid a claim.',
             'Do not read files outside DIR. Do not inspect sealed data or internal run files in DIR.',
             'Use only these session commands for experiment data. Replace DIR with this task directory.',
             'At the end, commit your chosen policy and run ame session confirm DIR.',
             'API token and dollar caps are not measured here; use the coding-agent CLI budget controls.', '']
    from ..task_description import describe
    tools = schemas(session)
    lines += USAGE + ['## This problem', '', describe(session.problem_info()), ''] + route_example(session,[t['name'] for t in tools])
    for tool in tools:
        name, schema = tool['name'],tool['input_schema']
        summary = ACTIONS.get(name) or (tool['description'].splitlines() or [''])[0]
        lines += ['## '+name,'',summary,'',json.dumps(schema,sort_keys=True),'','```sh',command(name,schema),'```','']
    Path(directory,'TASK.md').write_text('\n'.join(lines))

def prompts(problem, budget, caps, details=''):
    """Render the packaged system and task templates with experiment limits."""
    folder = Path(__file__).parent/'prompts'
    return [(folder/'system.txt').read_text(), Template((folder/'task.txt').read_text()).substitute(
        problem=problem,budget=budget,details=details,caps=json.dumps(asdict(caps),sort_keys=True))]

