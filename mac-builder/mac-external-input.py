import json
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLineEdit
from PySide6.QtCore import QTimer
for pet in controller.instances.values():pet.set_visible(False)
window=QWidget();layout=QVBoxLayout(window)
normal=QLineEdit();secret=None
layout.addWidget(normal);window.resize(340,140)
window.setWindowTitle('PRTS isolated keyboard fixture');window.show();window.raise_();window.activateWindow();normal.setFocus()
last=None
def poll():
 global last,secret
 command=user_dir/'command.json'
 action=json.loads(command.read_bytes()) if command.exists() else 'normal'
 if action==last:return
 last=action
 if action=='quit':app.quit();return
 if action=='password' and secret is None:
  secret=QLineEdit();secret.setEchoMode(QLineEdit.EchoMode.Password);layout.addWidget(secret)
 window.raise_();window.activateWindow();(secret if action=='password' else normal).setFocus()
 (user_dir/'ready.json').write_text(json.dumps(action))
timer=QTimer();timer.timeout.connect(poll);timer.start(50);poll()

normal.textChanged.connect(lambda text:(user_dir/'input-count.json').write_text(json.dumps(len(text))))
