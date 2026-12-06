"""Original synthesized ambience and foley for the Clip4U storm review cut."""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np


def make(path):
    sr=22050
    rng=np.random.default_rng(418)
    n=150*sr
    a=np.zeros(n,dtype=np.float32)

    def tone(at, length, hz, volume, decay=1.0):
        start=int(at*sr); size=min(int(length*sr),n-start)
        if size<=0:return
        t=np.arange(size,dtype=np.float32)/sr
        env=np.minimum(1,t/.04)*np.minimum(1,(length-t)/.15)*np.exp(-t*decay)
        a[start:start+size]+=volume*np.sin(2*np.pi*hz*t)*env

    def noise(at,length,volume):
        start=int(at*sr);size=min(int(length*sr),n-start)
        if size<=0:return
        v=rng.standard_normal(size).astype(np.float32)
        # Smoothed noise resembles distant weather, not a borrowed recording.
        v=np.convolve(v,np.ones(120,dtype=np.float32)/120,mode='same')
        env=np.sin(np.linspace(0,np.pi,size))**2
        a[start:start+size]+=volume*v*env

    for start in np.arange(0,150,8):
        root=[110,98,130.81,116.54][int(start/8)%4]
        for ratio in (1,1.2,1.5):tone(float(start),7.7,root*ratio,.018,.09)
        tone(float(start),4,root/2,.027,.3)
    for beat in np.arange(0,150,1.5):
        tone(float(beat),.45,63,.014,5)
    for beat in np.arange(70,82,.9):
        tone(float(beat),.4,59,.025,7)
    for at in (10,70,122):
        for ratio in (1,1.37,2.3):tone(at,4.2,72*ratio,.07,.7)
    for at in (94,99,107,114,123,149):
        noise(at,4,.34 if at in (123,149) else .16)
        tone(at,3,49,.08,1)
    for at in np.arange(30,120,2.8):noise(float(at),2.2,.045)
    a[:int(.5*sr)]*=np.linspace(0,1,int(.5*sr))
    a[-int(1.5*sr):]*=np.linspace(1,0,int(1.5*sr))
    a=np.clip(a,-.8,.8)
    Path(path).write_bytes((a*32767).astype('<i2').tobytes())


if __name__=='__main__':
    make(sys.argv[1])
