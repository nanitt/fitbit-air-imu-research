"""Bleak uses native CoreBluetooth on macOS. No arbitrary characteristic writes."""
import asyncio,ctypes,importlib.util,json,os,re,stat,time,uuid
from contextlib import suppress
from pathlib import Path
from .protocol import coap,device_info,HAPTIC_PREFIX,haptic_value

ROOT=Path(__file__).resolve().parents[1]
TX='abbaff01-e56a-484c-b832-8b17cf6cbfe8';RX='abbaff02-e56a-484c-b832-8b17cf6cbfe8'
HR='00002a37-0000-1000-8000-00805f9b34fb'
GET_PATHS=('/device/info','/md/606','/exercise/capabilities','/exercise/sessions','/exercise/metrics','/exercise','/settings/capabilities','/liveactivity','/device/state','/sync/status','/sync/config','/helloworld')

LINK_STATUS='abbafd02-e56a-484c-b832-8b17cf6cbfe8'


def load_md_key_file(filename,role='primaryKey'):
    path=Path(filename).expanduser()
    if path.is_symlink() or not path.is_file() or stat.S_IMODE(path.stat().st_mode)&0o077:
        raise RuntimeError('MD key file must be a private regular file (mode 0600)')
    data=json.loads(path.read_text())
    entry=next((item for item in data.get('keys',[]) if item.get('role')==role),None)
    if not entry:raise RuntimeError('Requested MD key role unavailable in private key file')
    identity=entry.get('identity','')
    key_hex=entry.get('key_hex','')
    if not isinstance(identity,str) or not re.fullmatch(r'MD-[0-9A-Fa-f]{8}-[0-9A-Fa-f]{8}',identity):
        raise RuntimeError('Invalid MD key identity in private key file')
    if not isinstance(key_hex,str) or not re.fullmatch(r'[0-9A-Fa-f]{32}',key_hex):
        raise RuntimeError('Invalid MD key in private key file')
    return identity.encode('ascii'),bytes.fromhex(key_hex)

class BaseTransport:
    def __init__(self,recorder):
        self.r=recorder;self.connected=False;self.secure=False;self.services=[];self.info={};self.subscriptions=set();self.lock=asyncio.Lock();self.haptic_fault=False
    async def scan(self):raise NotImplementedError
    async def connect(self,identifier):raise NotImplementedError
    async def disconnect(self):raise NotImplementedError
    async def open_secure(self,skip_link_encryption=False):raise NotImplementedError
    async def request(self,path):
        if path not in GET_PATHS:raise ValueError('Path is not in the evidence-based GET allowlist')
        async with self.lock:return await self._request(1,path,b'')
    async def md_scan(self,start,count):
        # Read-only GET sweep of the numeric /md/<n> protocol space. The published
        # scanner only probed a sparse sample (0-5,10,100,1000,...); /md/606 proved
        # dense numbers can alias real resources. GET only; bounded per call.
        start=max(0,int(start));count=max(1,min(int(count),256))
        results=[]
        async with self.lock:
            for n in range(start,start+count):
                path=f'/md/{n}'
                try:
                    res=await self._request(1,path,b'')
                    results.append({'path':path,'code':res['code'],'size':len(res['payload'])})
                except Exception as e:
                    results.append({'path':path,'error':type(e).__name__})
        # A resource that exists answers with something other than 4.04 Not Found.
        hits=[r for r in results if r.get('code') and not r['code'].startswith('4.04')]
        return {'start':start,'count':count,'hits':hits,'results':results}
    async def haptic(self,count=1,spacing=.8):
        if count not in (1,2,3) or not .25<=spacing<=10:raise ValueError('Use 1–3 pulses and spacing 0.25–10 seconds')
        async with self.lock:
            if self.haptic_fault:raise RuntimeError('Haptic restoration previously failed. Disconnect and inspect setting in Google Health.')
            async def read_setting():
                result=await self._request(3,'/settings',bytes.fromhex('0a0101'))
                if not result['code'].startswith('2.'):raise RuntimeError('Haptic setting query rejected; no new write permitted')
                return haptic_value(result['payload'])
            original=await read_setting()
            if original==1:raise ValueError('Haptics are OFF; no write sent')
            timings=[];start=time.monotonic();changed=False
            try:
                for i in range(count):
                    deadline=start+i*spacing;await asyncio.sleep(max(0,deadline-time.monotonic()));actual=time.monotonic()
                    alternate=3 if original==2 else 2;payload=HAPTIC_PREFIX+bytes([alternate])+HAPTIC_PREFIX+bytes([original]);changed=True
                    response=await self._request(2,'/settings',payload)
                    if not response['code'].startswith('2.'):raise RuntimeError('Haptic request rejected')
                    timings.append({'pulse':i+1,'scheduled_offset_s':i*spacing,'dispatch_offset_s':actual-start,'round_trip_ms':response['latency_ms']})
            finally:
                if changed:
                    try:
                        current=await read_setting()
                        if current!=original:
                            await self._request(2,'/settings',HAPTIC_PREFIX+bytes([original]))
                            current=await read_setting()
                        if current!=original:raise RuntimeError('Setting restoration mismatch')
                    except BaseException:
                        self.haptic_fault=True;self.r.emit('error',message='Haptic setting restoration NOT verified. Inspect Google Health before further use.');raise
            result={'timings':timings,'setting_restored':True,'physical_onset_latency':'not measured; requires external microphone/contact sensor or high-speed video','source':self.r.mode}
            self.r.emit('haptic',result=result);return result

