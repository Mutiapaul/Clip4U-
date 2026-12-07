"""Small original synthesized ambience and metal impact, no sampled music."""
import sys
from pathlib import Path
import numpy as np

def make(path):
 sr=22050;n=40*sr;a=np.zeros(n,dtype=np.float32)
 def tone(at,dur,hz,vol,decay=.2):
  start=int(at*sr);size=min(n-start,int(dur*sr));t=np.arange(size)/sr
  a[start:start+size]+=vol*np.sin(2*np.pi*hz*t)*np.exp(-t*decay)*np.minimum(1,t/.02)
 for at in range(0,40,5):
  for hz in (110,164.81,220):tone(at,4.9,hz,.014,.2)
 for at in (0,4,8,13,18,22,26,34):tone(at,.55,73,.045,4)
 # Original clang: inharmonic decaying partials and a brief plate resonance.
 for hz,vol in ((520,.18),(731,.11),(1073,.08),(1601,.05)):
  tone(20.15,1.7,hz,vol,3.3)
 tone(20.15,.3,81,.08,10)
 a[:int(.4*sr)]*=np.linspace(0,1,int(.4*sr))
 a[-int(1.5*sr):]*=np.linspace(1,0,int(1.5*sr))
 Path(path).write_bytes((np.clip(a,-.8,.8)*32767).astype('<i2').tobytes())

if __name__=='__main__':make(sys.argv[1])
