"""One exact native owner graph shared by all CT73 versioned consumers."""
from pathlib import Path
import run as launcher
import pins
ROOT = Path(__file__).resolve().parent
for name, sha in pins.UPSTREAM.items():
    launcher.checked(ROOT.parent / name, sha)
base = launcher.load_checked('_ct73_original_set', ROOT.parent / 'formal_activation_set_consumption_v1/validate_formal_set.py', pins.UPSTREAM['formal_activation_set_consumption_v1/validate_formal_set.py'])

import json

def check_source():
    catalogue=json.loads((ROOT/'catalog.json').read_text())
    if catalogue['revision']!=launcher.REVISION or len(catalogue['sources'])!=4:
        raise RuntimeError('CT73 authority selection drift')
    expected=(('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','## Module content and installation'),('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','After Kernel freeze, Formal Module Admission Authority issues'),('11_ARCHITECTURE_ACCEPTANCE.md','## Closed Gate subject branches'),('12_EXTENSION_AND_KERNEL_FREEZE.md','## Formal activation, deployment and production'))
    for row,(name,start) in zip(catalogue['sources'],expected):
        if row['member']!=name or row['start']!=start:raise RuntimeError('CT73 authority selector drift')
        text=launcher.checked(launcher.BLUEPRINT/name,row['sha256']).decode()
        content=start+text.split(start,1)[1]
        if row['end'] is not None:content=content.split(row['end'],1)[0]
        if row['content']!=content:raise RuntimeError('CT73 authority projection drift')
    launcher.blueprint_check()

check_source()
