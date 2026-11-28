import json,time
from pathlib import Path
from PySide6.QtCore import QDateTime,QTimer,QEventLoop
from prts_pets.modules.reminders import ReminderStore

def settle(ms=40):
    loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()
def wait(fn,seconds=5):
    end=time.monotonic()+seconds
    while not fn() and time.monotonic()<end:settle()
    assert fn(),'Reminder GUI condition timed out'

controller.update_config['repository']=''
service=controller.reminders
for existing in list(service.store.rows):service.remove(existing.id)
assert len(controller.instances)>0
first=next(iter(controller.instances.values()))
second=controller.add_pet(first.instance_id);assert second is not None
for pet in controller.instances.values():
    pet.settings.voice=False;pet.settings.bubble=False
    pet.set_visible(False)
controller.workbench.show_for(first.instance_id,'memos');settle(200)
page=controller.workbench.pages['memos']
assert page.when.dateTime().time().second()==0
page.text.setPlainText('喝杯水，休息一下')
page.when.setDateTime(QDateTime.currentDateTime().addSecs(90))
page.save.click();settle();assert len(service.store.rows)==1
item=service.store.rows[0];assert item.due%60000==0
page.edit(item);page.text.setPlainText('起来走走');page.save.click()
assert service.store.rows[0].text=='起来走走' and service.store.rows[0].id==item.id
page.remove(item.id);assert not service.store.rows
started=[];controller.alarm.player.started.connect(lambda line:started.append(line.category))
item=service.put('喝杯水，休息一下',int(time.time()*1000)+150)
wait(lambda:any(p.bubble.source=='reminder' for p in controller.instances.values()))
visible=[p for p in controller.instances.values() if p.state.visible]
assert len(visible)==1
pet=visible[0];assert pet.bubble.isVisible() and '喝杯水' in pet.bubble.text
assert not pet.settings.voice and not pet.settings.bubble
old=pet.bubble.text;pet.bubble.show_text('普通台词',source='voice');assert pet.bubble.text==old
pet._show_chat_text('提醒后继续显示的聊天回复');assert pet.pending_chat_reply is not None
wait(lambda:len(started)==3,10);assert set(started)=={'alarm'}
wait(lambda:not controller.alarm.active,2)
pet.reminder_until=time.monotonic()-1;pet.bubble.reminder_deadline=0;pet.tick()
assert pet.bubble.text=='提醒后继续显示的聊天回复' and pet.pending_chat_reply is None
assert ReminderStore(user_dir).take_due()==[]
cancel=service.put('不应出现',int(time.time()*1000)+500)
service.remove(cancel.id);settle(650);assert not service.waiting
controller.alarm.play();assert controller.alarm.active
assert controller.can_start_voice(pet.instance_id,False)
assert not controller.alarm.active
for p in controller.instances.values():
    p.reminder_until=0;p.bubble.clear(force=True)
controller.focus.perform('focus',pet.instance_id)
for _ in range(8):
    controller.focus.clock.deadline=controller.focus.clock.now()-1
    controller.focus._advance()
    assert controller.alarm.active
    assert all(p.voice.current is None for p in controller.instances.values())
    controller.alarm.stop();settle()
assert controller.focus.clock.completed==4
controller.focus.perform('stop');controller.alarm.stop()
service.put('整理明天的安排',int(time.time()*1000)+3600000)
page.render();settle(250)
controller.workbench.grab().save(str(user_dir/'memo-page.png'))
controller.save()
report={'desktop_native_window':True,'create_edit_delete':True,'hidden_reveals_exactly_one':True,'muted_role_and_disabled_ordinary_bubbles_still_remind':True,'bubble_priority':True,'three_native_alarm_pulses':len(started),'restart_no_duplicate':True,'cancel_prevents_delivery':True,'manual_voice_interrupts_alarm':True,'pomodoro_eight_transitions_use_alarm_not_role_voice':True,'original_role_settings_retained':True,'physical_listening_judgement':'not independently measured','macos_native_tested':True}
(user_dir/'qa-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print('macOS native reminder UI/audio and timer checks passed',flush=True)
app.quit()
