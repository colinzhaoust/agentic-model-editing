"""Command-line binding for the API loop and shell sessions; next read loop.py."""
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
from .caps import Caps, PRICES
from .clients import OpenAICompatClient, AnthropicClient, ScriptedClient, Redactor
from .loop import run_agent
from .persistent import start, close, locked, shell_call, restored_config
from .trajectory import Trajectory, events, replay_tools, digest
from .task_file import write_task_file, prompts
from ..runner import prepare, finish
from ..cli import table


CAPS = [('max-steps',int,60,'stop after this many model turns'),
        ('max-dollars',float,3.,'stop when the token bill reaches this many USD; needs both prices'),
        ('max-tokens',int,None,'stop after this many input plus output tokens'),
        ('max-in-tokens',int,None,'stop after this many input tokens'),
        ('max-out-tokens',int,None,'stop after this many output tokens'),
        ('max-seconds',float,600.,'stop after this much wall-clock time'),
        ('max-format-errors',int,3,'stop after this many replies in a row that are not one valid tool call'),
        ('max-output-per-call',int,1024,'output tokens the model may write per turn'),
        ('input-price',float,None,'USD per million input tokens, for the dollar cap'),
        ('output-price',float,None,'USD per million output tokens, for the dollar cap')]
SESSION = dict(call='Call one tool, or the problem action, and print its JSON result',
               show='Print in full a result stored earlier with --save-as',
               evaluate='Score a policy on dev or practice; costs passes',
               commit='Fix the policy the referee will judge',
               confirm='Run the sealed referee once, print the verdict table and close the session',
               status='Print the passes that remain and what is committed or confirmed',
               items='Print the public practice or dev items')


def add_arguments(sub):
    """Register agent and persistent-session command trees."""
    agent = sub.add_parser('agent',help='Drive an experiment through an LLM API or replay it')
    actions = agent.add_subparsers(dest='agent_action',required=True)
    text = 'Let an LLM choose the edits through an API, under step, token and dollar caps'
    run = actions.add_parser('run',help=text,description=text)
    common(run)
    run.add_argument('--provider',choices=['openai','anthropic','litellm','scripted'],required=True,
                     help='API dialect, or scripted for a fixed list of tool calls (offline)')
    run.add_argument('--llm',help='model name at the provider (not needed for scripted)')
    run.add_argument('--base-url',help='another endpoint that speaks the provider\'s API, such as a local server')
    run.add_argument('--api-key-env',help='name of the environment variable that holds the API key')
    run.add_argument('--script',help='JSON file with the list of tool calls for --provider scripted')
    for name,typ,default,text in CAPS:
        run.add_argument('--'+name,type=typ,default=default,help=text+(f'; default {default:g}' if default is not None else ''))
    run.add_argument('--confirm-on-cap',action='store_true',help='when a cap stops the run, confirm what is committed instead of saving an unconfirmed result')
    text = 'Re-issue a recorded run\'s tool calls on a fresh session and check every result'
    replay = actions.add_parser('replay',help=text,description=text)
    replay.add_argument('directory',help='folder of a finished agent or session run')
    replay.add_argument('--fake-model',action='store_true',help='also replay the recorded model replies through the loop')
    shell = sub.add_parser('session',help='Persistent one-command-at-a-time experiment')
    actions = shell.add_subparsers(dest='session_action',required=True)
    text = 'Start a session in a fresh folder and write its task file, TASK.md'
    common(actions.add_parser('start',help=text,description=text))
    for name,text in SESSION.items():
        command = actions.add_parser(name,help=text,description=text)
        command.add_argument('directory',help='the session folder given to start as --out')
        if name == 'call':
            command.add_argument('tool',help='tool name from TASK.md, or problem')
            command.add_argument('--json',default='{}',help='the tool\'s arguments: inline JSON or the path of a JSON file')
            command.add_argument('--save-as',metavar='NAME',help='keep the result under NAME, for {"$ref": "NAME"} arguments and show')
        if name == 'show':
            command.add_argument('name',help='a name given earlier with --save-as')
        if name in ('evaluate','commit'):
            command.add_argument('--policy',required=True,help='a policy: inline JSON or the path of a JSON file')
        if name == 'evaluate':
            command.add_argument('--reuse',action='store_true',help='keep generated replies and reuse them for later routes over the same leaves')
        if name in ('evaluate','items'):
            command.add_argument('--split',choices=['practice','dev'],default='dev',help='which public split (default dev)')


