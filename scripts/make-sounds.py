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
    'timer': ((0, 659.25, .38), (.15, 880, .43), (.35, 1046.50, .48)),
    'morning': ((.00, 392, .64), (.18, 523.25, .7), (.38, 659.25, .82),
                (1.28, 440, .65), (1.46, 587.33, .7), (1.66, 783.99, .82)),
}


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
            sound.writeframes(render(notes, .58 if name == 'morning' else .08))
