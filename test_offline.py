"""Local synthetic evaluation of actual YAML Jinja templates. No Home Assistant or KNX runtime."""
from pathlib import Path
import math
import yaml
from jinja2.nativetypes import NativeEnvironment
from jinja2 import StrictUndefined
from datetime import datetime, timezone

P=Path(__file__).resolve().parent
r1=yaml.safe_load((P/'template_R1_stagionale_R2_2.yaml').read_text())
r2=yaml.safe_load((P/'template_R2_2_append.yaml').read_text())
old=yaml.safe_load((P/'rollback/template_R2_1_append.yaml').read_text())
assert yaml.safe_load((P/'template_ByMe_Climate_R2_2_blocco.yaml').read_text()) == r1+r2
for f in P.rglob('*.yaml'): yaml.safe_load(f.read_text())
env=NativeEnvironment(undefined=StrictUndefined)
env.tests['integer']=lambda x:type(x) is int

def is_number(x):
    try: return not isinstance(x,bool) and math.isfinite(float(x))
    except (ValueError,TypeError,OverflowError): return False
env.globals['is_number']=is_number
now=datetime(2026,12,1,20,0,tzinfo=timezone.utc)
env.globals['now']=lambda:now

def as_timestamp(x,default=None):
    try: return (x if isinstance(x,datetime) else datetime.fromisoformat(x)).timestamp()
    except (ValueError,TypeError): return default
env.globals['as_timestamp']=as_timestamp
states={}; attrs={}
env.globals.update(states=lambda e:states.get(e,'unknown'),has_value=lambda e:states.get(e,'unknown') not in ('unknown','unavailable',None),state_attr=lambda e,k:attrs.get(e,{}).get(k),is_state=lambda e,s:states.get(e)==s)
cache={}
def render(x,ctx=None):
    if not isinstance(x,str) or '{{' not in x: return x
    if x not in cache:cache[x]=env.from_string(x)
    return cache[x].render(**(ctx or {}))
def all_templates(v):
    if isinstance(v,str) and ('{{' in v or '{%' in v): yield v
    elif isinstance(v,dict):
        for val in v.values(): yield from all_templates(val)
    elif isinstance(v,list):
        for val in v: yield from all_templates(val)
T=list(all_templates(r1+r2));
for t in T:env.parse(t)
# Run the actual action sequences with synthetic replies; no real service calls.
def run(c,kind,prima,requested,dopo=None):
    ctx={'temperature':requested,'hvac_mode':requested,'prima':prima,'dopo':dopo}
    sent=None
    for a in c[kind]:
        if 'if' in a:
            expr=a['if'][0]['value_template']
            if 'dopo' in expr and dopo is None:return sent,'not_tested'
            if render(expr,ctx):return sent,'blocked' if sent is None else 'post_error'
        if 'variables' in a:
            for k,v in a['variables'].items():ctx[k]=render(v,ctx)
        if a.get('action')=='knx.send':
            assert a['data']['response'] is False
            assert sent is None
            sent=render(a['data']['payload'],ctx)
            assert len(sent)==4 and all(type(v) is int and 0<=v<=255 for v in sent),sent
    return sent,'ok'

