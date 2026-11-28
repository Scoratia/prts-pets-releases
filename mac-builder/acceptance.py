"""Native GUI verification with a local model stub and isolated settings."""
import json
import platform
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace

from PySide6.QtCore import QEvent, QEventLoop, QPointF, QTimer, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QAbstractButton, QLabel, QSlider

from prts_pets.version import __version__
from prts_pets.modules.chat import client
from prts_pets.modules.chat.group import SKIP_REPLY
from prts_pets.ui.elastic import ElasticButton, ElasticToolButton, Spring
from prts_pets.ui.elastic_slider import ElasticSlider
from prts_pets.ui.workbench_home import RolePicker, Switch
from prts_pets.ui.workbench_services import AddModelDialog


def settle(ms=30):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait_for(predicate, limit=8):
    end = monotonic() + limit
    while not predicate() and monotonic() < end:
        settle()
    assert predicate(), {'reason': 'Timed out waiting for native GUI state',
        'sliders': [(control.accessibleName(), control.travel.value, control.travel.target,
                     control.travel.velocity, control.isSliderDown())
                    for control in window.findChildren(ElasticSlider)]}


def pointer(widget, kind, point):
    point = QPointF(point)
    button = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove else Qt.MouseButton.LeftButton
    held = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton
    event = QMouseEvent(kind, point, widget.mapToGlobal(point), button, held, Qt.KeyboardModifier.NoModifier)
    app.sendEvent(widget, event)


window = controller.workbench
controller.update_config['repository'] = ''
controller.show_settings('pet-1')
settle(650)
assert __version__ == '3.3.1' and app.applicationVersion() == __version__
assert controller.update_config['release_notes'][0]['version'] == __version__
assert len(controller.instances) == 1
pet = controller.instances['pet-1']
window.home.add.click()
wait_for(lambda: len(controller.instances) == 2)
other = next(item for item in controller.instances.values() if item is not pet)
other.change_setting('character', 'rafiela')
wait_for(lambda: other.character.id == 'rafiela' and not other.pending_skin)
assert pet.character.id == 'wisadel'
card = window.home.cards[pet.instance_id]
assert all(isinstance(item, ElasticSlider) for item in window.findChildren(QSlider))
unexpected = [(type(item).__name__, item.objectName(), item.accessibleName())
              for item in window.findChildren(QAbstractButton)
              if not isinstance(item, (ElasticButton, ElasticToolButton, Switch))]
assert not unexpected, unexpected
control = card.modes['idle']
center = control.rect().center()
pointer(control, QEvent.Type.MouseButtonPress, center)
settle(90)
wait_for(lambda: control.feedback.press.value > .4)
assert control.feedback.press.value > .4
window.grab().save(str(user_dir / 'pressed.png'))
pointer(control, QEvent.Type.MouseMove, QPointF(control.width() - 2, 15))
settle(40)
wait_for(lambda: control.feedback.x.value > 0)
assert control.feedback.x.value > 0
pointer(control, QEvent.Type.MouseButtonRelease, center)
wait_for(lambda: abs(control.feedback.press.value) < .001 and not control.feedback.press.timer.isActive())
assert abs(control.feedback.press.value) < .001 and not control.feedback.press.timer.isActive()

slider = card.liveliness_slider
pointer(slider, QEvent.Type.MouseButtonPress, QPointF(slider._anchor(), slider.height() / 2))
pointer(slider, QEvent.Type.MouseMove, QPointF(slider.width() + 80, slider.height() / 2))
settle(120)
wait_for(lambda: pet.settings.liveliness == 100 and slider.travel.value > 1)
assert pet.settings.liveliness == 100 and slider.travel.value > 1
window.grab().save(str(user_dir / 'slider-pull.png'))
pointer(slider, QEvent.Type.MouseButtonRelease, QPointF(slider.width() + 80, slider.height() / 2))
wait_for(lambda: slider.travel.value == 0 and not slider.travel.timer.isActive())
assert slider.travel.value == 0 and not slider.travel.timer.isActive()
app.sendEvent(slider, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Home, Qt.KeyboardModifier.NoModifier))
assert pet.settings.liveliness == 0
app.sendEvent(slider, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_End, Qt.KeyboardModifier.NoModifier))
assert pet.settings.liveliness == 100

toggle = card.toggles['bubble']
before = toggle.isChecked()
toggle.click()
settle(65)
assert toggle.isChecked() != before and 0 < toggle.spring.value < 1
wait_for(lambda: toggle.spring.value == float(toggle.isChecked()) and not toggle.spring.timer.isActive())
assert toggle.spring.value == float(toggle.isChecked())
toggle.click()
wait_for(lambda: toggle.spring.value == float(toggle.isChecked()) and not toggle.spring.timer.isActive())
window.grab().save(str(user_dir / 'home.png'))

window.show_page('appearance')
settle(400)
appearance = window.pages['appearance']
assert isinstance(appearance.slider, ElasticSlider)
window.change_appearance('reduced_motion', True)
appearance.motion.set_state(True)
appearance.slider.travel.value = 8
appearance.slider.travel.aim(0)
assert appearance.slider.travel.value == 0 and not appearance.slider.travel.timer.isActive()
appearance.startup.click()
assert appearance.startup.spring.value == float(appearance.startup.isChecked())
window.change_appearance('reduced_motion', False)
appearance.motion.set_state(False)
window.grab().save(str(user_dir / 'appearance.png'))