def common(command):
    """Add shared problem, backend, pass budget and output options."""
    group = command.add_mutually_exclusive_group()
    group.add_argument('--problem',default=None,help='registered problem name (default toy.habit)')
    group.add_argument('--problem-file',help='problem manifest, as written by ame new problem --from-jsonl')
    command.add_argument('--model-backend',default='fake',help='fake (the toy model) or hf:LOCAL_MODEL')
    command.add_argument('--budget',type=int,default=25,help='controller pass budget (default 25)')
    command.add_argument('--seed',type=int,default=0,help='integer random seed (default 0)')
    command.add_argument('--limit',type=int,help='first N groups per split; a trial run cannot claim')
    command.add_argument('--out',required=True,help='fresh folder for the run')


def config_for(args):
    """Build the external-controller runner config from CLI flags."""
    from ..registry import model_spec
    config = dict(problem={'file':str(Path(args.problem_file).resolve())} if args.problem_file else args.problem or 'toy.habit',
                  subject=model_spec(args.model_backend),controller='external',budget=args.budget,seed=args.seed,
                  out=str(Path(args.out).resolve()),plugins=args.plugin)
    if args.limit is not None:
        config['limit'] = args.limit
    return config


def client_for(args):
    """Select a provider without importing optional adapters by default."""
    if args.provider == 'scripted':
        if not args.script:
            raise ValueError('scripted provider requires --script FILE')
        return ScriptedClient(json.loads(Path(args.script).read_text()))
    if not args.llm:
        raise ValueError('API providers require --llm MODEL')
    kwargs = {}
    if args.base_url:
        kwargs['base_url'] = args.base_url
    if args.api_key_env:
        kwargs['key_env'] = args.api_key_env
    if args.provider == 'litellm':
        from .clients_litellm import LitellmClient
        return LitellmClient(args.llm,**kwargs)
    return (OpenAICompatClient if args.provider=='openai' else AnthropicClient)(args.llm,**kwargs)


def agent_run(args):
    """Bind the framework, run the capped loop and save its final verdict."""
    caps = Caps(**{name:getattr(args,name) for name in asdict(Caps())})
    client = client_for(args)
    price = PRICES.get(client.model)
    if args.input_price is not None or args.output_price is not None:
        if args.input_price is None or args.output_price is None:
            raise ValueError('set both --input-price and --output-price (USD per million tokens)')
        price = (args.input_price,args.output_price)
    caps.validate(price)
    config = config_for(args)
    from ..runner import component_spec
    component, problem_args = component_spec(config['problem'], 'problem')
    description = (component.fn.__doc__ or 'Improve correctness on the public practice and dev examples.').strip().split('\n\n')[0]
    from ..task_description import problem_info, describe
    public_task = component.call(**problem_args)
    details = describe(problem_info(public_task, config.get('max_items_per_pass',4096),args.budget))
    task = prompts(component.name + ': ' + description,args.budget,caps,details)
    redact = Redactor(args.api_key_env)
    task = redact(task)
    with locked(args.out):
        context,log = start(redact(config),provider=args.provider,model=client.model,base_url=client.base_url,
                            caps=caps,task_prompts=task,price=price,confirm_on_cap=args.confirm_on_cap,redact=redact)
        try:
            outcome = run_agent(context['session'],client,task_prompts=task,caps=caps,price=price,log=log,
                                confirm_on_cap=args.confirm_on_cap)
            record = finish(context)
            log.write('exit',**outcome,status=record['status'],verdict=record['verdict'])
            print(table(record))
            return 1 if outcome['reason']=='provider_error' else 0
        finally:
            close(context)


