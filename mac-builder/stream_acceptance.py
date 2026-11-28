"""Exercise actual streaming transport and live instance callbacks with isolated credentials."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io,json,threading,time
from prts_pets.modules.chat import client
from prts_pets.modules.chat.streaming import read_stream
from PySide6.QtCore import QEventLoop,QTimer

def settle(ms=30):
    loop=QEventLoop();QTimer.singleShot(ms,loop.quit);loop.exec()
def wait(test):
    end=time.monotonic()+8
    while not test() and time.monotonic()<end:settle()
    assert test()
def event(text,final=False):
    return ('data: '+json.dumps({'choices':[{'index':0,'delta':{'content':text},'finish_reason':'stop' if final else None}]},ensure_ascii=False)+'\n\n').encode()
first=threading.Event();release=threading.Event();requests=[]
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        row=json.loads(self.rfile.read(int(self.headers['Content-Length'])));requests.append(row)
        self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers()
        self.wfile.write(event('博士，'));self.wfile.flush();first.set();release.wait(8)
        self.wfile.write(event('你好。',True));self.wfile.flush()
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
original=client.request_completion
# Earlier regression adapters are replaced by the real transport for this check.
import importlib
importlib.reload(client)
real=client.request_completion
pet=next(iter(controller.instances.values()));page=controller.workbench.chat
provider=client.ChatProvider('custom','local-qa-placeholder','','qa',f'http://127.0.0.1:{server.server_port}/chat/completions')
controller.models.resolve=lambda:provider
pet.chat.provider_resolver=lambda:provider
try:
    assert pet._send_chat('流式验收')
    wait(lambda:first.is_set() and bool(page._previews))
    assert pet.chat_busy and pet.bubble.text=='博士，'
    assert not any(item[1]=='博士，' for item in page.history)
    assert requests[-1]['stream'] is True
    release.set();wait(lambda:not pet.chat_busy)
    assert pet.bubble.text=='博士，你好。' and not page._previews
    assert page.history[-1][1]=='博士，你好。'
    for protocol,wire in [('openai',event('半条')),('anthropic',b'data: {"type":"error"}\n\n')]:
        try:read_stream(io.BytesIO(wire),protocol,lambda _:None)
        except ValueError:pass
        else:raise AssertionError('Truncated/error stream accepted')
    rows=[]
    claude='data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"你好"}}\n\ndata: {"type":"message_stop"}\n\n'
    assert read_stream(io.BytesIO(claude.encode()),'anthropic',rows.append)=='你好' and rows==['你好']
    stale=pet.chat;before=len(page.history);stale._progress.emit(stale._generation-1,'不应显示');settle()
    assert len(page.history)==before and not page._previews
    from prts_pets.core.features import SHOW_FURNITURE
    assert not SHOW_FURNITURE
    for instance in controller.instances.values():
        for mode in ('sit','sleep'):
            instance.change_setting('mode',mode);settle();assert instance.pet.furniture is None
    (user_dir/'stream-qa.json').write_text(json.dumps({'partial_before_final':True,'history_final_only':True,'claude':True,'truncation_rejected':True,'stale_callback_ignored':True,'furniture_hidden':True}), 'utf-8')
finally:
    release.set();server.shutdown();server.server_close();client.request_completion=original
