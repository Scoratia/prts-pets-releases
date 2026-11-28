from prts_pets.platform.keyboard_macos import Monitor
import threading
native=Monitor();statuses=[];events=[]
native.start(events.append,statuses.append)
settle(450)
allowed=bool(native.cg.CGPreflightListenEventAccess() and native.ax.AXIsProcessTrusted())
if not allowed:assert statuses and statuses[-1]=='请允许输入监控与辅助功能' and not native.running
else:assert native.running and statuses and statuses[-1]==''
native.stop();assert not native.running
report.update(keyboard_native_frameworks=True,keyboard_native_permission_path=True,keyboard_native_cleanup=True)
report['keyboard_global_authorized']='available' if allowed else 'permission_required'