class SyntheticTransport(BaseTransport):
    """Deterministic workload for software validation. Not a recording of Fitbit hardware."""
    async def scan(self):return [{'id':'synthetic-air','name':'SYNTHETIC fixture — no hardware','rssi':None}]
    async def connect(self,identifier):
        if identifier!='synthetic-air':raise ValueError('Unknown synthetic device')
        self.connected=True;self.info={'firmware':'SYNTHETIC','model':'fixture','battery_percent':None};self.r.metadata.update(firmware='SYNTHETIC')
        self.services=[{'uuid':'synthetic-service','description':'SYNTHETIC byte stream','characteristics':[{'uuid':'synthetic-channel','handle':1,'properties':['notify'],'description':'Synthetic varying bytes; not IMU'}]}]
        self.task=asyncio.create_task(self._produce());self.r.emit('connection',message='Synthetic fixture connected')
    async def _produce(self):
        n=0
        while self.connected:
            if 'synthetic-channel' in self.subscriptions:
                moving=self.r.phase not in ('stationary','unlabelled','rest');v=(n*19)%256 if moving else 100
                self.r.packet('rx','synthetic',bytes([n%256,v,0,100]),channel='synthetic-channel')
            n+=1;await asyncio.sleep(.05)
    async def disconnect(self):
        self.connected=False;self.secure=False;self.subscriptions.clear()
        if hasattr(self,'task'):
            self.task.cancel()
            with suppress(asyncio.CancelledError):await self.task
    async def subscribe(self,char,enable=True):
        if not self.connected or char!='synthetic-channel':raise ValueError('Synthetic channel unavailable')
        (self.subscriptions.add if enable else self.subscriptions.discard)(char)
    async def read(self,char):raise ValueError('Fixture has no readable GATT fields')
    async def write(self,char,hexdata,response=None):raise ValueError('Fixture is read-only; no GATT writes')
    async def rssi(self):return None
    async def open_secure(self,skip_link_encryption=False):
        if not self.connected:raise ValueError('Connect first')
        self.secure=True
    async def _request(self,method,path,payload):
        if not self.secure:raise ValueError('Open synthetic protocol first')
        rid=uuid.uuid4().hex[:12];self.r.packet('tx','coap',payload,path=path,method=method,request_id=rid);t=time.monotonic();await asyncio.sleep(.01)
        raw=b'';code='4.04'
        if path in ('/device/info','/md/606'):raw=bytes.fromhex('6800880143');code='2.05'
        elif path=='/settings':raw=HAPTIC_PREFIX+b'\x02';code='2.05'
        elif path=='/exercise/sessions':code='2.05'
        elif path=='/exercise/metrics':code='5.00'
        elif path=='/exercise':code='4.05'
        elif path=='/exercise/capabilities':raw=bytes.fromhex('0801');code='2.05'
        e=self.r.packet('rx','coap',raw,path=path,code=code,request_id=rid,latency_ms=(time.monotonic()-t)*1000)
        return {**e,'payload':raw}

