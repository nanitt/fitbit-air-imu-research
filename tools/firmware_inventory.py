#!/usr/bin/env python3
"""Read-only inventory of an owner-supplied binary. Never flashes or executes it."""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('artifact',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
if a.artifact.stat().st_size>512*1024*1024:raise SystemExit('Limit: 512 MiB')
raw=a.artifact.read_bytes();strings=[]
for m in re.finditer(rb'[ -~]{5,}',raw):
 s=m.group().decode('ascii')
 if re.search(r'accel|gyro|sensor|imu|exercise|coap|bmi\d|lsm\d|bma\d|nrf\d|apollo|firmware|dfu|ota|debug|sample.?rate',s,re.I):strings.append({'offset':m.start(),'text':s[:1000]})
result={'filename':a.artifact.name,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'magic_hex':raw[:32].hex(),'candidate_strings':strings[:20000],'interpretation':'Static string leads only. No executed behavior, authenticity, sensor identity or Air compatibility established.'}
a.output.write_text(json.dumps(result,indent=2));a.output.chmod(0o600)
