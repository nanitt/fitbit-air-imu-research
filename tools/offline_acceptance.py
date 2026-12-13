#!/usr/bin/env python3
"""Exercise every runner plan using explicitly synthetic transport, without Bluetooth."""
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airlab.storage import Recorder,ROOT
from airlab.transport import SyntheticTransport
from airlab.experiments import ExperimentRunner,PLANS

async def main():
    class Context:pass
    c=Context();c.r=Recorder();c.r.start_session('synthetic');c.operation=asyncio.Lock();c.transport=SyntheticTransport(c.r);c.report=None
    await c.transport.connect('synthetic-air');await c.transport.subscribe('synthetic-channel');await c.transport.open_secure();runner=ExperimentRunner(c);results=[]
    try:
        for key in PLANS:
            await runner.start(key,repeats=1,exercise_confirmed=True,haptics_enabled=True,speed=100)
            await runner.task
            results.append({'plan':key,'status':c.report['status'],'source':c.report['source'],'run_id':c.report['run_id'],'error':c.report['error']})
        result={'notice':'SYNTHETIC SOFTWARE ACCEPTANCE ONLY. Accelerated phase timers; haptic command spacing remains real host time. No device used.','results':results,'capture_session':c.r.session}
        (ROOT/'research/evidence/offline-plans.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
        if any(r['status']!='completed' for r in results):raise SystemExit(1)
    finally:await c.transport.disconnect();c.r.file.close()
if __name__=='__main__':asyncio.run(main())
