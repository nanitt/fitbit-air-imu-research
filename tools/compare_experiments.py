#!/usr/bin/env python3
"""Compare idle C and active E reports offline, with explicit comparability gates."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def compare(idle,active):
    reasons=[]
    for name,report,expected in [('idle',idle,'C'),('active',active,'E')]:
        if report.get('experiment')!=expected:reasons.append(f'{name}: expected experiment {expected}')
        if report.get('status')!='completed':reasons.append(f'{name}: capture did not complete')
        if not report.get('analysis',{}).get('streams'):reasons.append(f'{name}: no recorded streams')
    for field in ['source','firmware','subscriptions','protocol_mode','timeline_speed']:
        if field not in idle or field not in active:reasons.append(f'Missing {field}; comparability unverified')
        elif idle[field]!=active[field]:reasons.append(f'Mismatched {field}')
    if idle.get('firmware') in (None,'unknown','unverified'):reasons.append('Firmware not established')
    def streams(report):
        return {(r['layer'],r['channel'],r['path'],r['phase']):r for r in report.get('analysis',{}).get('streams',[]) if r.get('phase') not in ('preflight','postflight','unlabelled')}
    a,b=streams(idle),streams(active);rows=[]
    for key in sorted(a.keys()|b.keys(),key=str):
        x,y=a.get(key),b.get(key);xh=x.get('packets_per_second') if x else None;yh=y.get('packets_per_second') if y else None
        rows.append({'stream':list(key),'idle_packets':x['count'] if x else 0,'active_packets':y['count'] if y else 0,'idle_packet_hz':xh,'active_packet_hz':yh,
                     'delta_packet_hz':yh-xh if yh is not None and xh is not None else None,'idle_payload_lengths':x.get('payload_lengths') if x else None,'active_payload_lengths':y.get('payload_lengths') if y else None})
    def endpoints(report):
        return {(window['when'],r['path']):r for window in report.get('observations',[]) for r in window['results']}
    ea,eb=endpoints(idle),endpoints(active)
    return {'comparison_status':'review_required' if reasons else 'metadata_matched','reasons':reasons,
            'source':idle.get('source'),'idle_run':idle.get('run_id'),'active_run':active.get('run_id'),'streams':rows,
            'endpoints':[{'when':k[0],'path':k[1],'idle':ea.get(k),'active':eb.get(k)} for k in sorted(ea.keys()|eb.keys())],
            'interpretation':'Differences are research leads, not IMU identification. Confirm exercise stayed active, equal mounting/radio geometry, independent repeated trials and decoded semantics. Metadata matching alone does not establish these controls.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('idle',type=Path);p.add_argument('active',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    result=compare(json.loads(a.idle.read_text()),json.loads(a.active.read_text()));a.output.write_text(json.dumps(result,indent=2));a.output.chmod(0o600);print(result['comparison_status'])
if __name__=='__main__':main()
