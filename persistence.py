"""Local record validation and atomic writes. No game-state changes."""
import json
import math
import os
import tempfile
from pathlib import Path


def valid_time(value):
    return type(value) in (int,float) and 0 <= value <= 1e9 and math.isfinite(value)


def clean_records(data):
    if not isinstance(data,dict): return {}
    clean={}
    for key,record in data.items():
        if not isinstance(key,str) or not isinstance(record,dict) or not valid_time(record.get('best')):
            continue
        splits=record.get('splits',[])
        if not isinstance(splits,list) or not all(valid_time(v) for v in splits): splits=[]
        clean[key]={'best':record['best'],'splits':splits,'medal':record.get('medal','') if isinstance(record.get('medal',''),str) else ''}
    return clean


def read_records(path):
    try:
        return clean_records(json.loads(Path(path).read_text(encoding='utf-8')))
    except (OSError,ValueError,RecursionError): return {}


def write_records(path,records):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    # Unique temporary file; not a concurrent record merge or lock.
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix=path.name+'.',suffix='.tmp',delete=False) as f:
            tmp=Path(f.name); json.dump(clean_records(records),f,indent=2,allow_nan=False)
        os.replace(tmp,path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)
