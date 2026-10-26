"""Read-only observation of actual frozen batch calls; no expected strategy copy."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from az03_native.compare import sha256
from az03_native.replay_pack import STAGE_FIELDS, dump, inventory
from az03_native.strategy_vectors import ORACLE, input_cases

# Reuse the reviewed projection schema; only field serialization lives outside
# the frozen functions. Every candidate/gate below is observed from real returns.
PROJECT = ORACLE[ORACLE.index("def project(s):") : ORACLE.index("result={}")]
WORKER = (
    r"""
import json,sys,time,hashlib
from pathlib import Path
from bisect import bisect_left,bisect_right
from datetime import datetime,UTC
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'bytes/src'))
from indicators.domain import Candle,SymbolSpec,json_safe
from indicators.opening_range import scan as opening_scan
from indicators.s04 import sources
from indicators.shared_source_book import prepare_source
from indicators.shared_source_trend import filter_sources
from indicators.shared_source_m5_protection import timeline,protect_sources
from indicators.ob_pdh_ifvg import order_block_source
from az03_mt5.strategy import scan as strategy_scan
"""
    + PROJECT
    + r"""
request=json.load(sys.stdin)
fields=request['fields']
def observe(bars,h1,spec):
 result={key:[] for key in fields}
 def observer(frame,event,value):
  if event!='return': return
  code=frame.f_code
  if code is sources.__code__:
   result['s04']=[project(s) for s in value['setups']]
   result['h1_decisions']=value['context_decisions']
   result['daily_decisions']=value['daily']['decisions']
   result['ifvg_decisions']=value['ifvg_decisions']
  elif code is opening_scan.__code__:
   result['opening']=[project(s) for s in value['setups']]
   result['opening_decisions']=value['decisions']
  elif code is prepare_source.__code__:
   result['prepared'].append(project(value))
  elif code is filter_sources.__code__:
   result['trend']=[project(s) for s in value['setups']]
   result['trend_decisions']=value['trend_decisions']
   result['trend_merge']=value['merge_decisions']
  elif code is timeline.__code__:
   result['protection_timeline']=value['decisions']
  elif code is protect_sources.__code__:
   mode=frame.f_locals['rule'].mode
   prefix='required' if mode=='s04_required' else 'optional'
   result['required' if prefix=='required' else 'setups']=[project(s) for s in value['setups']]
   result[prefix+'_protection']=value['protection_decisions']
   result[prefix+'_merge']=value['merge_decisions']
  elif code is order_block_source.__code__:
   # Physical native source emits raw candidates then source sweep gates per close.
   result['block_decisions']=value['block_decisions']+value['decisions']
 old=sys.getprofile()
 try:
  sys.setprofile(observer)
  final=strategy_scan(bars,h1,spec)
 finally: sys.setprofile(old)
 assert json_safe([project(s) for s in final])==json_safe(result['setups'])
 return json_safe(result)

def rows(values,tf):
 return [Candle('NAS100',tf,datetime.fromtimestamp(r[0],UTC),*r[1:]) for r in values]

def read_tsv(path,tf):
 bars=[]; identities=[]
 with open(path,encoding='utf-8') as stream:
  for line in stream:
   r=line.rstrip('\n').split('\t')
   bars.append(Candle('NAS100',tf,datetime.fromtimestamp(int(r[1]),UTC),
    *[float(v) for v in r[2:7]],None if r[7]=='null' else float(r[7])))
   identities.append((r[0],[] if r[9]=='' else [r[9]]))
 return bars,identities

def assign(observed,bars,h1,identities):
 closes=[b.close_time for b in bars]
 result=[{key:[] for key in fields} for _ in bars]
 for field,values in observed.items():
  for item in values:
   stamp=item.get('inversion_time') or item.get('known_at') or item.get('decision_time')
   index=bisect_left(closes,datetime.fromisoformat(stamp))
   if index>=len(bars): raise ValueError('future frozen decision '+field)
   result[index][field].append(item)
 # Underlying batch OB journals are separate arrays; preserve each source array's
 # order and concatenate at each close, matching the native physical call boundary.
 h1_closes=[b.close_time for b in h1]
 return [dict(kind='close',sequence=i,id=identities[i][0],open=int(b.open_time.timestamp()),
  close=int(b.close_time.timestamp()),h1_cursor=bisect_right(h1_closes,b.close_time),
  quality=identities[i][1],stages=result[i]) for i,b in enumerate(bars)]

