"""Exact zero-phase cosine folding; floating numbers are display only."""
from fractions import Fraction
import math
import re

NUM=re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[0-9]+)")


def hz(s,positive=False):
    if not isinstance(s,str) or len(s)>40 or NUM.fullmatch(s) is None:
        raise ValueError("enter nonnegative decimal or fraction")
    value=Fraction(s)
    if value>1_000_000 or positive and not value:
        raise ValueError("frequency outside the supported range")
    return value


def residual(f,fs):
    half=fs/2
    return (f+half)%fs-half


def phase_amplitude(f,t):
    phase=(f*t)%1
    phase=min(phase,1-phase)   # Cosine is even and periodic.
    return round(math.cos(math.tau*float(phase)),12)


def truth(source,rate,count=16):
    if type(count) is not int or not 1<=count<=256:
        raise ValueError("sample count outside 1..256")
    f,fs=hz(source),hz(rate,True)
    signed=residual(f,fs)
    alias=abs(signed)
    points=[]
    for n in range(count):
        t=n/fs
        points.append({"n":n,"time_s":str(t),"value":phase_amplitude(f,t),
                       "alias_value":phase_amplitude(alias,t)})
    return {"schema":"athena.truth.v1","assumptions":"one uniform zero-phase real cosine",
            "source_hz":str(f),"sample_rate_hz":str(fs),"signed_residual_hz":str(signed),
            "apparent_hz":str(alias),"nyquist_hz":str(fs/2),"points":points,
            "unique_source_inferred":False}
