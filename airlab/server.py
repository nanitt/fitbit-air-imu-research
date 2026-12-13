import asyncio,json,secrets,time,os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse,Response,JSONResponse
from fastapi.staticfiles import StaticFiles
from .storage import Recorder,ROOT
from .transport import CoreBluetoothTransport,SyntheticTransport,GET_PATHS
from .experiments import ExperimentRunner,PLANS
from .analysis import summarize,byte_diff,repeatability
from .protocol import protobuf,coap

class Controller:
    def __init__(self):
        self.r=Recorder();self.transport=CoreBluetoothTransport(self.r);self.operation=asyncio.Lock();self.runner=ExperimentRunner(self);self.report=None;self.haptics_enabled=False
    def state(self):
        t=self.transport
        if isinstance(t,CoreBluetoothTransport) and t.ex and t.secure and not t.lib.gg_explorer_is_connected(t.ex):
            t.secure=False;self.r.emit('protocol',message='DTLS session lost; passive GATT may remain connected')
        return {'session':self.r.session,'mode':self.r.mode,'connected':self.transport.connected,'secure':self.transport.secure,'info':self.transport.info,
                'services':self.transport.services,'subscriptions':list(self.transport.subscriptions),'experiment':self.runner.status,'plans':PLANS,'paths':GET_PATHS,
                'haptics_enabled':self.haptics_enabled,'haptic_fault':self.transport.haptic_fault,'last_id':self.r.sequence,'monotonic':time.monotonic(),
                'sensors':{'acceleration':'Unverified / inaccessible','angular_velocity':'Unverified / inaccessible','orientation':'Unavailable','wrist_angles':'Unavailable: requires adjacent segment reference'}}

c=Controller();TOKEN=secrets.token_urlsafe(32)
@asynccontextmanager
async def lifespan(app):
    yield
    await c.runner.stop()
    async with c.operation:await c.transport.disconnect()
    c.r.file.close()
app=FastAPI(title='AirLab',lifespan=lifespan,docs_url=None,redoc_url=None)
@app.middleware('http')
async def local_only(req:Request,call_next):
    if req.headers.get('host','').split(':')[0] not in ('127.0.0.1','localhost','testserver'):return JSONResponse({'detail':'Local host only'},403)
    if req.method not in ('GET','HEAD'):
        if req.headers.get('x-airlab-token')!=TOKEN:return JSONResponse({'detail':'Missing local session token'},403)
        origin=req.headers.get('origin')
        if origin and origin not in ('http://127.0.0.1:8766','http://localhost:8766','http://testserver'):return JSONResponse({'detail':'Cross-origin request refused'},403)
    response=await call_next(req);response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    return response
@app.get('/')
async def index():return FileResponse(ROOT/'static/index.html')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/api/state')
async def state():return {**c.state(),'token':TOKEN}
@app.get('/api/events')
async def events(after:int=0):
    es=list(c.r.events);return {'events':[e for e in es if e['id']>after],'memory_gap':bool(es and after and after<es[0]['id']-1),'last_id':c.r.sequence}
@app.get('/api/analysis')
async def analysis():return summarize(c.r.all_events())
@app.get('/api/report')
async def report():return c.report
@app.get('/api/notebook')
async def notebook():
    return [json.loads(p.read_text()) for p in sorted(c.r.root.glob('*/note-*.json'))]
@app.get('/api/export/{fmt}')
async def export(fmt:str):
    try:data,mime=c.r.export(fmt)
    except ValueError as e:raise HTTPException(400,str(e))
    return Response(data,media_type=mime,headers={'Content-Disposition':f'attachment; filename="airlab-{c.r.session}.{fmt}"'})