window.show_page('resources')
settle(400)
bar = window.downloads.list.verticalScrollBar()
assert bar.maximum() > 0
thumb = bar._thumb().center()
pointer(bar, QEvent.Type.MouseButtonPress, thumb)
pointer(bar, QEvent.Type.MouseMove, QPointF(thumb.x(), thumb.y() + 120))
settle(80)
assert bar.value() > 0
pointer(bar, QEvent.Type.MouseButtonRelease, QPointF(thumb.x(), thumb.y() + 120))
wait_for(lambda: not bar.feedback.press.timer.isActive())
assert not bar.feedback.press.timer.isActive()

picker = RolePicker(window, pet.character.id)
picker.show()
settle(120)
assert isinstance(picker.choose, ElasticButton)
picker.search.setText('维什戴尔')
assert picker.filter.rowCount() > 0
picker.reject()
picker.deleteLater()
dialog = AddModelDialog(window)
dialog.show()
settle(120)
assert all(isinstance(control, (ElasticButton, ElasticToolButton))
           for control in dialog.findChildren(QAbstractButton))
dialog.reject()
dialog.deleteLater()

import runpy
from pathlib import Path
chat_scope = runpy.run_path(str(Path(__file__).with_name('chat_acceptance.py')),
                            init_globals={'controller': controller, 'app': app, 'user_dir': user_dir})
group_calls = [task for task in chat_scope['calls'] if task['kind'] != 'private']
chat_checks = chat_scope['report']
assert all(chat_checks.values())
window.grab().save(str(user_dir / 'chat.png'))

update_scope=runpy.run_path(str(Path(__file__).with_name('update_acceptance.py')),
                               init_globals={'controller':controller,'app':app,'user_dir':user_dir})
update_report=update_scope['report']
update_checks={
    'update_pause_resume':update_report['real_http_pause_and_resume'],
    'update_duplicate_ignored':update_report['duplicate_click_ignored'],
    'update_offline_retry':update_report['installation_failure_can_retry_offline'],
    'update_pet_operable':update_report['pet_and_bubble_remain_operable'],
}
assert all(update_checks.values())

runpy.run_path(str(Path(__file__).with_name('feedback_acceptance.py')), init_globals={'controller':controller,'app':app,'user_dir':user_dir})

runpy.run_path(str(Path(__file__).with_name('stream_acceptance.py')),init_globals={'controller':controller,'app':app,'user_dir':user_dir})

window.show_page('home')
window.home.batch_edit.click()
window.home.batch_options.select.click()
settle(120)
selection = window.home.selection
rect = selection.visualRect(selection.model().index(0, 0))
pointer(selection.viewport(), QEvent.Type.MouseButtonPress, rect.center())
settle(80)
pointer(selection.viewport(), QEvent.Type.MouseButtonRelease, rect.center())
settle(700)
assert selection.selected_pets()
for control in window.findChildren(QAbstractButton):
    feedback = getattr(control, 'feedback', None)
    if feedback is not None:
        assert not feedback.press.timer.isActive(), control.accessibleName()
report = {'controls_and_endpoint_feedback': True, 'keyboard_controls': True, 'scrollbar': True,
          'switch_and_reduce_motion': True, 'dialogs_and_card_selection': True,
          'shared_group_memory': True, 'private_memory_isolation': True,
          'activity_driven_replies': True, 'silent_unsuitable_reply': True,
          'group_requests': len(group_calls), 'profile': str(user_dir)}
report.update(feedback_submission_and_retry=True,streaming_verified=True,furniture_hidden=True)
report.update(chat_checks)
report.update(update_checks)
candidate=next(iter(controller.instances.values()))
settle(250)
assert candidate.state.visible, 'Recovery test requires an intended-visible pet'
was_running=candidate.timer.isActive();candidate.timer.stop()
candidate.pet.hide();settle(30)
focus_before=app.focusWindow()
candidate.next_visibility_check=0;candidate.tick();settle(150)
flags={'state_visible':candidate.state.visible,'widget_visible':candidate.pet.isVisible(),
       'focus_preserved':app.focusWindow() is focus_before,'qt_active_flag':candidate.pet.isActiveWindow()}
print('Window recovery diagnostics '+json.dumps(flags),flush=True)
assert flags['widget_visible'] and flags['focus_preserved'],flags
candidate.set_visible(False);candidate.next_visibility_check=0;candidate.tick();settle(100)
assert not candidate.pet.isVisible()
focus_before=app.focusWindow()
candidate.set_visible(True);candidate.next_visibility_check=0;candidate.tick();settle(100)
assert candidate.pet.isVisible() and app.focusWindow() is focus_before
if was_running:candidate.timer.start()
report.update(unexpected_window_recovered=True,intentional_hide_preserved=True,recovery_without_focus=True)
report.update(version=__version__, architecture=platform.machine())
(user_dir / 'acceptance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
print(json.dumps(report, ensure_ascii=False), flush=True)
exec((Path(__file__).parent / 'voice_acceptance.py').read_text('utf-8'), globals())
(user_dir / 'acceptance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
exec((Path(__file__).parent / 'keyboard_visual_qa.py').read_text('utf-8'), globals())
exec((Path(__file__).parent / 'keyboard-fan-qa.py').read_text('utf-8'), globals())
report.update(keyboard_fan_and_two_phases=True)
if platform.system()=='Darwin':exec((Path(__file__).parent / 'keyboard_macos_qa.py').read_text('utf-8'), globals())
(user_dir / 'acceptance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
memo_result=runpy.run_path(str(Path(__file__).with_name('memo_acceptance.py')),init_globals={'controller':controller,'app':app,'user_dir':user_dir})
memo_check=json.loads((user_dir/'qa-result.json').read_bytes())
assert memo_check['three_native_alarm_pulses']==3
report['reminders_native']=memo_check
(user_dir/'acceptance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
app.quit()