class CoreBluetoothTransport(BaseTransport):
    def __init__(self,recorder):
        super().__init__(recorder);self.devices={};self.client=None;self.ex=None;self.tx_task=None;self.callbacks=[];self.closing=False
    async def scan(self):
        from bleak import BleakScanner
        devices=await BleakScanner.discover(timeout=7,return_adv=True);self.devices={}
        result=[]
        for _,(d,a) in devices.items():
            # Avoid collecting every nearby person's device into the log.
            if 'fitbit' not in (a.local_name or d.name or '').lower() and 'air' not in (a.local_name or d.name or '').lower():continue
            key=self.r.pseudonym(d.address);self.devices[key]=d
            result.append({'id':key,'name':a.local_name or d.name,'rssi':a.rssi})
        return result
    async def connect(self,identifier):
        from bleak import BleakClient
        if identifier not in self.devices:raise ValueError('Scan and select a device first')
        self.loop=asyncio.get_running_loop();self.closing=False
        def lost(_):
            self.connected=False;self.secure=False;self.r.emit('disconnect',message='Peripheral disconnected; experiment coverage interrupted')
        self.client=BleakClient(self.devices[identifier],disconnected_callback=lost,timeout=20)
        try:
            await self.client.connect();self.connected=True
            self.services=[{'uuid':s.uuid,'description':s.description,'characteristics':[{'uuid':c.uuid,'handle':c.handle,'properties':c.properties,'description':c.description} for c in s.characteristics]} for s in self.client.services]
            for short,key in [('2a26','firmware'),('2a24','model'),('2a29','manufacturer')]:
                char=f'0000{short}-0000-1000-8000-00805f9b34fb'
                if self.client.services.get_characteristic(char):
                    raw=await self.client.read_gatt_char(char);self.info[key]=bytes(raw).decode(errors='replace');self.r.packet('rx','gatt',raw,channel=char)
            self.r.metadata.update(firmware=self.info.get('firmware','unknown'));self.r.emit('inventory',services=self.services,info=self.info)
            await self.link_status('after-connect')
        except BaseException:
            await self.disconnect();raise
    async def link_status(self,stage):
        # Diagnostic read only; failure must never break the connection flow.
        try:
            raw=bytes(await self.client.read_gatt_char(LINK_STATUS));self.r.packet('rx','gatt',raw,channel=LINK_STATUS,purpose=stage)
            if not raw:raise ValueError('empty link status')
            self.r.emit('link_status',stage=stage,bonded=bool(raw[0]&1),encrypted=bool(raw[0]&2),hex=raw.hex())
        except Exception as e:self.r.emit('link_status',stage=stage,unavailable=type(e).__name__)
    async def read(self,char):
        if not self.connected:raise ValueError('Connect first')
        c=self.client.services.get_characteristic(char)
        if not c or 'read' not in c.properties:raise ValueError('Characteristic is not readable')
        raw=bytes(await self.client.read_gatt_char(c));return self.r.packet('rx','gatt',raw,channel=c.uuid)
    async def write(self,char,hexdata,response=None):
        if not self.connected:raise ValueError('Connect first')
        c=self.client.services.get_characteristic(char)
        if not c:raise ValueError('Characteristic not found')
        if not set(c.properties)&{'write','write-without-response'}:raise ValueError('Characteristic is not writable')
        if c.uuid in (RX,TX):raise ValueError('Gattlink characteristics are managed by Open Golden Gate')
        data=bytes.fromhex(hexdata)
        use_resp='write' in c.properties if response is None else bool(response)
        async with self.lock:
            self.r.packet('tx','gatt',data,channel=c.uuid,purpose='manual-write')
            await self.client.write_gatt_char(c,data,response=use_resp)
        return {'written':data.hex(),'characteristic':c.uuid,'response':use_resp}
    async def subscribe(self,char,enable=True):
        if not self.connected:raise ValueError('Connect first')
        c=self.client.services.get_characteristic(char)
        if not c or not set(c.properties)&{'notify','indicate'}:raise ValueError('Characteristic cannot notify/indicate')
        if c.uuid==RX:raise ValueError('Gattlink subscription is managed by Open Golden Gate')
        if enable and c.uuid not in self.subscriptions:
            await self.client.start_notify(c,lambda sender,data:self.r.packet('rx','gatt',data,channel=sender.uuid));self.subscriptions.add(c.uuid)
        elif not enable and c.uuid in self.subscriptions:
            await self.client.stop_notify(c);self.subscriptions.discard(c.uuid)
    async def rssi(self):
        if not self.connected:raise ValueError('Connect first')
        # Backend API is pinned and feature-checked; this is not a sensor channel.
        backend=self.client._backend
        if not hasattr(backend,'get_rssi'):raise RuntimeError('Connected RSSI API unavailable in this Bleak backend')
        value=await backend.get_rssi();self.info['rssi']=value;self.r.emit('rssi',dbm=value);return value
    async def open_secure(self,skip_link_encryption=False):
        if not self.connected:raise ValueError('Connect first')
        if self.ex:raise ValueError('Golden Gate already opened; disconnect before retry')
        libpath=ROOT/'native/build/libgg_explorer.dylib'
        if not libpath.exists():raise RuntimeError('Run ./setup.sh to build native Golden Gate')
        spec=importlib.util.spec_from_file_location('upstream_gg',ROOT/'research/upstream/raphaelhauser--fitbit-air-mac/gg_explore.py');gg=importlib.util.module_from_spec(spec);spec.loader.exec_module(gg);gg.LIB_PATH=libpath;self.gg=gg;self.lib=gg.load_lib()
        self.lib.airlab_set_block2.argtypes=[ctypes.c_void_p,ctypes.c_int];self.lib.airlab_set_block2.restype=None
        self.lib.gg_explorer_set_custom_psk.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t];self.lib.gg_explorer_set_custom_psk.restype=None
        self.lib.airlab_response_wire.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint8),ctypes.c_size_t];self.lib.airlab_response_wire.restype=ctypes.c_size_t
        self.auth_mode='unknown'
        self.queue=asyncio.Queue(maxsize=2048)
        def enqueue(packet):
            if self.queue.full():self.r.emit('error',message='Gattlink TX overflow: capture invalid');return
            self.queue.put_nowait(packet)
        @gg.TX_CB_TYPE
        def tx(ctx,ptr,n):self.loop.call_soon_threadsafe(enqueue,ctypes.string_at(ptr,n))
        @gg.LOG_CB_TYPE
        def log(ctx,kind,message):
            # PSK identities and hostnames are not written to logs.
            k=kind.decode(errors='replace');raw=message.decode(errors='replace')
            if k=='tls_psk' and raw in ('Matched custom PSK','Matched BOOTSTRAP PSK'):
                self.auth_mode='MD' if raw=='Matched custom PSK' else 'BOOTSTRAP'
                msg=raw
            else:msg='identity negotiation (identity redacted)' if k=='tls_psk' else raw
            self.loop.call_soon_threadsafe(lambda:self.r.emit('native',category=k,message=msg))
        @gg.INC_CB_TYPE
        def incoming(ctx,method,path,ptr,n):
            p=path.decode(errors='replace');raw=ctypes.string_at(ptr,n) if n else b''
            self.loop.call_soon_threadsafe(lambda:self.r.packet('rx','coap',raw,path=p,method=method,reply_policy='4.04; no sync acknowledgement'))
        self.callbacks=[tx,log,incoming]
        try:
            await self.link_status('before-bondsecure')
            if skip_link_encryption:
                # Experiment: skip the BondSecure read so the OS never requests link
                # encryption. Tests whether Golden Gate DTLS works over an unencrypted link.
                self.r.emit('protocol',message='Skipping BondSecure: no link-encryption request (DTLS-only attempt)')
            else:
                # Reading BondSecure asks the OS to encrypt the link, which can start pairing.
                await self.client.read_gatt_char('abbafd03-e56a-484c-b832-8b17cf6cbfe8')
            await self.link_status('after-bondsecure')
            ptr=bytes(await self.client.read_gatt_char('ac2f0145-8182-4be5-91e0-2992e6b40ebb'))
            if len(ptr)!=16:raise RuntimeError('Invalid GATT confirmation pointer; refused write')
            ephemeral=str(uuid.UUID(bytes=ptr));char=self.client.services.get_characteristic(ephemeral)
            if not char or 'write' not in char.properties:raise RuntimeError('Confirmation target missing or not writable')
            if char.service_uuid!='ac2f0045-8182-4be5-91e0-2992e6b40ebb':raise RuntimeError('Confirmation target outside expected service; refused')
            self.r.packet('tx','gatt',b'\x00',channel=ephemeral,purpose='documented GATT database confirmation');await self.client.write_gatt_char(char,b'\x00',response=True)
            self.ex=self.lib.gg_explorer_create(max(20,min(self.client.mtu_size-3,244)),tx,log,incoming,None)
            if not self.ex:raise RuntimeError('Native stack creation failed')
            key_file=os.environ.get('AIRLAB_MD_KEYS_FILE')
            auth_label='BOOTSTRAP'
            if key_file:
                role=os.environ.get('AIRLAB_MD_KEY_ROLE','primaryKey')
                identity,key=load_md_key_file(key_file,role)
                key_array=(ctypes.c_uint8*len(key)).from_buffer_copy(key)
                self.lib.gg_explorer_set_custom_psk(self.ex,identity,key_array,len(key))
                auth_label=f'MD key ({role}) configured'
                self.r.emit('protocol',message=auth_label)
            async def worker():
                try:
                    while True:
                        packet=await self.queue.get();self.r.packet('tx','gattlink',packet,channel=TX);await self.client.write_gatt_char(TX,packet,response=False)
                except asyncio.CancelledError:raise
                except Exception as e:self.secure=False;self.r.emit('error',message=f'Gattlink TX failed: {type(e).__name__}')
            self.tx_task=asyncio.create_task(worker())
            def rx(sender,data):
                self.r.packet('rx','gattlink',data,channel=RX)
                if self.ex and not self.closing:
                    arr=(ctypes.c_uint8*len(data)).from_buffer_copy(data);self.lib.gg_explorer_rx(self.ex,arr,len(data))
            await self.client.start_notify(RX,rx)
            if self.lib.gg_explorer_start(self.ex)!=0:raise RuntimeError('Golden Gate start failed')
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if not self.connected:raise RuntimeError('Device disconnected during handshake')
                if self.lib.gg_explorer_is_connected(self.ex):self.secure=True;break
                await asyncio.sleep(.05)
            if not self.secure:raise TimeoutError('DTLS handshake timed out; release phone Bluetooth connection and retry')
            if key_file and self.auth_mode!='MD':
                raise RuntimeError('Band did not use the configured MD key; authenticated endpoints remain unavailable')
            self.r.emit('protocol',message=f'DTLS ready; {auth_label}; firmware access still unverified')
        except BaseException:
            await self.disconnect();raise
    async def _request(self,method,path,payload):
        if not self.connected or not self.secure or not self.ex or not self.lib.gg_explorer_is_connected(self.ex):raise ValueError('Open Golden Gate first')
        rid=uuid.uuid4().hex[:12];start=time.monotonic();parts=[];block=-1;offset=0;etag=None
        for index in range(1024):
            self.r.packet('tx','coap',payload,path=path,method=method,request_id=rid,block2_request=block)
            self.lib.airlab_set_block2(self.ex,block);outcode=ctypes.c_uint8();buf=(ctypes.c_uint8*65536)();n=ctypes.c_size_t();arr=(ctypes.c_uint8*len(payload)).from_buffer_copy(payload) if payload else None
            st=await asyncio.to_thread(self.lib.gg_explorer_request,self.ex,method,path.encode(),arr,len(payload),3000,ctypes.byref(outcode),buf,len(buf),ctypes.byref(n))
            if st:raise TimeoutError(f'Native CoAP request failed ({st}); preserved partial packets')
            if n.value>len(buf):raise RuntimeError('Response truncated; refused analysis')
            wirebuf=(ctypes.c_uint8*65536)();wn=self.lib.airlab_response_wire(self.ex,wirebuf,len(wirebuf));wire=bytes(wirebuf[:wn]);decoded=coap(wire)
            code=decoded['code'];raw=bytes(buf[:n.value]);latency=(time.monotonic()-start)*1000
            self.r.packet('rx','coap-wire',wire,path=path,code=code,request_id=rid,message_id=decoded['message_id'],token=decoded['token'],block2=decoded.get('block2'))
            self.r.packet('rx','coap',raw,path=path,code=code,request_id=rid,latency_ms=latency,block_index=index)
            if not code.startswith('2.'):return {'code':code,'payload':raw,'latency_ms':latency}
            current_etag=next((o['hex'] for o in decoded['options'] if o['number']==4),None)
            if index==0:etag=current_etag
            elif etag!=current_etag:raise RuntimeError('Block2 ETag changed; representation is inconsistent')
            b=decoded.get('block2')
            if b:
                if b['size']>1024 or b['number']*b['size']!=offset:raise RuntimeError('Invalid Block2 offset/size')
                if len(raw)>b['size'] or b['more'] and len(raw)!=b['size']:raise RuntimeError('Invalid Block2 payload length')
            elif index:raise RuntimeError('Block2 option disappeared during transfer')
            parts.append(raw);offset+=len(raw)
            if offset>1048576:raise RuntimeError('Response exceeds 1 MiB limit')
            if not b or not b['more']:break
            block=((offset//b['size'])<<4)|(b['size'].bit_length()-5)
        else:raise RuntimeError('Block2 limit exceeded')
        full=b''.join(parts)
        if len(parts)>1:self.r.packet('rx','coap-assembled',full,path=path,code=code,request_id=rid,blocks=len(parts))
        if path in ('/device/info','/md/606'):
            self.info.update(device_info(full))
        return {'code':code,'payload':full,'latency_ms':(time.monotonic()-start)*1000,'blocks':len(parts)}
    async def disconnect(self):
        self.secure=False
        # Call under the controller operation lock, after pending requests finish.
        if self.ex:
            if self.connected:
                with suppress(Exception):self.lib.gg_explorer_handoff(self.ex)
                await asyncio.sleep(1)
            self.closing=True
            if self.client and self.connected:
                with suppress(Exception):await self.client.stop_notify(RX)
            if self.tx_task:
                self.tx_task.cancel()
                with suppress(asyncio.CancelledError):await self.tx_task
            self.lib.gg_explorer_destroy(self.ex);self.ex=None;self.callbacks=[]
        if self.client:
            with suppress(Exception):await self.client.disconnect()
        self.connected=False;self.subscriptions.clear()