@app.get('/api/reports')
async def reports():return [json.loads(p.read_text()) for p in sorted(c.r.root.glob('*/experiment-*.json'))]
@app.post('/api/action')
async def action(req:Request):
    if int(req.headers.get('content-length',0))>65536:raise HTTPException(413,'Request too large')
    b=await req.json();op=b.get('op')
    try:
        if op=='stop_experiment':await c.runner.stop();return {'ok':True}
        if op=='marker':return c.r.emit('marker',label=str(b.get('label',''))[:200],note='Manual marker: includes human reaction delay')
        if op=='note':
            fields=('name','hypothesis','method','raw_results','interpretation','confidence','next_steps','sources')
            note={k:str(b.get(k,''))[:10000] for k in fields};note.update(utc=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),firmware=c.transport.info.get('firmware','unverified'),session=c.r.session,source=c.r.mode)
            c.r.save_json('note-'+secrets.token_hex(6)+'.json',note);return {'ok':True}
        if op=='decode':
            raw=bytes.fromhex(b.get('hex',''))
            if b.get('format')=='protobuf':return protobuf(raw)
            if b.get('format')=='coap':return coap(raw)
            if b.get('format')=='cbor':
                import cbor2,io
                stream=io.BytesIO(raw);value=cbor2.load(stream)
                if stream.read():raise ValueError('Trailing CBOR bytes')
                return {'diagnostic':repr(value),'schema':'CBOR syntax only; no Fitbit mapping established'}
            raise ValueError('Select protobuf, coap or cbor')
        if op=='diff':return byte_diff(bytes.fromhex(b.get('a','')),bytes.fromhex(b.get('b','')))
        if op=='repeatability':
            rs=[json.loads(p.read_text())['analysis'] for p in c.r.root.glob('*/experiment-*.json') if json.loads(p.read_text())['source']==c.r.mode];return repeatability(rs)
        if op=='start_experiment':return await c.runner.start(b['key'],int(b.get('repeats',1)),bool(b.get('exercise_confirmed')),c.haptics_enabled)
        async with c.operation:
            running=c.runner.task and not c.runner.task.done()
            if running and op not in ('rssi',):raise ValueError('Stop the experiment before changing connection or issuing manual requests')
            if op=='mode':
                if c.transport.connected:raise ValueError('Disconnect before changing mode')
                if b.get('mode') not in ('hardware','synthetic'):raise ValueError('Choose hardware or synthetic')
                await c.transport.disconnect();c.r.start_session(b['mode']);c.transport=(SyntheticTransport if b['mode']=='synthetic' else CoreBluetoothTransport)(c.r);c.haptics_enabled=False;c.report=None;c.runner.status={'state':'idle'};return c.state()
            if op=='scan':return await c.transport.scan()
            if op=='connect':
                if c.r.mode=='offline':raise ValueError('Select Hardware mode or Synthetic fixtures first')
                if c.transport.connected:raise ValueError('Disconnect first')
                await c.transport.connect(b['id']);return c.state()
            if op=='disconnect':await c.transport.disconnect();c.haptics_enabled=False;return c.state()
            if op=='secure':await c.transport.open_secure();return c.state()
            if op=='secure_plain':await c.transport.open_secure(skip_link_encryption=True);return c.state()
            if op=='read':return await c.transport.read(b['characteristic'])
            if op=='write':return await c.transport.write(b['characteristic'],b['data'],b.get('response'))
            if op=='subscribe':await c.transport.subscribe(b['characteristic'],bool(b.get('enabled',True)));return c.state()
            if op=='rssi':return {'rssi':await c.transport.rssi()}
            if op=='request':
                result=await c.transport.request(b['path']);return {k:v for k,v in result.items() if k!='payload'}|{'hex':result['payload'].hex()}
            if op=='md_scan':
                return await c.transport.md_scan(b.get('start',0),b.get('count',64))
            if op=='arm_haptics':c.haptics_enabled=bool(b.get('enabled'));return {'enabled':c.haptics_enabled}
            if op=='haptic':
                if not c.haptics_enabled:raise ValueError('Enable known haptic setting operation first')
                return await c.transport.haptic(int(b.get('count',1)),float(b.get('spacing',.8)))
            if op=='new_session':
                if c.transport.connected:raise ValueError('Disconnect before starting a new capture session')
                c.r.start_session(c.r.mode);c.report=None;c.runner.status={'state':'idle'};return c.state()
            raise ValueError('Unknown action')
    except (ValueError,RuntimeError,TimeoutError,KeyError) as e:
        c.r.emit('error',message=f'{type(e).__name__}: {e}');raise HTTPException(400,str(e))
    except Exception as e:
        c.r.emit('error',message=f'{type(e).__name__}: {e}');raise HTTPException(500,f'{type(e).__name__}: {e}')
