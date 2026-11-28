"""Exercise reply routing through the actual chat page and PetInstance callbacks."""
import json
from time import monotonic

from PySide6.QtCore import QEventLoop, QTimer
from prts_pets.modules.chat import client
from prts_pets.modules.chat.group import SKIP_REPLY


def settle():
    loop = QEventLoop()
    QTimer.singleShot(25, loop.quit)
    loop.exec()


def wait_for(predicate):
    deadline = monotonic() + 8
    while not predicate() and monotonic() < deadline:
        settle()
    assert predicate()


controller.update_config['repository'] = ''
window = controller.workbench
page = window.chat
a, b = tuple(controller.instances.values())
assert (a.character.id, b.character.id) == ('wisadel', 'rafiela')
a.change_setting('liveliness', 0)
b.change_setting('liveliness', 100)
controller.show_settings(a.instance_id)
window.show_page('chat')
calls = []


def completion(_key, messages, **options):
    try:
        task = json.loads(messages[-1]['content'])
    except json.JSONDecodeError:
        calls.append({'kind': 'private'})
        return '私信已收到。'
    calls.append(task)
    assert 'QA私信暗号' not in str(messages)
    history = json.loads(messages[1]['content'])
    assert history['kind'] == 'group_history'
    if task['kind'] == 'doctor_turn' and '互相' in task['text']:
        assert any(entry['speaker_id'] == 'doctor' and entry['text'] == '分别问候博士'
                   for entry in history['messages'])
    if task['kind'] == 'doctor_turn':
        assert task['speaker_id'] == 'doctor'
        if task['responding_character_id'] == 'wisadel':
            return ('羽毛笔，你午饭吃过了吗？' if ('互相' in task['text'] or '跳过' in task['text'])
                    else '博士，你午饭吃过了吗？')
        return '博士，下午好。'
    target = task['target_message']
    assert target['speaker_id'] == 'wisadel' and target['question_to'] == ['rafiela']
    assert task['responding_character_id'] == 'rafiela'
    if '跳过' in task['original_doctor_message']['text']:
        return SKIP_REPLY
    return '谢谢关心，我们待会一起去吧。'


controller.models.resolve = lambda: client.ChatProvider('custom', 'local-qa-only', '', 'qa', 'https://example.invalid')
client.request_completion = completion
page.group.rng.random = lambda: 0.0
page.group.rng.choice = lambda candidates: candidates[-1]
assert a._send_chat('QA私信暗号')
wait_for(lambda: not a.chat_busy)
private = list(a.chat._history)
page.input.setText('分别问候博士')
page.send.click()
wait_for(lambda: not page.group.busy)
assert len(calls) == 3 and not any(row.get('kind') == 'character_reply_opportunity' for row in calls)
assert page.group.history[1].question_to == ('doctor',)
assert a.chat._history == private
page.input.setText('你们也可以互相打招呼')
page.send.click()
wait_for(lambda: not page.group.busy)
assert len(calls) == 6
assert calls[-1]['kind'] == 'character_reply_opportunity'
assert page.group.history[-1].character == 'rafiela' and page.group.history[-1].reply_to == 'wisadel'
assert '谢谢关心' in (b.bubble.text or '')
assert not any('question_to' in entry[1] or 'speaker_id' in entry[1] for entry in page.history)
assert len([entry for entry in page.history if entry[0] == 'reply' and not entry[-1]]) == 5
page.input.setText('请跳过这次不合适的接话')
page.send.click()
wait_for(lambda: not page.group.busy)
assert len(calls) == 9
assert not any(SKIP_REPLY in entry[1] for entry in page.history)
assert SKIP_REPLY not in (b.bubble.text or '')
assert controller.registry.characters['eyjafjalla'].doctor_titles == ('前辈',)
assert controller.registry.characters['eyjafjalla_alter'].doctor_titles == ('前辈',)
report = {'doctor_questions_not_reassigned': True, 'directed_character_reply': True,
          'private_context_isolated': True, 'normal_ui_and_callbacks': True}
(user_dir / 'acceptance.json').write_text(json.dumps(report, indent=2), 'utf-8')
print(json.dumps(report), flush=True)
