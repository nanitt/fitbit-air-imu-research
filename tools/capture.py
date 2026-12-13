#!/usr/bin/env python3
"""Local offline analysis: PKLG ACL reassembly, ALB1 decoding, JSONL reports."""
import argparse,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airlab.analysis import summarize

def pklg_records(raw):
    pos=0
    while pos<len(raw):
        if len(raw)-pos<13:raise ValueError(f'Truncated PKLG header at {pos}')
        n,sec,usec,kind=struct.unpack_from('>IIIB',raw,pos)
        if n<9 or pos+4+n>len(raw):raise ValueError(f'Invalid PKLG record length at {pos}')
        if usec>=1000000:raise ValueError('Invalid microsecond timestamp')
        yield sec*1000000000+usec*1000,kind,raw[pos+13:pos+4+n]
        pos+=4+n

def pklg_att(raw):
    pending={}
    for ts,kind,packet in pklg_records(raw):
        if kind not in (2,3):continue
        if len(packet)<4:raise ValueError('Truncated ACL header')
        flags,n=struct.unpack_from('<HH',packet);handle=flags&4095;pb=(flags>>12)&3;data=packet[4:]
        if len(data)!=n:raise ValueError('ACL length mismatch')
        key=(kind,handle)
        if pb in (0,2):
            if len(data)<4:raise ValueError('Truncated L2CAP header')
            length,cid=struct.unpack_from('<HH',data);pending[key]=(length,cid,bytearray(data[4:]),ts)
        elif pb==1:
            if key not in pending:continue # capture may start mid-stream
            length,cid,buf,start=pending[key];buf.extend(data)
        else:continue
        length,cid,buf,start=pending[key]
        if len(buf)<length:continue
        if len(buf)>length:raise ValueError('L2CAP payload exceeds length')
        del pending[key]
        if cid!=4 or not buf:continue
        opcode=buf[0];e={'capture_timestamp_ns':start,'completed_timestamp_ns':ts,'direction':'tx' if kind==2 else 'rx','connection_handle':handle,'opcode':opcode,'att_hex':bytes(buf).hex(),'source':'imported_packetlogger','timestamp_basis':'capture wall clock; not live monotonic'}
        if opcode in (0x0a,0x12,0x52,0x1b,0x1d) and len(buf)>=3:e.update(attribute_handle=int.from_bytes(buf[1:3],'little'),hex=bytes(buf[3:]).hex())
        yield e
    if pending:raise ValueError('Capture ends with incomplete ACL/L2CAP fragments')

def binary_records(raw):
    if raw[:4]!=b'ALB1':raise ValueError('Not an AirLab ALB1 capture')
    pos=4
    while pos<len(raw):
        if len(raw)-pos<16:raise ValueError('Truncated ALB1 header')
        ts,n,m=struct.unpack_from('>QII',raw,pos);pos+=16
        if n>1048576 or m>1048576 or pos+n+m>len(raw):raise ValueError('Invalid ALB1 lengths')
        e=json.loads(raw[pos:pos+n]);pos+=n;e['hex']=raw[pos:pos+m].hex();pos+=m
        if e['monotonic_ns']!=ts:raise ValueError('Timestamp mismatch')
        yield e

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=['pklg','binary','analyze']);parser.add_argument('input',type=Path);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    if args.mode=='analyze':result=summarize([json.loads(l) for l in args.input.read_text().splitlines()]);args.output.write_text(json.dumps(result,indent=2))
    else:
        records=list((pklg_att if args.mode=='pklg' else binary_records)(args.input.read_bytes()));args.output.write_text(''.join(json.dumps(e)+'\n' for e in records))
    args.output.chmod(0o600)
if __name__=='__main__':main()
