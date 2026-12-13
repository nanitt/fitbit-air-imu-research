import csv,io,json,os,time,uuid,hashlib,struct
from datetime import datetime,timezone
from pathlib import Path
from collections import deque
from .protocol import preview

ROOT=Path(__file__).resolve().parents[1]
class Recorder:
    def __init__(self,root=None):
        self.root=Path(root or ROOT/'captures');self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.events=deque(maxlen=10000);self.sequence=0;self.phase='unlabelled';self.mode='offline';self.session=None;self.file=None
        self.salt=os.urandom(32);self.metadata={};self.start_session('offline')
    def pseudonym(self,value):return hashlib.sha256(self.salt+value.encode()).hexdigest()[:12]
    def start_session(self,mode):
        if self.file:self.file.close()
        self.mode=mode;self.session=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8]
        self.directory=self.root/self.session;self.directory.mkdir(mode=0o700);self.events.clear();self.phase='unlabelled';self.metadata={'mode':mode,'firmware':'unverified','session':self.session};self.salt=os.urandom(32)
        self.file=(self.directory/'events.jsonl').open('a');os.chmod(self.directory/'events.jsonl',0o600)
        self.emit('session',message='SYNTHETIC fixture session' if mode=='synthetic' else 'Local capture session',metadata=self.metadata)
    def emit(self,kind,**kw):
        self.sequence+=1
        e={'id':self.sequence,'utc':datetime.now(timezone.utc).isoformat(),'monotonic_ns':time.monotonic_ns(),'kind':kind,'source':self.mode,'phase':self.phase,**kw}
        self.events.append(e);self.file.write(json.dumps(e,allow_nan=False)+'\n');self.file.flush();return e
    def packet(self,direction,layer,data,channel='',path='',**kw):
        return self.emit('packet',direction=direction,layer=layer,channel=channel,path=path,hex=bytes(data).hex(),size=len(data),preview=preview(bytes(data),path,channel),**kw)
    def all_events(self):
        self.file.flush();return [json.loads(line) for line in (self.directory/'events.jsonl').read_text().splitlines()]
    def save_json(self,name,value):
        p=self.directory/name;p.write_text(json.dumps(value,indent=2,allow_nan=False));os.chmod(p,0o600)
    def export(self,fmt):
        events=self.all_events()
        if fmt=='json':return json.dumps({'metadata':self.metadata,'events':events},indent=2).encode(),'application/json'
        if fmt=='csv':
            out=io.StringIO();fields=['id','utc','monotonic_ns','source','kind','phase','direction','layer','channel','path','code','request_id','size','hex'];w=csv.DictWriter(out,fields,extrasaction='ignore');w.writeheader();w.writerows(events);return out.getvalue().encode(),'text/csv'
        if fmt=='bin':
            # ALB1: repeated big-endian uint64 monotonic ns, uint32 JSON-header length,
            # uint32 payload length, UTF-8 JSON header, raw payload. Lossless framing.
            out=bytearray(b'ALB1')
            for e in events:
                raw=bytes.fromhex(e.get('hex',''));meta={k:v for k,v in e.items() if k not in ('hex','preview')};header=json.dumps(meta).encode()
                out+=struct.pack('>QII',e['monotonic_ns'],len(header),len(raw))+header+raw
            return bytes(out),'application/octet-stream'
        raise ValueError('unknown export format')
