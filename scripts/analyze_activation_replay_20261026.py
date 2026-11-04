"""Correlate browser events with recorded native action intervals."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'.tools/context-activation-replay-20261026'


def main():
    files=[(p,json.loads(p.read_text())) for p in RAW.glob('browser-audit*.json')]
    v2=[(p,j) for p,j in files if j.get('version')=='activation-replay-v2']
    assert v2
    path,trace=max(v2,key=lambda item:len(item[1]['events']))
    actions=json.loads((RAW/'native-actions.json').read_text())
    events=trace['events']
    def correlate(t):
        active=[a['name'] for a in actions if a['started_wall_ms']<=t<=a.get('finished_wall_ms',a['started_wall_ms'])+100]
        earlier=[a for a in actions if a.get('finished_wall_ms',a['started_wall_ms'])<t]
        prior=max(earlier,key=lambda a:a.get('finished_wall_ms',a['started_wall_ms'])) if earlier else None
        return {'inside_action_or_100ms_delivery_window':active,
                'prior_action':prior['name'] if prior else None,
                'ms_after_prior_action':t-prior['finished_wall_ms'] if prior else None}
    timeline=[]
    for e in events:
        if e['kind'] in ['keydown','keyup','activation','submit','focusin','focusout','window-focus','window-blur']:
            timeline.append({'kind':e['kind'],'wall_time_ms':e['wall_time_ms'],'key':e.get('key'),
                'trusted':e.get('trusted'),'target':e.get('target'),'related':e.get('related'),
                'active':e.get('active'),'status':e.get('status'),**correlate(e['wall_time_ms'])})
    skip=next(e for e in events if e['kind']=='focusin' and e.get('target',{}).get('name')=='Skip to main content')
    loaded=max((e for e in events if e['wall_time_ms']<skip['wall_time_ms'] and 'Showing 1 through 50 of 137' in e.get('status','') and e['kind']=='state'),key=lambda e:e['wall_time_ms'])
    next_tab=next(a for a in actions if a['name']=='narrator-tab-to-table')
    summary={'trace_file':path.name,'version':trace['version'],'final_observed_url':trace['url'],
        'focus_reset_to_skip_ms':skip['wall_time_ms'],
        'focus_reset_after_result_ms':skip['wall_time_ms']-loaded['wall_time_ms'],
        'next_recorded_tab_after_reset_ms':next_tab['started_wall_ms']-skip['wall_time_ms'],
        'focus_reset_correlated_action':correlate(skip['wall_time_ms']),
        'observed_requests':[{'offset':r.get('offset'),'started_ms':r.get('started_ms'),'finished_ms':r.get('finished_ms')} for r in trace['context_requests']],
        'interpretation':'Focus was already on Skip before the later Tab; Tab then reached Discover. Actor causing intervening focus/reset and navigation is not established. No unsupported root-cause or clean-acceptance claim.',
        'gate_blocked':True,'scientific_approval':False}
    (RAW/'timestamp-correlation.json').write_text(json.dumps({'summary':summary,'timeline':timeline,'native_actions':actions},indent=2))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
