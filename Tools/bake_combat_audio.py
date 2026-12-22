"""Bake original, deterministic combat sound effects as mono PCM WAVs."""
from math import exp, pi, sin
from pathlib import Path
from random import Random
import struct
import wave

RATE = 22050
OUTPUT = Path(__file__).resolve().parents[1] / 'Assets/Resources/Combat'
OUTPUT.mkdir(parents=True, exist_ok=True)


def make(name, duration, frequencies, strike, sweep, grit):
    random = Random(name)
    filtered = 0
    samples = []
    for i in range(round(duration * RATE)):
        t = i / RATE
        n = random.uniform(-1, 1)
        filtered = .85*filtered + .15*n
        rise = min(1, t/.006)
        metal = sum(sin(2*pi*f*t + .18*sin(t*130))*exp(-t*(17+j*9))
                    for j, f in enumerate(frequencies)) / max(1, len(frequencies))
        body = sin(2*pi*(98*t - 85*t*t))*exp(-40*t)
        swish = (n*.22+filtered*.78) * sin(pi*t/duration)**1.3
        sample = rise*(strike*(metal*.69+body*.38) + sweep*swish + grit*(n-filtered)*exp(-t*40))
        samples.append(round(max(-1,min(1,sample))*26000))
    with wave.open(str(OUTPUT/(name+'.wav')), 'wb') as out:
        out.setparams((1, 2, RATE, len(samples), 'NONE', 'not compressed'))
        out.writeframes(struct.pack(f'<{len(samples)}h',*samples))


make('Swing', .19, (183,343,599), .09, .80, .06)
make('Impact', .21, (91,163,471), .92, .09, .38)
make('Dodge', .28, (69,118), .19, .78, .08)
make('Parry', .42, (487,829,1463,2311,3197), 1.05, .08, .56)
make('Hurt', .21, (76,139,271), .70, .30, .22)
