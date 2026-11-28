"""Use the real update page and worker with a controllable HTTP endpoint."""
from contextlib import contextmanager
import hashlib
import io
import zipfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import time
from urllib.request import Request,urlopen

from PySide6.QtCore import QEventLoop,QTimer
from prts_pets.app import controller as controller_module
from prts_pets.modules import updater

work=Path(__file__).resolve().parent
root=work.parents[1]
def package_bytes(platform='windows', version='3.2.3', extra=b'x'*524288):
    prefix='PRTS Pets/_internal/' if platform=='windows' else 'PRTS Pets.app/Contents/Resources/'
    executable='PRTS Pets/PRTS Pets.exe' if platform=='windows' else 'PRTS Pets.app/Contents/MacOS/PRTS Pets'
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as archive:
        archive.writestr(executable,b'acceptance fixture; never executed')
        archive.writestr(prefix+'app-version.json',json.dumps({'version':version}))
        archive.writestr(prefix+'fixture.bin',extra)
    return stream.getvalue()

def candidate(body, platform='windows', version='3.2.3'):
    name=f'PRTS_Pets_v{version}'+('_macOS_universal2' if platform=='macos' else '')+'.zip'
    return {'version':version,'tag':'v'+version,'file':name,'platform':platform,
            'size':len(body),'sha256':hashlib.sha256(body).hexdigest(),
            'download_url':f'https://github.com/fixture/repo/releases/download/v{version}/{name}'}

body=package_bytes(platform='macos' if sys.platform=='darwin' else 'windows',version='3.3.1',extra=b'controlled HTTP acceptance'*120000)
update=candidate(body,'macos' if sys.platform=='darwin' else 'windows',version='3.3.1')
calls=[]
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        offset=int(self.headers.get('Range','bytes=0-')[6:].split('-')[0])
        calls.append({'range':self.headers.get('Range'),'offset':offset})
        self.send_response(206 if offset else 200)
        self.send_header('Content-Length',str(len(body)-offset))
        self.send_header('ETag','"gui-acceptance"')
        if offset:self.send_header('Content-Range',f'bytes {offset}-{len(body)-1}/{len(body)}')
        self.end_headers()
        try:
            for index in range(offset,len(body),32768):
                self.wfile.write(body[index:index+32768]);self.wfile.flush();time.sleep(.012)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass

server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
server.daemon_threads=True
thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.01),daemon=True)
thread.start()
def open_fixture(request,timeout):
    assert '.zip' in request.full_url
    return urlopen(Request(f'http://127.0.0.1:{server.server_port}/package',headers=dict(request.header_items())),timeout=timeout)

def pause(ms):
    loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()

def wait_for(predicate,seconds=9):
    end=time.monotonic()+seconds
    while not predicate() and time.monotonic()<end:
        loop=QEventLoop();QTimer.singleShot(15,loop.quit);loop.exec()
    assert predicate(),'GUI operation did not finish'

def blocked_installer(prepared):
    assert prepared['archive' if sys.platform=='darwin' else 'script'].is_file()
    raise updater.UpdateError('QA：模拟安装器暂时被占用')

@contextmanager
def local_endpoints():
    original_open=updater._open_request
    original_launch=controller_module.launch_installer
    updater._open_request=open_fixture
    controller_module.launch_installer=blocked_installer
    try:yield
    finally:
        updater._open_request=original_open
        controller_module.launch_installer=original_launch

controller.update_config['repository']='' 
controller.pending_update=update
window=controller.workbench
window.offer_update(update)
controller.show_release_notes()
pause(1400)
page=window.updates
pet=next(iter(controller.instances.values()))
pulses=[]
timer=QTimer(controller)
timer.setInterval(15);timer.timeout.connect(lambda:pulses.append(time.monotonic()));timer.start()
try:
    with local_endpoints():
        page.download.click()
        worker=controller.update_worker
        assert worker is not None and page.pause.isVisible()
        controller.download_update()
        assert controller.update_worker is worker
        wait_for(lambda:page.progress.maximum()>0 and page.progress.value()>0)
        pet.change_setting('mode','idle')
        pet.bubble.show_text('下载时也可以继续操作桌宠。')
        assert pet.bubble.isVisible()
        window.grab().save(str(work/'update-progress.png'))
        page.pause.click()
        wait_for(lambda:controller.update_worker is None)
        assert page.download.text()=='继续下载' and page.download.isEnabled()
        assert '已暂停' in page.transfer_status.text()
        assert not page.pause.isVisible()
        assert not list((user_dir/'updates/v3.3.1'/('macos' if sys.platform=='darwin' else 'windows')).glob('*/*.zip'))
        page.download.click()
        wait_for(lambda:controller.update_worker is None)
        assert any(row['offset']>0 for row in calls)
        assert page.download.text()=='重试' and page.download.isEnabled()
        assert controller.pending_update is not None and not controller.closing
        count=len(calls)
        page.download.click()
        wait_for(lambda:controller.update_worker is None)
        assert len(calls)==count,'Installation retry downloaded the package again'
        window.change_appearance('theme','dark')
        pause(60)
        window.grab().save(str(work/'update-retry-dark.png'))
        window.change_appearance('theme','light')
        pause(30)
        window.grab().save(str(work/'update-retry-light.png'))
        assert len(pulses)>=10 and pet.pet.isVisible()
finally:
    timer.stop()
    server.shutdown();server.server_close();thread.join(2)

report={'normal_update_page_and_worker':True,'duplicate_click_ignored':True,
        'real_http_pause_and_resume':True,'installation_failure_can_retry_offline':True,
        'pet_and_bubble_remain_operable':True,'heartbeat_ticks':len(pulses),
        'light_and_dark_theme':True,'requests':calls}
(user_dir/'update-acceptance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
controller.pending_update=None
window.offer_update(None)
