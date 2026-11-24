#!/bin/sh
# usage: run.sh "names" yaw viewyaw "pitches" pullk pullc crease
python - "$@" <<'PY'
import sys
a=sys.argv[1:]
s=open('shoot.cs',encoding='utf-8').read()
names=','.join('"%s"'%n for n in a[0].split())
s=s.replace('NAMES',names).replace('VIEWYAW',a[2]+'f').replace('YAW',a[1]+'f').replace('PITCHES','new float[]{'+','.join(p+'f' for p in a[3].split())+'}').replace('PULL_K',a[4]+'f').replace('PULL_C',a[5]+'f').replace('CREASE',a[6]+'f')
s='GenData.Build();\n'+s
open('shoot_run.cs','w',encoding='utf-8').write(s)
PY
python mc.py file shoot_run.cs 2>/dev/null
