import asyncio,time,json,uuid,math
from .analysis import summarize

PLANS={
 'A':{'name':'Baseline','hypothesis':'Identify stationary background traffic','phases':[('stationary',30)]},
 'B':{'name':'Controlled orientation','hypothesis':'A candidate channel changes reproducibly with physical orientation','phases':[(p,10) for p in ['stationary','case_x_positive','case_x_negative','stationary','case_y_positive','case_y_negative','stationary','case_z_positive','case_z_negative','stationary']]},
 'C':{'name':'Movement intensity','hypothesis':'Motion changes plaintext payload distributions beyond background traffic','phases':[(p,15) for p in ['stationary','slow','stationary','rapid','stationary','oscillation','stationary']]},
 'D':{'name':'Golf movements','hypothesis':'Known movements coincide with repeatable channel changes','phases':[(p,10) for p in ['stationary','address','slow_backswing','top','slow_downswing','impact_position','practice_swings','putting','wrist_flex_extend','stationary']]},
 'E':{'name':'Active exercise comparison','hypothesis':'Officially started exercise changes metrics/access/notification behavior','phases':[(p,15) for p in ['stationary','slow','stationary','rapid','stationary','oscillation','stationary']]},
 'F':{'name':'Haptic response timing','hypothesis':'Response timing and pulse scheduling are repeatable; motor onset needs an external reference','phases':[('stationary',5),('single',4),('double_1s',5),('double_500ms',5),('double_250ms',5),('rest',5)]}
}
class ExperimentRunner:
    def __init__(self,controller):self.c=controller;self.task=None;self.status={'state':'idle'};self.stop_event=asyncio.Event()
    async def start(self,key,repeats=1,exercise_confirmed=False,haptics_enabled=False,speed=1):
        if self.task and not self.task.done():raise ValueError('An experiment is already running')
        if key not in PLANS:raise ValueError('Unknown experiment')
        if not self.c.transport.connected:raise ValueError('Connect a physical device or explicitly select synthetic mode first')
        if not 1<=repeats<=5:raise ValueError('Repeats must be 1–5')
        if not math.isfinite(speed) or speed<=0:raise ValueError('Timeline speed must be finite and positive')
        if speed!=1 and self.c.r.mode!='synthetic':raise ValueError('Accelerated timelines are synthetic-only')
        if key=='E' and not exercise_confirmed:raise ValueError('Start exercise using the official app; confirm before running E')
        if key=='F' and not haptics_enabled:raise ValueError('Enable known haptic setting operation before F')
        if key in ('E','F') and not self.c.transport.secure:raise ValueError('Open Golden Gate before E or F')
        self.stop_event.clear();self.task=asyncio.create_task(self.run(key,repeats,speed));return {'started':key}
    async def stop(self):
        self.stop_event.set()
        if self.task:await self.task
    async def probe(self):
        results=[]
        for path in ['/exercise/capabilities','/exercise/sessions','/exercise/metrics','/exercise','/device/info']:
            if self.stop_event.is_set():break
            try:
                async with self.c.operation:
                    result=await self.c.transport.request(path)
                results.append({'path':path,'code':result['code'],'size':len(result['payload'])})
            except Exception as e:results.append({'path':path,'error':str(e)})
        return results
    async def run(self,key,repeats,speed):
        r=self.c.r;plan=PLANS[key];run_id=uuid.uuid4().hex[:12];begin=time.monotonic_ns();first=r.sequence+1;windows={};observations=[];error=None;previous=r.phase
        subscriptions=sorted(self.c.transport.subscriptions)
        protocol_mode='bootstrap' if self.c.transport.secure else 'passive_gatt'
        r.phase='preflight'
        r.emit('experiment_start',experiment=key,run_id=run_id,name=plan['name'],hypothesis=plan['hypothesis'],repeats=repeats)
        self.status={'state':'running','key':key,'run_id':run_id,'name':plan['name'],'phase':'preparing'}
        try:
            if self.c.transport.secure and key!='F':observations.append({'when':'before','results':await self.probe()})
            for trial in range(repeats):
                for phase,duration in plan['phases']:
                    if self.stop_event.is_set():break
                    if not self.c.transport.connected:raise RuntimeError('Disconnected: incomplete coverage')
                    r.phase=phase;t=time.monotonic();deadline=t+duration/speed
                    self.status.update(phase=phase,trial=trial+1,deadline_monotonic=deadline)
                    r.emit('phase_start',experiment=key,run_id=run_id,trial=trial+1,duration_s=duration/speed)
                    if key=='F' and phase not in ('stationary','rest'):
                        count,spacing={'single':(1,1),'double_1s':(2,1),'double_500ms':(2,.5),'double_250ms':(2,.25)}[phase]
                        async with self.c.operation:await self.c.transport.haptic(count,spacing)
                    while time.monotonic()<deadline and not self.stop_event.is_set():
                        if not self.c.transport.connected:raise RuntimeError('Device disconnected during phase')
                        await asyncio.sleep(min(.1,max(0,deadline-time.monotonic())))
                    elapsed=time.monotonic()-t;windows[phase]=windows.get(phase,0)+elapsed;r.emit('phase_end',run_id=run_id,trial=trial+1,actual_duration_s=elapsed)
                if self.stop_event.is_set():break
            r.phase='postflight'
            if self.c.transport.secure and key!='F' and not self.stop_event.is_set():observations.append({'when':'after','results':await self.probe()})
        except Exception as e:error=str(e);r.emit('error',message=error,run_id=run_id)
        finally:
            status='failed' if error else 'stopped' if self.stop_event.is_set() else 'completed'
            r.emit('experiment_end',run_id=run_id,status=status);events=[e for e in r.all_events() if e['id']>=first]
            report={'run_id':run_id,'experiment':key,'name':plan['name'],'source':r.mode,'status':status,'firmware':self.c.transport.info.get('firmware','unverified'),
                    'hypothesis':plan['hypothesis'],'method':plan,'actual_duration_s':(time.monotonic_ns()-begin)/1e9,'windows':windows,'observations':observations,'error':error,
                    'analysis':summarize(events,windows),'interpretation':'No IMU discovery established. Review labelled raw packets and compare independent repeated trials.','confidence':'unverified sensor semantics',
                    'next_steps':'Repeat with phase order reversed and independent motion reference; compare idle and active exercise.','sources':['PROTOCOL.md','EXPERIMENTS.md'],'subscriptions':subscriptions,'protocol_mode':protocol_mode,'timeline_speed':speed,'coverage_note':'No packets does not prove no motion interface; inspect subscription success and connection coverage.','event_id_start':first,'event_id_end':r.sequence}
            r.save_json('experiment-'+run_id+'.json',report);self.c.report=report;r.phase=previous;self.status={'state':status,'key':key,'run_id':run_id,'error':error}
