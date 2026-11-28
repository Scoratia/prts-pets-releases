import json,time,sys
from pathlib import Path
from PySide6.QtCore import QEventLoop,QTimer,Qt
from prts_pets.ui.keyboard_caps import body_geometry
from prts_pets.modules.settings.store import SettingsStore

def settle(ms=40):
 loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()
def wait(predicate,seconds=6):
 end=time.monotonic()+seconds
 while not predicate() and time.monotonic()<end:settle()
 assert predicate(),'keyboard QA state timeout'

controller.update_config['repository']=''
service=controller.keyboard
assert service.target=='' and not service.caps
first=next(iter(controller.instances.values()));first.set_visible(True)
second=controller.add_pet(first.instance_id);assert second is not None
controller.show_settings();controller.workbench.show_page('appearance');settle(450)
page=controller.workbench.pages['appearance'];page.refresh_keyboard()
assert page.keyboard.count()==len(controller.instances)+1
assert len({page.keyboard.itemText(i) for i in range(page.keyboard.count())})==page.keyboard.count()
assert page.keyboard.itemData(page.keyboard.findData(second.instance_id))==second.instance_id
assert first.character.id==second.character.id
service.set_target(first.instance_id);settle(160)
old=service.generation
service._key.emit(old,'A');settle(50);assert service.caps
assert service.caps[-1].testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
assert service.caps[-1].windowFlags()&Qt.WindowType.WindowDoesNotAcceptFocus
assert body_geometry(first) is not None
controller.workbench.grab().save(str(user_dir/'keyboard-controls.png'))
service.caps[-1].age=.29;service.caps[-1].grab().save(str(user_dir/'keycap.png'))
service.set_target(second.instance_id);service._key.emit(old,'B');settle(30);assert not service.caps
service._key.emit(service.generation,'7');settle(40);assert len(service.caps)==1
for i in range(16):service.last_key=0;service.receive(service.generation,'A')
assert len(service.caps)<=10
second.set_visible(False);settle(160);assert not service.caps
second.set_visible(True);settle(180)
service.set_target(second.instance_id);controller.save()
assert SettingsStore(user_dir).load(controller.registry).workbench.keyboard_pet_id==second.instance_id
controller.remove_pet(second.instance_id);settle(40);assert service.target=='' and not service.caps
service.set_target(first.instance_id);settle(100)
controller.app_settings.workbench.reduced_motion=True
service._key.emit(service.generation,'0');settle(30);assert service.caps[-1].reduced
settle(550);assert not service.caps
controller.app_settings.workbench.reduced_motion=False
permission_status=service.status
service.set_target('');settle(60);assert not service.timer.isActive() and not service.caps
if service.monitor:assert not service.monitor.running
checks={'keyboard_dropdown_instance_ids':True,'duplicate_character_options_separate':True,'keyboard_stale_events_ignored':True,'keyboard_pixels_based_geometry':True,'keyboard_passthrough_no_focus':True,'keyboard_persisted_and_removal_resets':True,'keyboard_bounded_and_reduced_motion':True,'keyboard_off_releases_listener':True}
if 'report' in globals():report.update(checks);report['keyboard_visual_input']='injected Qt signal; native global input tested separately'
(user_dir/'keyboard-visual.json').write_text(json.dumps({**checks,'native_permission_status':permission_status},ensure_ascii=False),'utf-8')
print('Keyboard visual and identity acceptance completed',flush=True)
