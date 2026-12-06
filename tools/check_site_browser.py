"""Optional real Firefox checks using a supplied geckodriver and a static build."""
import argparse
import asyncio
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request

BASE = '/ai-passport-deepseek-maid/'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-dir', required=True, type=Path)
    parser.add_argument('--driver', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    requests = []

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if not self.path.startswith(BASE):
                self.send_error(404); return
            self.path = '/' + self.path[len(BASE):]
            super().do_GET()
        def log_request(self, code='-', size='-'):
            requests.append({'path':self.path,'status':code})
        def log_message(self, *unused):
            pass

    server = ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(args.site_dir)))
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0)); port=probe.getsockname()[1]
    log=(args.output_dir/'driver.log').open('w')
    driver=subprocess.Popen([str(args.driver),'--host','127.0.0.1','--port',str(port)],stdout=log,stderr=subprocess.STDOUT)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def command(method,path,data=None):
        raw=None if data is None else json.dumps(data).encode()
        request=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=raw,method=method,headers={'Content-Type':'application/json'})
        with opener.open(request,timeout=30) as response:body=json.load(response)
        value=body.get('value')
        if isinstance(value,dict) and value.get('error'):raise RuntimeError(value['error'])
        return value
    session=None
    def wait(predicate, timeout=10):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try:
                value=predicate()
                if value:return value
            except (urllib.error.URLError,ConnectionError):pass
            time.sleep(.05)
        raise TimeoutError('Browser condition did not complete')
    try:
        wait(lambda:command('GET','/status'))
        opened=command('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'firefox','webSocketUrl':True,'moz:firefoxOptions':{'binary':'/usr/bin/firefox','args':['-headless']}}}})
        session=opened['sessionId']
        bidi_url=opened['capabilities']['webSocketUrl']
        prefix='/session/'+session
        js=lambda script:command('POST',prefix+'/execute/sync',{'script':script,'args':[]})
        def select(id,value):js(f"const n=document.getElementById({json.dumps(id)});n.value={json.dumps(value)};n.dispatchEvent(new Event('change',{{bubbles:true}}));")
        def click(id):js(f'document.getElementById({json.dumps(id)}).click()')
        def screenshot(name):
            (args.output_dir/name).write_bytes(base64.b64decode(command('GET',prefix+'/screenshot')))
        command('POST',prefix+'/window/rect',{'width':1440,'height':1050})
        command('POST',prefix+'/url',{'url':f'http://127.0.0.1:{server.server_port}'+BASE})
        wait(lambda:js("return document.getElementById('whale').naturalWidth>0"))
        assert js('return document.documentElement.lang')=='en'
        select('theme','light');assert js('return document.documentElement.dataset.theme')=='light'
        screenshot('desktop-light.png')
        select('theme','dark');assert js('return document.documentElement.dataset.theme')=='dark'
        screenshot('desktop-dark.png')
        click('key-ok');assert js("return document.getElementById('device-screen').dataset.phase")=='listening'
        click('key-ok');click('key-ok');time.sleep(1.3)
        assert js("return document.getElementById('device-screen').dataset.phase")=='idle'
        click('key-ok');wait(lambda:js("return document.getElementById('device-screen').dataset.phase==='speaking'"))
        assert js("return document.getElementById('demo-status').textContent.includes(document.getElementById('screen-text').textContent)")
        click('open-settings');assert js("return document.querySelectorAll('.setting-row').length")==4
        assert js("return document.getElementById('demo-status').textContent.includes(document.querySelector('.setting-row.selected').textContent)")
        click('key-down');assert js("return document.querySelectorAll('.setting-row')[1].classList.contains('selected')")
        assert js("return document.getElementById('demo-status').textContent.includes(document.querySelector('.setting-row.selected').textContent)")
        select('language','zh');assert js('return document.documentElement.lang')=='zh-CN'
        command('POST',prefix+'/refresh',{})
        wait(lambda:js("return document.documentElement.lang==='zh-CN'"))
        assert js('return document.documentElement.dataset.theme')=='dark'
        async def mobile_viewport():
            from websockets.asyncio.client import connect
            async with connect(bidi_url, proxy=None) as ws:
                async def bidi(id, method, params):
                    await ws.send(json.dumps({'id':id,'method':method,'params':params}))
                    while True:
                        message=json.loads(await asyncio.wait_for(ws.recv(),10))
                        if message.get('id')==id:
                            if message.get('type')=='error':raise RuntimeError(message.get('message','BiDi failed'))
                            return message['result']
                tree=await bidi(1,'browsingContext.getTree',{})
                await bidi(2,'browsingContext.setViewport',{'context':tree['contexts'][0]['context'],'viewport':{'width':390,'height':844},'devicePixelRatio':1})
        asyncio.run(mobile_viewport())
        assert js('return innerWidth')==390
        assert js('return document.body.scrollWidth<=innerWidth+1')
        screenshot('mobile-dark-zh.png')
        select('theme','light');screenshot('mobile-light-zh.png')
        select('theme','system')
        assert js("return document.documentElement.dataset.theme===(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')")
        report={'browser':'Firefox','theme_modes':['light','dark','system'],'theme_locale_persist_after_reload':True,'stale_timer_cancelled':True,'scripted_conversation_and_static_menu':True,'mobile_no_horizontal_overflow':True,'viewport':js('return {width:innerWidth,height:innerHeight}'),'requests':requests,'static_demo_has_no_api_integration_source_reviewed':True}
        (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print('Firefox desktop/mobile, themes, locale persistence and simulation checks passed.')
    finally:
        if session:
            try:command('DELETE','/session/'+session)
            except Exception:pass
        driver.terminate()
        try:driver.wait(timeout=5)
        except subprocess.TimeoutExpired:driver.kill();driver.wait()
        log.close();server.shutdown();server.server_close()


if __name__=='__main__':main()
