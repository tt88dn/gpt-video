"""Two original struck-metal timbres. A dry mono calibration, not a stereo master."""
from functools import lru_cache

import numpy as np

from lab.core import RATE, SPF, require

TONES=('coral','aqua')
RING=22
PAN=.48
LIMIT=.04


@lru_cache(maxsize=2)
def voice(tone):
    """A warm D4 and a brighter A4. Different decays, equal integrated energy."""
    t=np.arange(RING*SPF)/RATE
    low=tone=='coral'
    f=293.664768 if low else 440.
    modes=[(1,1,5.2 if low else 10.6), (1.009,.13,12), (2.006,.44,9),
           (2.742,.23,17), (4.071,.18,20), (5.408,.081,31), (8.37,.043,42)]
    wave=sum(amp*np.sin(2*np.pi*(f*ratio*t+.025*(1-np.exp(-69*t))))*np.exp(-rate*t)
             for ratio,amp,rate in modes)
    wood=np.sin(2*np.pi*(148*t+.58*(1-np.exp(-90*t))))*np.exp(-57*t)
    dust=np.random.default_rng(441 if low else 887).normal(size=len(t))
    tap=np.convolve(dust,np.hanning(19)/9,'same')*np.exp(-175*t)
    wave=(wave+.5*wood+.76*tap)*(1-np.exp(-1160*t))
    wave[-SPF:]*=np.cos(np.linspace(0,np.pi/2,SPF))**2
    wave*=.061/np.sqrt(np.mean(wave**2))
    wave.setflags(write=False)
    return wave


def strikes(b):
    return sorted(set(b['coral']+b['aqua']))


def synth(b,*,stale=False):
    mix=np.zeros((b['frames']*SPF,2))
    for i,tone in enumerate(TONES):
        for f in b[tone]:
            turns=sum(end<=f for start,end in b['turns']) if not stale else 0
            p=PAN*(2*i-1)*(-1)**(turns+(b['listener']=='backstage'))
            mix[f*SPF:(f+RING)*SPF]+=voice(tone)[:,None]*[1-p,1+p]
    return mix


def fit(bank,channels):
    """Solve for two channel gains per named dry stem, on a single video frame."""
    require(np.isfinite(bank).all() and np.isfinite(channels).all(),'unknown: nonfinite')
    coeff,_,rank,s=np.linalg.lstsq(bank,channels,rcond=None)
    require(rank==bank.shape[1] and s[0]<=8*s[-1] and s[-1]>.04,
            'unknown: inseparable tone bank')
    residual=np.sqrt(np.mean((channels-bank@coeff)**2))
    strength=np.sqrt(np.mean(channels**2))
    require(strength>.001 and residual<=.08*strength,'unknown: low confidence mixture')
    require(np.all(np.abs(coeff.mean(axis=1)-1)<=.06),'unknown: missing or altered tone')
    return (coeff[:,1]-coeff[:,0])/coeff.sum(axis=1),float(residual/strength),float(s[0]/s[-1])


def direction(pan):
    require(np.isfinite(pan) and abs(abs(pan)-PAN)<LIMIT-.001,
            'unknown: centred or uncalibrated direction')
    return 1 if pan>0 else -1


