#!/usr/bin/env python3
"""Render the original One OS tones as small, loopable PCM audio files."""

from array import array
import math
from pathlib import Path
import sys
import wave


RATE = 24000
SOUNDS = Path(__file__).resolve().parents[1] / 'branding' / 'sounds'
SCORES = {
    'crystal': ((0, 587.33, .28), (.092, 880, .28)),
    'orbit': ((0, 440, .29), (.073, 659.25, .26), (.15, 783.99, .32)),
    'soft': ((0, 523.25, .31), (.10, 698.46, .28)),
    'drop': ((0, 784, .19), (.07, 392, .31)),
    'echo': ((0, 523.25, .25), (.14, 523.25, .32)),
    'spark': ((0, 659.25, .16), (.065, 987.77, .22)),
    'breeze': ((0, 392, .40), (.16, 523.25, .39)),
    'pulse': ((0, 293.66, .22), (.16, 440, .24)),
    'comet': ((0, 554.37, .22), (.09, 739.99, .22), (.18, 1108.73, .26)),
    'timer': ((0, 659.25, .38), (.15, 880, .43), (.35, 1046.50, .48)),
    'morning': ((.00, 392, .64), (.18, 523.25, .7), (.38, 659.25, .82),
                (1.28, 440, .65), (1.46, 587.33, .7), (1.66, 783.99, .82)),
    'sunrise': ((0, 261.63, .75), (.24, 392, .74), (.50, 523.25, .90),
                (1.48, 392, .59), (1.68, 659.25, .93)),
    'horizon': ((0, 349.23, .62), (.14, 440, .68), (.28, 587.33, .84),
                (1.25, 392, .65), (1.44, 493.88, .66), (1.67, 659.25, .89)),
    'lantern': ((0, 440, .44), (.13, 554.37, .66), (.34, 659.25, .64),
                (1.04, 554.37, .48), (1.37, 880, .76)),
    'beacon': ((0, 392, .26), (.27, 523.25, .27), (.54, 783.99, .39),
               (1.22, 440, .25), (1.49, 587.33, .27), (1.76, 880, .43)),
}
LOOPING = {'morning', 'sunrise', 'horizon', 'lantern', 'beacon'}


def render(notes, pause):
    end = max(start + length for start, _, length in notes) + pause
    result = [0.0] * round(RATE * end)
    for start, frequency, duration in notes:
        for sample in range(round(RATE * duration)):
            elapsed = sample / RATE
            phase = 2 * math.pi * frequency * elapsed
            envelope = min(1, elapsed / .018, (duration - elapsed) / .16) * math.exp(-elapsed / (duration * .65))
            carrier = math.sin(phase) + .25 * math.sin(phase * 2) + .08 * math.sin(phase * 3)
            result[round(start * RATE) + sample] += .2 * envelope * carrier
    samples = array('h', (round(max(-1, min(1, sample)) * 32767) for sample in result))
    if sys.byteorder == 'big':
        samples.byteswap()
    return samples.tobytes()


if __name__ == '__main__':
    SOUNDS.mkdir(exist_ok=True)
    for name, notes in SCORES.items():
        with wave.open(str(SOUNDS / f'{name}.wav'), 'wb') as sound:
            sound.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            sound.writeframes(render(notes, .58 if name in LOOPING else .08))
