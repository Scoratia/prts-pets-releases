"""Actual application check, using fake delivery to avoid sending user data."""
import json
from pathlib import Path
import time

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QLineEdit, QPlainTextEdit, QPushButton
from prts_pets.modules import feedback

output = user_dir
controller.update_config['repository'] = ''
window = controller.workbench
controller.show_settings()
window.show_page('contact')
def settle(ms=80):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()
settle(950)
page = window.pages['contact']
message = page.findChild(QPlainTextEdit, 'feedbackDraft')
contact = page.findChild(QLineEdit, 'feedbackContact')
send = page.findChild(QPushButton, 'submitFeedback')
assert not send.isEnabled()
assert page.findChild(QPushButton, 'openPromotionSite').isVisible()
calls = []
original = feedback.submit_feedback
def delivery(text, address, identifier):
    calls.append((text, address, identifier))
    time.sleep(.3)
    if len(calls) == 1:
        raise feedback.FeedbackError('网络连接失败，请重试；填写的内容已保留。')
feedback.submit_feedback = delivery
try:
    message.setPlainText('验收用反馈\n第二行')
    contact.setText('test@example.invalid')
    send.click(); send.click()
    assert window.feedback_client.busy and not send.isEnabled()
    assert message.isReadOnly() and contact.isReadOnly()
    # The GUI continues to process timers and page switches during network I/O.
    window.show_page('appearance'); settle(50)
    assert window.page == 'appearance' and window.feedback_client.busy
    window.show_page('contact'); settle(400)
    assert len(calls) == 1 and send.text() == '重试提交'
    assert message.toPlainText() == '验收用反馈\n第二行'
    assert contact.text() == 'test@example.invalid'
    send.click(); settle(450)
    assert len(calls) == 2 and calls[0] == calls[1]
    assert not message.toPlainText() and not contact.text()
    assert '已提交' in window.feedback_message.text()
    message.setPlainText('x' * 4001); send.click(); settle()
    assert len(calls) == 2 and '4000' in window.feedback_message.text()
    assert message.toPlainText() == 'x' * 4001
finally:
    feedback.submit_feedback = original
message.clear(); contact.clear(); window.set_message('contact', '')
window.change_appearance('theme', 'light'); settle()
window.grab().save(str(output / 'contact-light.png'))
window.change_appearance('theme', 'dark'); settle()
window.grab().save(str(output / 'contact-dark.png'))
(output / 'acceptance.json').write_text(json.dumps({
    'independent_actual_application_start': True, 'background_gui_operable': True,
    'failure_preserves_draft_and_contact': True, 'retry_same_id_deduplicates': True,
    'verified_success_clears_form': True, 'duplicate_click_suppressed': True,
    'oversized_input_kept_and_not_submitted': True, 'light_and_dark_screenshots': True,
    'delivery_mocked_no_user_content_sent': True}, indent=2), 'utf-8')