def observe(b,pcm):
    """Read both channels at once, including each frame of a ringing chord."""
    require(isinstance(pcm,np.ndarray) and pcm.shape==(b['frames']*SPF,2) and np.isfinite(pcm).all()
            and np.max(np.abs(pcm))<.98,'unknown: invalid PCM')
    heard={}
    timings=[]
    occupied=np.zeros(len(pcm),bool)
    peaks=[0.,0.]
    for f in strikes(b):
        tones=[tone for tone in TONES if f in b[tone]]
        sl=slice(f*SPF,(f+RING)*SPF)
        occupied[sl]=True
        bank=np.column_stack([voice(t) for t in tones])
        # Check the onset independently of channel power. Include real pre-roll.
        dry=bank[:SPF*4].sum(axis=1)
        mono=pcm[f*SPF-16:(f+4)*SPF+16].mean(axis=1)
        spectrum=np.exp((-2j*np.pi/RATE)*np.arange(len(dry))[:,None]*[293.664768,440.])
        fundamental=np.abs(np.mean(spectrum*mono[16:-16,None],axis=0))
        require(all((amp>.03 if t in tones else amp<.012)
                    for t,amp in zip(TONES,fundamental)),f'unknown: missing or inseparable tone F{f}')
        lag=int(np.argmax(np.correlate(mono,dry,'valid')))-16
        require(lag==0,f'unknown: attack displacement F{f}')
        pans={t:[] for t in tones}
        for i in range(RING):
            block=slice(i*SPF,(i+1)*SPF)
            ps,res,condition=fit(bank[block],pcm[sl][block])
            peaks=[max(x,y) for x,y in zip(peaks,[res,condition])]
            for t,p in zip(tones,ps):
                direction(p)
                pans[t].append(float(p))
        # A quiet-side, one-sample slip can leave the mono correlation peak at zero.
        # Subtract companion voices with the observed gains, not the requested pan.
        start=pcm[f*SPF-16:(f+4)*SPF+16].astype(float)
        basis=np.pad(bank[:len(dry)+16],((16,0),(0,0)))
        models=[]
        for j,t in enumerate(tones):
            pan=np.repeat(pans[t][:5],SPF)[:len(dry)+16]
            pan=np.pad(pan,(16,0))
            models.append(basis[:,j,None]*np.column_stack([1-pan,1+pan]))
        remainder=start-sum(models)
        for j,t in enumerate(tones):
            isolated=remainder+models[j]
            offsets=[int(np.argmax(np.correlate(isolated[:,ch],bank[:len(dry),j],'valid')))-16
                     for ch in (0,1)]
            require(offsets==[0,0],f'unknown: source timing F{f} {t}')
            timings.append(dict(frame=f,tone=t,channel_lag=offsets))
        heard[f]=pans
    quiet=pcm[~occupied].reshape(-1,SPF,2)
    noise=float(np.sqrt(np.mean(quiet.astype(float)**2,axis=(1,2))).max())
    require(noise<=.0005,'unknown: unexpected audio outside attacks')
    return heard,dict(max_relative_residual=peaks[0],max_condition=peaks[1],
                      max_rest_rms=noise,peak=float(abs(pcm).max()),attack_lag_samples=0,onsets=timings)


def inspect(b,heard,observed=None):
    """Return every wrong source, not just the net balance of a chord."""
    require(sorted(heard)==strikes(b),'unknown: incomplete attack list')
    faults=[]
    for f,notes in heard.items():
        require(set(notes)=={t for t in TONES if f in b[t]},'unknown: incomplete voices')
        for tone,ps in notes.items():
            require(len(ps)==RING,'unknown: incomplete ring')
            # Normal CLI passes only if BOTH media streams independently fit this score.
            # A paired replay also checks pans against offsets measured in the picture.
            if observed is None:
                side=(-1 if tone=='coral' else 1)*(-1 if 112<=f<200 else 1)
            else:
                require((f,tone) in observed,'unknown: missing strike')
                x=observed[f,tone]
                require(np.isfinite(x) and abs(x)>100,'unknown: centred bell')
                side=1 if x>0 else -1
            if b['listener']=='backstage':
                side=-side
            wrong=[f+i for i,p in enumerate(ps) if direction(p)!=side]
            if wrong:
                faults.append(dict(strike=f,tone=tone,frames=wrong))
    return faults


def check_audio(b,pcm):
    heard,report=observe(b,pcm)
    faults=inspect(b,heard)
    if faults:
        raise ValueError(f'pan mismatch F{faults[0]["strike"]} ({len(faults)} sources)')
    return dict(**report,listener=b['listener'],tones=10,overlapping=[56,120,144],
                fit='numpy.linalg.lstsq',numpy=np.__version__,pan_target=PAN,tolerance=LIMIT,guard=.001,
                pans=[dict(frame=f,tone=t,low=min(ps),high=max(ps)) for f,notes in heard.items()
                      for t,ps in notes.items()])
