"""Bounded wire decoders. Wire structure is not a recovered sensor schema."""
import struct

class DecodeError(ValueError): pass

def varint(data, pos=0):
    n=0
    for i in range(10):
        if pos >= len(data): raise DecodeError('truncated varint')
        b=data[pos]; pos+=1
        if i==9 and b>1: raise DecodeError('varint exceeds uint64')
        n |= (b&127) << (7*i)
        if b<128: return n,pos
    raise DecodeError('unterminated varint')

def protobuf(data):
    if len(data)>1048576: raise DecodeError('payload too large')
    fields=[];p=0
    while p<len(data):
        if len(fields)>=4096: raise DecodeError('too many fields')
        tag,p=varint(data,p); field=tag>>3; wire=tag&7
        if not 1<=field<2**29: raise DecodeError('invalid field number')
        item={'field':field,'wire':wire}
        if wire==0: item['value'],p=varint(data,p)
        elif wire in (1,5):
            size=8 if wire==1 else 4
            if p+size>len(data):raise DecodeError('truncated fixed field')
            item['hex']=data[p:p+size].hex();item['uint']=int.from_bytes(data[p:p+size],'little');p+=size
        elif wire==2:
            size,p=varint(data,p)
            if p+size>len(data):raise DecodeError('truncated length-delimited field')
            raw=data[p:p+size];p+=size;item.update(length=size,hex=raw.hex())
        else:raise DecodeError('unsupported protobuf wire type')
        fields.append(item)
    return fields

def device_info(data):
    names={4:'firmware_major',5:'firmware_minor',10:'on_charger',12:'voltage_mv',13:'battery_percent',17:'model_id'}
    return {names[f['field']]:f['value'] for f in protobuf(data) if f['field'] in names and f['wire']==0}

def heart_rate(data):
    if len(data)<2:raise DecodeError('truncated HR')
    flags=data[0];p=1;wide=flags&1;size=2 if wide else 1
    if len(data)<p+size:raise DecodeError('truncated HR value')
    bpm=int.from_bytes(data[p:p+size],'little');p+=size
    result={'bpm':bpm,'contact_supported':bool(flags&4),'contact_detected':bool(flags&2) if flags&4 else None}
    if flags&8:
        if len(data)<p+2:raise DecodeError('truncated energy')
        result['energy_kj']=int.from_bytes(data[p:p+2],'little');p+=2
    if flags&16:
        if (len(data)-p)%2:raise DecodeError('truncated RR interval')
        result['rr_seconds']=[int.from_bytes(data[i:i+2],'little')/1024 for i in range(p,len(data),2)]
    elif p!=len(data):raise DecodeError('unexpected HR bytes')
    return result

def coap(data):
    if len(data)<4 or data[0]>>6!=1:raise DecodeError('invalid CoAP header')
    tkl=data[0]&15
    if tkl>8 or len(data)<4+tkl:raise DecodeError('invalid token')
    out={'type':(data[0]>>4)&3,'code':f'{data[1]>>5}.{data[1]&31:02d}','message_id':int.from_bytes(data[2:4],'big'),'token':data[4:4+tkl].hex(),'options':[]}
    p=4+tkl;number=0;path=[]
    def extended(n,p):
        if n<13:return n,p
        if n==15:raise DecodeError('reserved option nibble')
        count=1 if n==13 else 2
        if p+count>len(data):raise DecodeError('truncated option extension')
        return int.from_bytes(data[p:p+count],'big')+(13 if n==13 else 269),p+count
    while p<len(data):
        h=data[p];p+=1
        if h==255:
            if p==len(data):raise DecodeError('empty payload after marker')
            out['payload_hex']=data[p:].hex();break
        delta,p=extended(h>>4,p);length,p=extended(h&15,p);number+=delta
        if p+length>len(data):raise DecodeError('truncated option')
        raw=data[p:p+length];p+=length;out['options'].append({'number':number,'hex':raw.hex()})
        if number==11:path.append(raw.decode('utf8',errors='replace'))
        if number==23:
            n=int.from_bytes(raw,'big');out['block2']={'number':n>>4,'more':bool(n&8),'size':2**((n&7)+4)}
    out['path']='/'+'/'.join(path);out.setdefault('payload_hex','');return out

def preview(data,path='',channel=''):
    result={'hex':data.hex(),'size':len(data),'schema':'unknown'}
    if not data:return result
    try:
        if channel.lower().startswith('00002a37'):
            result.update(schema='Bluetooth Heart Rate Measurement',decoded=heart_rate(data))
        elif path in ('/device/info','/md/606'):
            result.update(schema='community DeviceInfo field mapping',decoded=device_info(data),wire=protobuf(data))
        elif path:
            result.update(schema='protobuf wire candidate (semantics unverified)',wire=protobuf(data))
    except DecodeError as e:result['decode_error']=str(e)
    return result

HAPTIC_PREFIX=bytes.fromhex('0a040a0208')
def haptic_value(data):
    if len(data)!=6 or data[:5]!=HAPTIC_PREFIX or data[5] not in (1,2,3):raise DecodeError('unexpected haptic response; no write permitted')
    return data[5]
