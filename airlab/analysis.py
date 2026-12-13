"""Exploratory packet statistics; no inferred units, sensor identities or sample rates."""
from collections import defaultdict,Counter
import math
import numpy as np
from scipy.stats import mannwhitneyu

def summarize(events,windows=None):
    groups=defaultdict(list)
    segments=defaultdict(list)
    segment=0
    previous_phase=None
    for e in events:
        if e.get('kind') in ('phase_start','phase_end','experiment_start','experiment_end') or e.get('phase')!=previous_phase:
            segment+=1
        previous_phase=e.get('phase')
        if e.get('kind')=='packet' and e.get('direction')=='rx':
            key=(e.get('layer'),e.get('channel'),e.get('path'),e.get('phase'))
            groups[key].append(e)
            segments[(key,segment)].append(e['monotonic_ns']/1e9)
    rows=[]
    for key,es in groups.items():
        # Never count the intervening moving/rest phase as a packet interval.
        spans=[np.array(v) for (k,_),v in segments.items() if k==key]
        gap_parts=[np.diff(v) for v in spans if len(v)>1]
        gaps=np.concatenate(gap_parts) if gap_parts else np.array([])
        gaps=gaps[gaps>0]
        observed_span=sum(float(v[-1]-v[0]) for v in spans if len(v)>1)
        has_window=windows is not None and key[3] in windows
        duration=windows[key[3]] if has_window else observed_span
        payloads=[bytes.fromhex(e['hex']) for e in es];lengths=Counter(map(len,payloads))
        columns=[]
        for offset in range(min(max(map(len,payloads),default=0),512)):
            vals=[p[offset] for p in payloads if len(p)>offset];counts=Counter(vals)
            columns.append({'offset':offset,'n':len(vals),'unique':len(counts),'std':float(np.std(vals)),
                            'entropy_bits':-sum((n/len(vals))*math.log2(n/len(vals)) for n in counts.values())})
        rows.append({'layer':key[0],'channel':key[1],'path':key[2],'phase':key[3],'count':len(es),'duration_s':duration,
                     'packets_per_second':(len(es)/duration if has_window else len(gaps)/duration) if duration>0 else None,
                     'rate_basis':'labelled window duration' if has_window else 'within-phase observed intervals',
                     'contiguous_segments':len(spans),
                     'interval_median_ms':float(np.median(gaps)*1000) if len(gaps) else None,
                     'interval_p95_ms':float(np.percentile(gaps,95)*1000) if len(gaps) else None,
                     'payload_lengths':dict(lengths),'unique_payloads':len(set(payloads)),'bytes':columns})
    comparisons=[]
    bystream=defaultdict(lambda:defaultdict(list))
    for e in events:
        if e.get('kind')=='packet' and e.get('direction')=='rx':
            bystream[(e.get('layer'),e.get('channel'),e.get('path'),len(bytes.fromhex(e['hex'])))][e.get('phase','unlabelled')].append(bytes.fromhex(e['hex']))
    for stream,phases in bystream.items():
        base=phases.get('stationary',[])
        if len(base)<5:continue
        for phase,ps in phases.items():
            if phase=='stationary' or len(ps)<5:continue
            for off in range(min(stream[3],256)):
                a=np.array([p[off] for p in base]);b=np.array([p[off] for p in ps])
                if np.all(a==a[0]) and np.all(b==a[0]):continue
                u,p=mannwhitneyu(a,b,alternative='two-sided')
                comparisons.append({'stream':list(stream),'phase':phase,'offset':off,'n_baseline':len(a),'n_motion':len(b),
                    'baseline_mean':float(a.mean()),'motion_mean':float(b.mean()),'rank_biserial':float(2*u/(len(a)*len(b))-1),'p_unadjusted':float(p)})
    # Benjamini-Hochberg correction; temporal dependence still invalidates confirmatory inference.
    comparisons.sort(key=lambda c:c['p_unadjusted']);q=1.
    for i in range(len(comparisons)-1,-1,-1):
        q=min(q,comparisons[i]['p_unadjusted']*len(comparisons)/(i+1));comparisons[i]['q_bh']=q
    return {'streams':rows,'byte_candidates':comparisons[:100],
        'warning':'Exploratory bytes only: counters, encryption, batching, HR, retransmissions and time confound motion. Packet rate is NOT IMU sample rate. P/q values assume independent samples; confirm in repeated, randomized trials.',
        'raw_acceleration':'unverified / inaccessible','raw_angular_velocity':'unverified / inaccessible'}

def byte_diff(a,b):
    return [{'offset':i,'a':a[i] if i<len(a) else None,'b':b[i] if i<len(b) else None} for i in range(max(len(a),len(b))) if (a[i] if i<len(a) else None)!=(b[i] if i<len(b) else None)]

def repeatability(reports):
    grouped=defaultdict(list)
    for report in reports:
        for row in report['streams']:
            if row['packets_per_second'] is not None:grouped[(row['layer'],row['channel'],row['path'],row['phase'])].append(row['packets_per_second'])
    return [{'stream':list(k),'trials':len(v),'mean_packet_hz':float(np.mean(v)),'sd_packet_hz':float(np.std(v,ddof=1)) if len(v)>1 else None} for k,v in grouped.items()]