def agent_replay(directory, fake_model=False):
    """Verify a fresh session against tool events or recorded model replies."""
    rows = events(Path(directory)/'traj.jsonl')
    header = rows[0]
    exits = [row for row in rows if row['type']=='exit']
    if header.get('format') != 'ame-traj-1' or len(exits) != 1:
        raise ValueError('replay needs a complete ame-traj-1 trajectory')
    final = exits[0]
    with tempfile.TemporaryDirectory(prefix='ame-replay-') as tmp:
        context = prepare(restored_config(directory,tmp))
        try:
            from .protocol import schemas
            if digest(schemas(context['session'])) != header['tools_sha256'] or [digest(p) for p in header['prompts']] != header['prompt_hashes']:
                raise ValueError('replay schema or prompt hash mismatch')
            if context['provenance']['data_sha256'] != header['data_sha256']:
                raise ValueError('replay problem hash mismatch')
            if fake_model:
                log = Trajectory(Path(tmp)/'replay.jsonl')
                client = ScriptedClient([row['reply'] for row in rows if row['type']=='model'])
                if header['caps'] is None:
                    raise ValueError('shell trajectories have no model replies')
                from .replay import RecordedClock, FailedClient
                clock = RecordedClock([0.]+[r['turn_started_seconds'] for r in rows if r['type']=='model']+[final['elapsed_seconds']])
                if final['reason'] == 'provider_error':
                    client = FailedClient(client)
                outcome = run_agent(context['session'],client,task_prompts=header['prompts'],caps=Caps(**header['caps']),
                                    price=header['price'],log=log,confirm_on_cap=header['confirm_on_cap'],output=lambda line:None,clock=clock)
                expected = [(r['call'],r['result_sha256'],r['passes_used']) for r in rows if r['type']=='tool']
                actual = [(r['call'],r['result_sha256'],r['passes_used']) for r in events(log.path) if r['type']=='tool']
                if expected != actual or outcome['reason'] != final['reason']:
                    raise ValueError('fake-model replay differs')
            else:
                replay_tools(rows,context['session'])
            record = finish(context)
            if record['verdict'] != final['verdict'] or record['status'] != final['status']:
                raise ValueError('replay verdict mismatch')
            print('Replay verified: tool result hashes, passes, status and verdict agree.')
        finally:
            close(context)
    return 0


def main(args):
    """Dispatch an API run, replay, or one persistent shell action."""
    if args.command == 'agent':
        return agent_run(args) if args.agent_action=='run' else agent_replay(args.directory,args.fake_model)
    if args.session_action == 'start':
        with locked(args.out):
            context,log = start(config_for(args))
            try:
                write_task_file(context['session'],args.out,context['problem_component'].name)
                from ..display import path_label
                print('session id: '+json.loads(Path(args.out,'session.json').read_text())['session_id']+
                      '; task: '+path_label(Path(args.out,'TASK.md')))
            finally:
                close(context)
        return 0
    result = shell_call(args.directory,session_call(args))
    if args.session_action=='confirm' and 'error' not in result:
        from ..leaf_store import read_record
        print(table(read_record(args.directory)))
    else:
        print(json.dumps(result,sort_keys=True))
    return int(isinstance(result,dict) and 'error' in result)


def session_call(args):
    """Turn one shell command into the tool call that the journal records."""
    from ..cli import json_argument
    action = args.session_action
    call = dict(name=args.tool if action=='call' else action,args={})
    if action == 'call':
        call['args'] = json_argument(args.json,'--json')
        if args.save_as:
            call['save_as'] = args.save_as
    if action == 'show':
        call['args'] = dict(name=args.name)
    if action in ('evaluate','commit'):
        call['args']['policy'] = json_argument(args.policy,'--policy',policy=True)
    if action == 'evaluate' and args.reuse:
        call['args']['reuse'] = True
    if action in ('items','evaluate'):
        call['args']['split'] = args.split
    return call
