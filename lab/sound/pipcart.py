"""Small wooden knocks, a spring snap and a rolling release. No sample files."""
import numpy as np

from lab.core import RATE, SPF, require

CUES=(8,48,96,144,192,224)


def synth(b):
    stereo=np.zeros((288*SPF,2))
    rng=np.random.default_rng(465)
    for j,(f,hz,gain,pan) in enumerate(zip(CUES,(216,282,647,174,283,768),
            (.24,.6,.58,.26,.4,.38),(-.2,.13,.02,.26,.18,.08))):
        t=np.arange(28*SPF)/RATE
        # Modal body with a short pitch fall, brushed contact and a quiet double.
        noise=np.convolve(rng.normal(size=t.size),np.hanning(13)/7,'same')
        sound=.46*noise*np.exp(-t/.022)
        for i,h in enumerate((1.,1.87,3.19,5.33)):
            phase=2*np.pi*h*hz*(t+.00052*(1-np.exp(-t/.002)))
            life=(.19 if j==5 else .044)/(1+.6*i)
            sound+=np.sin(phase)*np.exp(-t/life)/(i+1.8)
        sound*=(1-np.exp(-t/.00032))*np.minimum(1,(t[-1]-t)*20)
        delay=527+j*35
        sound[delay:]+=.21*sound[:-delay]
        snd=gain*np.tanh(1.37*sound)
        stereo[f*SPF:f*SPF+len(t)]=snd[:,None]*[1-pan,1+pan]
    t=np.arange(64*SPF)/RATE
    air=np.convolve(rng.normal(size=t.size),np.hanning(33)/16,'same')
    pulses=(.5+.5*np.cos(2*np.pi*(5*t+7*t*t)))**12
    level=np.sin(np.pi*t/t[-1])**1.8
    stereo[-len(t):]+=(air*level*(.09+.22*pulses))[:,None]*np.c_[1.12-.6*t,.72+.6*t]
    return stereo


def check_audio(b,decoded):
    reference=synth(b)
    require(isinstance(decoded,np.ndarray) and decoded.shape==reference.shape and
            np.isfinite(decoded).all(),'unknown: stereo length or samples')
    x=np.asarray(decoded,dtype=np.float64)
    require(abs(x).max()<.95,'foley peak')
    lags=[]
    for f in CUES:
        for side in range(2):
            i=f*SPF
            template=reference[i:i+2*SPF,side]
            observed=x[i-SPF:i+3*SPF,side]
            score=np.correlate(observed,template,'valid')
            lag=int(np.argmax(score))-SPF
            require(abs(lag)<=2,f'click displacement F{f} channel {side}: {lag}')
            lags.append(lag)
    # With the click times pinned, also check the rolling sound and the gaps.
    err=np.sqrt(np.mean(((x-reference)**2).reshape(288,SPF,2),axis=1))
    require(np.max(err)<.015,'foley residual')
    return dict(click_frames=list(CUES),lag_samples_by_channel=lags,
                max_frame_error_rms=round(float(err.max()),7),
                peak=round(float(abs(x).max()),6),samples_per_channel=len(x))