def process(name,bars,h1,spec,identities,binding,output,checkpoints):
 started=time.perf_counter(); observed=observe(bars,h1,spec)
 batch_seconds=time.perf_counter()-started
 projected=assign(observed,bars,h1,identities)
 checks=0
 for point in checkpoints:
  prefix_h1=[b for b in h1 if b.close_time<=bars[point-1].close_time]
  prefix=assign(observe(bars[:point],prefix_h1,spec),bars[:point],prefix_h1,identities[:point])
  if prefix!=projected[:point]:
   for i,(a,b) in enumerate(zip(prefix,projected)):
    if a!=b:
     raise ValueError('frozen batch prefix causality mismatch '+name+' close='+str(i))
  checks+=1
 path=Path(output)/(name+'.jsonl')
 with path.open('w',encoding='utf-8',newline='\n') as stream:
  stream.write(json.dumps(dict(kind='header',version='az03-replay-v1',binding=binding))+'\n')
  for row in projected: stream.write(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n')
  stream.write(json.dumps(dict(kind='footer',complete=True,closes=len(bars),
   h1_consumed=projected[-1]['h1_cursor']))+'\n')
 return dict(prefix_checks=checks,batch_seconds=batch_seconds,closes=len(bars),
  stage_counts={key:len(value) for key,value in observed.items()})

output=Path(request['output']); output.mkdir(parents=True,exist_ok=True)
result={}
if 'cases' in request:
 for name,case in request['cases'].items():
  bars,h1=rows(case['m5'],'M5'),rows(case['h1'],'H1')
  identities=[(str(9007199254740993+i),[]) for i in range(len(bars))]
  result[name]=process(name,bars,h1,SymbolSpec(),identities,{},output,[max(1,len(bars)//2)])
else:
 pack=Path(request['pack']); manifest=json.loads((pack/'manifest.json').read_text())
 bars,identities=read_tsv(pack/'m5.tsv','M5'); h1,_=read_tsv(pack/'h1.tsv','H1')
 result['reference']=process('reference',bars,h1,SymbolSpec(**json.loads((pack/'spec.json').read_text())),
  identities,manifest['binding'],output,manifest['checkpoints'])
loaded=[]
for name,module in list(sys.modules.items()):
 path=getattr(module,'__file__',None)
 if path and (name in ('indicators','az03_mt5') or name.startswith(('indicators.','az03_mt5.'))):
  path=Path(path).resolve()
  if not path.is_relative_to(root/'bytes/src'):
   raise ValueError('project import escaped frozen source')
  loaded.append(path.relative_to(root/'bytes').as_posix())
print(json.dumps(dict(cases=result,loaded=sorted(set(loaded)))))
"""
)


def _run(frozen, output, **request):
    started = time.perf_counter()
    frozen, output = Path(frozen).resolve(), Path(output).resolve()
    if output.is_relative_to(frozen):
        raise ValueError("reference output cannot modify frozen bytes")
    manifest = json.loads((frozen / "manifest.json").read_text())
    for name, info in manifest["files"].items():
        source = (frozen / "bytes" / name).resolve()
        if not source.is_relative_to(frozen / "bytes") or sha256(source) != info["sha256"]:
            raise ValueError("frozen source hash mismatch: " + name)
    process = subprocess.run(
        [sys.executable, "-I", "-B", "-c", WORKER, str(frozen)],
        input=json.dumps(dict(output=str(output), fields=STAGE_FIELDS, **request)),
        text=True,
        capture_output=True,
        timeout=3600,
    )
    if process.returncode:
        raise ValueError(process.stderr)
    payload = json.loads(process.stdout)
    if not set(payload["loaded"]) <= manifest["files"].keys():
        raise ValueError("loaded frozen source absent from manifest")
    # The process cannot mutate reference bytes unnoticed.
    for name, info in manifest["files"].items():
        if sha256(frozen / "bytes" / name) != info["sha256"]:
            raise ValueError("frozen source changed during observation")
    result = {
        "algorithm": "untouched frozen az03_mt5.strategy.scan",
        "frozen_manifest_sha256": sha256(frozen / "manifest.json"),
        "loaded_reference_files": payload["loaded"],
        "stage_fields": STAGE_FIELDS,
        "wrapper_sha256": sha256(Path(__file__)),
        "projection_source_sha256": sha256(Path(__file__).with_name("strategy_vectors.py")),
        "worker_sha256": hashlib.sha256(WORKER.encode()).hexdigest(),
        **payload,
    }
    sources = output / "observation-sources"
    sources.mkdir(exist_ok=True)
    for name in ("replay_reference.py", "strategy_vectors.py"):
        (sources / name).write_bytes(Path(__file__).with_name(name).read_bytes())
    result["export_elapsed_seconds"] = time.perf_counter() - started
    return result


def export_synthetic(frozen, output):
    result = _run(frozen, output, cases=input_cases())
    result["synthetic_cases"] = len(result["cases"])
    result["prefix_checks"] = sum(case["prefix_checks"] for case in result["cases"].values())
    dump(Path(output) / "synthetic-observation.json", result)
    return result


def export_reference(frozen, pack):
    pack = Path(pack)
    result = _run(frozen, pack, pack=str(pack.resolve()))
    dump(pack / "reference-observation.json", result)
    manifest = json.loads((pack / "manifest.json").read_text())
    manifest["files"] = inventory(pack)
    dump(pack / "manifest.json", manifest)
    return result
