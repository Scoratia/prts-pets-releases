import ctypes as C,json,subprocess,sys,time,os
from pathlib import Path
from PySide6.QtCore import QTimer,QEventLoop
from prts_pets.platform.keyboard_macos import Monitor
from prts_pets.modules.keyboard_motion import MAC_KEYS
def settle(ms=40):
 loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()
def wait(predicate,seconds=15):
 end=time.monotonic()+seconds
 while not predicate() and time.monotonic()<end:settle()
 assert predicate(),'Native Mac test state timed out'
native=Monitor();allowed=bool(native.cg.CGPreflightListenEventAccess() and native.ax.AXIsProcessTrusted())
result={'architecture':__import__('platform').machine(),'native_global_input_tested':False,'permission_available':allowed}
if allowed:
 diagnostics={'guard_calls':0,'guard_blocked':0}
 original_guard=Monitor._protected
 def watched(self,*args):
  diagnostics['guard_calls']+=1;value=original_guard(self,*args);diagnostics['guard_blocked']+=int(value)
  self.qa_last_args=args
  if diagnostics['guard_calls']==1:
   el=C.c_void_p();role=C.c_void_p()
   try:
    diagnostics['focused_error']=self.ax.AXUIElementCopyAttributeValue(args[0],args[1],C.byref(el))
    if el:diagnostics['subrole_error']=self.ax.AXUIElementCopyAttributeValue(el,args[2],C.byref(role))
    if role:
     self.cf.CFStringGetCString.argtypes=[C.c_void_p,C.c_char_p,C.c_long,C.c_uint32]
     buffer=C.create_string_buffer(128);self.cf.CFStringGetCString(role,buffer,128,0x08000100)
     diagnostics['subrole']=buffer.value.decode('utf-8')
   finally:
    if role:self.cf.CFRelease(role)
    if el:self.cf.CFRelease(el)
  return value
 Monitor._protected=watched
 service=controller.keyboard;service.set_target(next(iter(controller.instances)));settle(200)
 child_profile=Path(os.environ['PRTS_KEYBOARD_FIXTURE']);script=Path(__file__).with_name('mac-external-input.py')
 child=subprocess.Popen([sys.executable,'--user-data',str(child_profile),'--qa-script',str(script),'--smoke-seconds','180'])
 cg=native.cg;ax=native.ax;cf=native.cf
 cg.CGEventCreateKeyboardEvent.argtypes=[C.c_void_p,C.c_uint16,C.c_bool];cg.CGEventCreateKeyboardEvent.restype=C.c_void_p
 cg.CGEventPost.argtypes=[C.c_uint32,C.c_void_p]
 cg.CGEventSetFlags.argtypes=[C.c_void_p,C.c_uint64]
 ax.AXUIElementGetPid.argtypes=[C.c_void_p,C.POINTER(C.c_int)]
 system=ax.AXUIElementCreateSystemWide();key=native._string('AXFocusedUIElement')
 def owns_focus():
  element=C.c_void_p();pid=C.c_int()
  try:
   return not ax.AXUIElementCopyAttributeValue(system,key,C.byref(element)) and element and not ax.AXUIElementGetPid(element,C.byref(pid)) and pid.value==child.pid
  finally:
   if element:cf.CFRelease(element)
 def send(code):
  assert owns_focus(),'Refuse to inject into any other application'
  for down in (True,False):
   event=cg.CGEventCreateKeyboardEvent(None,code,down);assert event
   try:cg.CGEventSetFlags(event,0);cg.CGEventPost(0,event)
   finally:cf.CFRelease(event)
  settle(110)
 labels=set();received=[]
 def observe(token,label):
  if token==service.generation:labels.add(label);received.append(1)
 service._key.connect(observe)
 try:
  wait(lambda:(child_profile/'ready.json').exists());wait(owns_focus)
  assert service.monitor.running
  for code in MAC_KEYS:send(code)
  diagnostics['guard_outside_callback']=original_guard(service.monitor,*service.monitor.qa_last_args) if hasattr(service.monitor,'qa_last_args') else None
  diagnostics.update(distinct_labels=len(labels),status=service.status,secure_input=bool(native.hit.IsSecureEventInputEnabled()),fixture_char_count=json.loads((child_profile/'input-count.json').read_bytes()) if (child_profile/'input-count.json').exists() else 0)
  print('Native input diagnostics '+json.dumps(diagnostics),flush=True)
  assert len(labels)==36,diagnostics
  assert service.caps and owns_focus()
  temporary=child_profile/'command.tmp';temporary.write_text(json.dumps('password'));temporary.replace(child_profile/'command.json')
  wait(lambda:json.loads((child_profile/'ready.json').read_bytes())=='password');settle(250);wait(owns_focus)
  received.clear();send(0);settle(160);assert not received,'Secure field emitted a keycap'
  service.set_target('');assert not service.monitor.running
  result.update(native_global_input_tested=True,cross_process_keyboard_injection=True,distinct_labels=36,password_suppressed=True,no_focus_theft=True,off_released_tap=True)
 finally:
  service.set_target('');cf.CFRelease(system);cf.CFRelease(key)
  temporary=child_profile/'command.tmp';temporary.write_text(json.dumps('quit'));temporary.replace(child_profile/'command.json')
  try:child.wait(timeout=10)
  except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=10)
else:result['limitation']='Input Monitoring or Accessibility unavailable on this runner'
(user_dir/'mac-native-keyboard.json').write_text(json.dumps(result))
print('Native Mac keyboard acceptance '+json.dumps(result),flush=True)
app.quit()
