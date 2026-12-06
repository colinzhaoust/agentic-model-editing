"""Count the prompt tokens of every GSM8K row under a chat template, for build_problem.py; next read README.md here.

This helper needs `transformers` and a tokenizer that is already on disk; it downloads nothing and loads
no model weights. A prompt is rendered as the hf backend renders it for a problem without a system text:
the chat template with a generation prompt and the problem's template arguments, then the tokenizer
without added special tokens. The count is what the backend groups prompts by when it forms batches.
"""
import argparse
import json
from pathlib import Path

try:
    from .build_problem import read_rows, user_message
except ImportError:      # run as a script from this folder
    from build_problem import read_rows, user_message


def json_argument(value):
    """Inline JSON, or the path of a JSON file."""
    return json.loads(value if value.lstrip()[:1] == '{' else Path(value).read_text(encoding='utf-8'))


def count_lengths(tokenizer, rows, template_args):
    """Map each row id to the token count of its rendered prompt."""
    lengths = {}
    for row in rows:
        messages = [dict(role='user', content=user_message(row['question']))]
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **template_args)
        lengths[row['id']] = len(tokenizer.encode(text, add_special_tokens=False))
    return lengths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--model', required=True, help='local folder that holds the tokenizer of the model to run')
    parser.add_argument('--chat-template', default='{}',
                        help='the problem-level chat-template arguments: inline JSON or a JSON file, e.g. \'{"enable_thinking": true}\'')
    parser.add_argument('--train', required=True, help='GSM8K train rows, JSON lines')
    parser.add_argument('--test', required=True, help='GSM8K test rows, JSON lines')
    parser.add_argument('--out', required=True, help='where to write the JSON object from item id to token count')
    args = parser.parse_args(argv)
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    template_args = json_argument(args.chat_template)
    lengths = {}
    for split, path in (('train', args.train), ('test', args.test)):
        lengths.update(count_lengths(tokenizer, read_rows(path, split), template_args))
    Path(args.out).write_text(json.dumps(lengths, sort_keys=True) + '\n')
    print(f'{args.out}: {len(lengths)} prompts')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
