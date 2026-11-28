import json
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLineEdit
from PySide6.QtCore import QTimer
for pet in controller.instances.values():pet.set_visible(False)
window=QWidget();layout=QVBoxLayout(window)
normal=QLineEdit();secret=None
layout.addWidget(normal);window.resize(340,140)
window.setWindowTitle('PRTS isolated keyboard fixture');window.show();window.raise_();window.activateWindow();normal.setFocus()
last=None;announced=None
def notify(action):
 global announced
 if announced==action:return
 temporary=user_dir/'ready.tmp';temporary.write_text(json.dumps(action));temporary.replace(user_dir/'ready.json');announced=action

def poll():
 global last,secret
 command=user_dir/'command.json'
 action=json.loads(command.read_bytes()) if command.exists() else 'normal'
 if action==last:
  target=secret if action=='password' else normal
  if target is not None:
   if not target.hasFocus():window.raise_();window.activateWindow();target.setFocus()
   if target.hasFocus():
    assert (target.echoMode()!=QLineEdit.EchoMode.Normal)==(action=='password')
    notify(action)
  return
 last=action
 if action=='quit':app.quit();return
 if action=='password' and secret is None:
  secret=QLineEdit();secret.setEchoMode(QLineEdit.EchoMode.Password);layout.addWidget(secret);secret.show()
 window.raise_();window.activateWindow();(secret if action=='password' else normal).setFocus()
 target=secret if action=='password' else normal
 if target.hasFocus():notify(action)
timer=QTimer();timer.timeout.connect(poll);timer.start(50);poll()

def input_count(text):
 temporary=user_dir/'input-count.tmp';temporary.write_text(json.dumps(len(text)));temporary.replace(user_dir/'input-count.json')
normal.textChanged.connect(input_count)
