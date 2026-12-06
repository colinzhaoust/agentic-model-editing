"""Validate chat inputs and select observable text; next read backends/hf.py."""
import copy


def messages_of(prompt):
    """Copy a string or message list, rejecting malformed roles and content."""
    if isinstance(prompt, str):
        return [dict(role='user', content=prompt)]
    if not isinstance(prompt, list) or not prompt:
        raise ValueError('prompt must be text or a nonempty message list')
    for message in prompt:
        if (not isinstance(message, dict) or set(message) != {'role', 'content'} or
                message['role'] not in ('system', 'user', 'assistant') or
                not isinstance(message['content'], str)):
            raise ValueError('messages require role and text content')
    return copy.deepcopy(prompt)


def text_field(value, field='last_user_message'):
    """Select text only. turn2_body removes the last double-newline Question: block."""
    if hasattr(value, 'data'):
        if field in value.data:
            return value.data[field]
        value = value.messages or value.data.get('messages') or value.data.get('prompt', '')
    if isinstance(value, dict):
        if field in value:
            return value[field]
        value = value.get('messages') or value.get('prompt', '')
    if field not in ('last_user_message', 'turn2_body', 'first_reply'):
        raise ValueError('unknown text field: ' + field)
    if isinstance(value, str):
        text = value if field != 'first_reply' else None
    else:
        messages = messages_of(value)
        selected = [m['content'] for m in messages if m['role'] == ('assistant' if field == 'first_reply' else 'user')]
        text = (selected[0] if field == 'first_reply' else selected[-1]) if selected else None
    return text.rsplit('\n\nQuestion:', 1)[0] if text is not None and field == 'turn2_body' else text
