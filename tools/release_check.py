"""Run the release regression gate locally without real SDL or network hardware.
Default: all unit tests. --full also runs three solo and eleven LAN stub
checks and the static/solo-AI track audit. A PASS is not v1.0 play acceptance.
"""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true');a=p.parse_args()
    checks=[['-m','unittest','discover','-s','tests']]
    if a.full:
        checks.extend([['tools/smoke_control_flow.py',*flags] for flags in ([],['--trail'],['--mountain'])])
        checks.extend([['tools/smoke_lan.py',mode] for mode in ('host','client','replay','race-host','race-client','coast-host','coast-client','coast-replay','coast-race-host','coast-race-client','menu-host')])
        checks.append(['tools/track_audit.py','--simulate'])
    failed=[]
    for args in checks:
        print('\nCHECK:', ' '.join(args),flush=True)
        if subprocess.run([sys.executable,*args],cwd=ROOT).returncode:failed.append(args)
    print(f'Checks passed: {len(checks)-len(failed)}/{len(checks)}. Physical SDL, audio and multi-PC LAN acceptance are separate.')
    for args in failed:print('FAIL:', ' '.join(args))
    return bool(failed)

if __name__=='__main__':sys.exit(main())