counts={'encoder_flags':0,'winter_regression':0,'decode':0,'state':0,'bounds':0,'bad_response':0,'post_read':0}
for i,(c,b,s) in enumerate(zip(r2[0]['climate'],old[0]['climate'],r1)):
    src=['1.0.4','1.0.39','1.0.6'][i]; addr=['1/4/122','1/4/130','1/4/138'][i]; zone=['giorno','notte','bagni'][i]
    for k in ['set_temperature','set_hvac_mode']:
        assert [x['data']['address'] for x in c[k] if x.get('action') in ('knx.read','knx.send')]==[addr]*3
    for byte in range(256):
        seasonal=32 if byte & 32 else 0; base=byte&127; manual=base in (22,54); allowed=base in (16,22,24,48,54,56)
        raw=150; timer=6; resp={'source':src,'payload':[byte,raw,128+timer,55]}
        want=[22+seasonal,33,160 if not seasonal else 110,timer] if manual else None
        assert run(c,'set_temperature',resp,21)[0]==want,(byte,'temp')
        counts['encoder_flags']+=1
        for requested,code in [('off',16),('heat',22),('cool',22),('auto',24)]:
            expected=[code+seasonal,33,raw,timer] if allowed and requested in (['off','cool','auto'] if seasonal else ['off','heat','auto']) else None
            assert run(c,'set_hvac_mode',resp,requested)[0]==expected,(byte,requested)
            counts['encoder_flags']+=1
        if not seasonal:
            for kind,requested in [('set_temperature',21),('set_hvac_mode','off'),('set_hvac_mode','heat'),('set_hvac_mode','auto')]:
                assert run(c,kind,resp,requested)[0]==run(b,kind,resp,requested)[0]
                counts['winter_regression']+=1
    for seasonal in [0,32]:
        for raw in range(256):
            p=[22+seasonal,raw,134,55]; tr={'payload':p,'source':src}
            assert render(s['sensor'][1]['state'],{'trigger':tr})==((raw+(100 if seasonal else 50))/10 if raw<=250 else None)
            assert render(s['sensor'][0]['state'],{'trigger':tr})==21.1
            counts['decode']+=1
        for mode, name in [(0,'off'),(1,'forced_off'),(6,'manuale'),(8,'automatico')]:
            for relay in (0,128):
                p=[16+seasonal+mode+relay,150,134,55]; tr={'payload':p,'source':src}; sensor=s['sensor'][2]; e='sensor.byme_climate_'+zone+'_modalita'
                states[e]=render(sensor['state'],{'trigger':tr});attrs[e]={k:render(v,{'trigger':tr}) for k,v in sensor['attributes'].items()}
                states['sensor.byme_climate_'+zone+'_temperatura']='21.1';states['sensor.byme_climate_'+zone+'_setpoint']=str(render(s['sensor'][1]['state'],{'trigger':tr}))
                assert states[e]==name
                assert render(c['availability']) is True
                assert render(c['hvac_modes'])==(['off','cool','auto'] if seasonal else ['off','heat','auto'])
                assert render(c['hvac_mode'])=={0:'off',1:'off',6:'cool' if seasonal else 'heat',8:'auto'}[mode]
                assert render(c['hvac_action'])==('off' if mode in (0,1) else ('cooling' if seasonal else 'heating') if relay else 'idle')
                assert render(c['attributes']['byme_blocco_energetico'])==(mode==1)
                assert render(c['attributes']['byme_stagione'])==('condizionamento' if seasonal else 'riscaldamento')
                assert render(c['attributes']['byme_setpoint_min'])==(10 if seasonal else 5)
                assert render(c['attributes']['byme_setpoint_max'])==(35 if seasonal else 30)
                counts['state']+=1
        # All manual setpoints at one tenth degree including invalid boundary values.
        lo,hi=(100,350) if seasonal else (50,300)
        resp={'source':src,'payload':[22+seasonal,150,134,55]}
        for x in range(lo-1,hi+2):
            p=run(c,'set_temperature',resp,x/10)[0]
            assert p==([22+seasonal,33,x-lo,6] if lo<=x<=hi else None),(seasonal,x,p)
            counts['bounds']+=1
        # Real source/length/type/raw range guard; includes bool and mapping cases.
        for bad in [None,{}, {'source':'1.0.99','payload':[22+seasonal,150,134,55]}, {'source':src,'payload':[22+seasonal,150,134]}, {'source':src,'payload':[22+seasonal,True,134,55]}, {'source':src,'payload':[22+seasonal,256,134,55]}, {'source':src,'payload':[22+seasonal,251,134,55]}, {'source':src,'payload':'abcd'}, {'source':src,'payload':{0:22+seasonal,1:150,2:134,3:55}}]:
            for kind,requested in [('set_temperature',21),('set_hvac_mode','auto')]:
                assert run(c,kind,bad,requested)[0] is None
                counts['bad_response']+=1
        # Postcondition: correct reply, season changed, forced-off, wrong timer, wrong source.
        for kind,req in [('set_temperature',25),('set_hvac_mode','auto'),('set_hvac_mode','off')]:
            sent,_=run(c,kind,resp,req); assert sent
            result={'source':src,'payload':[sent[0],sent[2],128+sent[3],55]}
            assert run(c,kind,resp,req,result)==(sent,'ok'); counts['post_read']+=1
            for field,value in [(0,sent[0]^32),(0,17+seasonal),(2,128+((sent[3]+1)%128))]:
                bad={'source':src,'payload':result['payload'].copy()};bad['payload'][field]=value
                assert run(c,kind,resp,req,bad)==(sent,'post_error');counts['post_read']+=1
            assert run(c,kind,resp,req,dict(result,source='1.0.99'))==(sent,'post_error');counts['post_read']+=1
            if kind=='set_temperature':
                bad={'source':src,'payload':result['payload'].copy()};bad['payload'][1]=(sent[2]+1)%251
                assert run(c,kind,resp,req,bad)==(sent,'post_error');counts['post_read']+=1
print('YAML parse: OK; Jinja syntax:',len(T),'expressions OK')
for k,v in counts.items():print(k,':',v,'PASS')
print('TOTAL:',sum(counts.values()),'synthetic cases/checks PASS')
print('Not a Home Assistant runtime test and no real KNX traffic.')
