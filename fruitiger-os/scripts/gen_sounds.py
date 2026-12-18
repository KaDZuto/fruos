#!/usr/bin/env python3
"""Original Frutiger Aero style sound theme generator for Fruitiger OS.

All sounds are synthesized procedurally (additive/FM glass bells, soft pads,
filtered noise swishes, stereo reverb).  No third-party audio is used.
Outputs 48 kHz stereo Ogg Vorbis files into a FreeDesktop sound theme.
"""
import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "sounds", "FruitigerAero")
STEREO = os.path.join(OUT, "stereo")


# ----------------------------------------------------------------------------
# core synthesis helpers
# ----------------------------------------------------------------------------
def t_axis(dur):
    return np.arange(int(dur * SR), dtype=np.float64) / SR


def env_adsr(n, attack=0.012, decay=0.25, sustain=0.0, release=0.4, peak=1.0, hold=0.0):
    """Smooth exponential-ish envelope."""
    t = np.arange(n) / SR
    total = n / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    a = a * a * (3 - 2 * a)
    d = np.exp(-np.clip(t - attack - hold, 0, None) / max(decay, 1e-4))
    e = a * d
    if sustain > 0:
        e = e * (1 - sustain) + sustain * a
    rel = np.clip((total - t) / max(release, 1e-4), 0, 1)
    rel = rel * rel * (3 - 2 * rel)
    return e * rel * peak


def bell(freq, dur, bright=0.9, decay=0.9, detune=0.0, attack=0.004, partial_ratios=None, amp=1.0):
    """Glassy bell: several decaying partials with slight inharmonicity."""
    t = t_axis(dur)
    if partial_ratios is None:
        partial_ratios = [(1.0, 1.0, 1.0), (2.0, 0.42, 0.62), (2.76, 0.26, 0.42),
                          (4.07, 0.16, 0.30), (5.40, 0.10 * bright, 0.22), (8.93, 0.05 * bright, 0.14)]
    y = np.zeros_like(t)
    f0 = freq * (1.0 + detune)
    for ratio, a, dscale in partial_ratios:
        f = f0 * ratio
        if f > SR * 0.45:
            continue
        # slight upward pitch shimmer at attack (glass 'tink')
        ph = 2 * math.pi * f * t
        e = np.exp(-t / (decay * dscale))
        # fast attack ramp
        e *= 1 - np.exp(-t / max(attack, 1e-4))
        y += a * e * np.sin(ph + 0.35 * np.exp(-t / 0.03) * np.sin(2 * math.pi * f * 0.5 * t))
    # soft release tail fade
    n = len(t)
    fade_n = min(n, int(0.08 * SR))
    y[-fade_n:] *= np.linspace(1, 0, fade_n) ** 2
    return y * amp


def glass_pad(freqs, dur, attack=0.35, release=0.8, shimmer=0.15, amp=1.0):
    """Soft airy chord pad."""
    t = t_axis(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for d in (-0.0025, 0.0, 0.0025):
            ff = f * (1 + d)
            vib = 1 + 0.0015 * np.sin(2 * math.pi * 0.6 * t + d * 4000)
            y += np.sin(2 * math.pi * ff * t * vib)
            y += 0.18 * np.sin(2 * math.pi * 2 * ff * t)
            if shimmer > 0:
                y += shimmer * 0.2 * np.sin(2 * math.pi * 3 * ff * t + 0.8 * np.sin(2 * math.pi * 0.9 * t))
    y /= (len(freqs) * 3.0)
    a = np.clip(t / attack, 0, 1)
    a = a * a * (3 - 2 * a)
    r = np.clip((dur - t) / release, 0, 1)
    r = r * r * (3 - 2 * r)
    return y * a * r * amp


def pluck(freq, dur, decay=0.18, amp=1.0, soft=0.7):
    """Soft rounded pluck for UI blips."""
    t = t_axis(dur)
    y = np.zeros_like(t)
    for k, a in [(1, 1.0), (2, 0.32 * soft), (3, 0.16 * soft), (4, 0.07 * soft)]:
        y += a * np.sin(2 * math.pi * freq * k * t) * np.exp(-t / (decay / (0.7 + 0.3 * k)))
    y *= 1 - np.exp(-t / 0.006)
    n = len(t)
    f = min(n, int(0.05 * SR))
    y[-f:] *= np.linspace(1, 0, f) ** 2
    return y * amp


def noise(n, seed=1):
    return np.random.default_rng(seed).normal(0, 1, n)


def lowpass(x, cutoff):
    """Simple one-pole lowpass (cutoff in Hz)."""
    dt = 1.0 / SR
    rc = 1.0 / (2 * math.pi * max(cutoff, 1.0))
    alpha = dt / (rc + dt)
    y = np.empty_like(x)
    acc = 0.0
    # vectorised via cumulative filter approximation in blocks is complex; use FFT filtering
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), dt)
    H = 1.0 / (1.0 + (f / cutoff) ** 2)
    return np.fft.irfft(X * H, len(x))


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


def reverb_stereo(x_l, x_r, mix=0.28, decay=1.6, predelay=0.015, seed=4, damp=4200):
    """Lightweight stereo reverb (convolution with decaying filtered noise IR)."""
    rng = np.random.default_rng(seed)
    n_ir = int(decay * 1.6 * SR)
    tt = np.arange(n_ir) / SR
    out = []
    for ch, src in enumerate((x_l, x_r)):
        ir = rng.normal(0, 1, n_ir) * np.exp(-tt / (decay * 0.42))
        ir = lowpass(ir, damp)
        ir[: int(predelay * SR)] = 0
        # smooth onset
        ir *= np.clip(tt / 0.01, 0, 1)
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
        wet = np.convolve(src, ir)[: len(src)]
        out.append((1 - mix) * src + mix * wet * 1.35)
    return out[0], out[1]


def stereoize(mono, width=0.25, seed=2):
    """Return (L, R) with subtle Haas-style width & detune copy."""
    rng = np.random.default_rng(seed)
    d = int(0.004 * SR * width * 4)
    left = mono.copy()
    right = np.zeros_like(mono)
    if d > 0:
        right[d:] = mono[:-d] * (1 - 0.08 * width)
    else:
        right[:] = mono
    # gentle allpass-like diff for right channel
    delayed = np.concatenate([np.zeros(int(0.007 * SR)), mono[:-int(0.007 * SR)]])
    right = 0.82 * right + 0.18 * delayed
    return left, right


def pad_to(seqs, total_dur):
    n = int(total_dur * SR)
    out = np.zeros(n)
    for s, offset in seqs:
        i0 = int(offset * SR)
        m = min(len(s), n - i0)
        if m > 0:
            out[i0:i0 + m] += s[:m]
    return out


def normalize(l, r, peak=0.86, loudness=True):
    m = max(np.max(np.abs(l)), np.max(np.abs(r)), 1e-9)
    g = peak / m
    l, r = l * g, r * g
    # soft-knee saturation to avoid harsh clipping
    l = np.tanh(l * 1.05) / 1.05
    r = np.tanh(r * 1.05) / 1.05
    return l, r


def fade_edges(l, r, fade_in=0.003, fade_out=0.03):
    n = len(l)
    fi = min(int(fade_in * SR), n // 2)
    fo = min(int(fade_out * SR), n // 2)
    if fi > 0:
        w = np.linspace(0, 1, fi) ** 2
        l[:fi] *= w
        r[:fi] *= w
    if fo > 0:
        w = np.linspace(1, 0, fo) ** 2
        l[-fo:] *= w
        r[-fo:] *= w
    return l, r


def finalize(mono_or_stereo, dur=None, mix=0.26, decay=1.6, width=0.3, seed=1, peak=0.86, trim=True):
    if isinstance(mono_or_stereo, tuple):
        l, r = mono_or_stereo
    else:
        l, r = stereoize(mono_or_stereo, width=width, seed=seed)
    l, r = reverb_stereo(l, r, mix=mix, decay=decay, seed=seed + 10)
    l, r = normalize(l, r, peak=peak)
    if trim:
        # trim trailing near-silence
        nz = np.where((np.abs(l) > 0.0012) | (np.abs(r) > 0.0012))[0]
        if len(nz):
            end = min(len(l), nz[-1] + int(0.35 * SR))
            l, r = l[:end], r[:end]
    l, r = fade_edges(l, r)
    return np.stack([l, r], axis=1)


def write_ogg(name, audio, outdir=STEREO, quality="6"):
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, name)
    pcm = np.clip(audio, -1, 1)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        wavpath = f.name
    try:
        with wave.open(wavpath, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm16.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wavpath,
                        "-c:a", "libvorbis", "-q:a", quality, "-ac", "2", "-ar", str(SR), path], check=True)
    finally:
        if os.path.exists(wavpath):
            os.unlink(wavpath)
    return path


# notes (Hz)
def n(name):
    table = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    pitch, octv = name[:-1], int(name[-1])
    return 440.0 * (2 ** ((table[pitch] + (octv - 4) * 12 - 9) / 12.0))


# ----------------------------------------------------------------------------
# individual events
# ----------------------------------------------------------------------------
def s_startup():
    dur = 4.2
    # Rising glass arpeggio + warm pad: F major add9 shimmer
    notes = [("F3", 0.05, 0.9), ("C4", 0.22, 0.9), ("F4", 0.40, 0.9), ("A4", 0.62, 0.95),
             ("C5", 0.88, 1.0), ("E5", 1.18, 1.0), ("G5", 1.50, 1.0), ("A5", 1.85, 1.1)]
    bells = [(bell(n(nm), 2.6, bright=0.8, decay=dc, amp=0.55), off) for nm, off, dc in notes]
    pad = glass_pad([n("F3"), n("C4"), n("A4"), n("E5")], 3.8, attack=0.7, release=1.4, amp=0.55)
    m = pad_to([(pad, 0.05)] + bells, dur)
    # soft sparkling high shimmer
    spark = pad_to([(bell(n("C6") * 2, 1.2, decay=0.5, amp=0.12), 2.1),
                    (bell(n("F6"), 1.3, decay=0.5, amp=0.10), 2.45),
                    (bell(n("A6"), 1.2, decay=0.45, amp=0.07), 2.75)], dur)
    m += spark
    return finalize(m, mix=0.34, decay=2.4, width=0.45, seed=11, peak=0.84)


def s_login():
    dur = 3.2
    notes = [("C5", 0.0, 0.8), ("E5", 0.14, 0.85), ("G5", 0.28, 0.9), ("C6", 0.45, 1.0), ("G5", 0.72, 0.8)]
    bells = [(bell(n(nm), 2.2, bright=0.75, decay=dc, amp=0.5), off) for nm, off, dc in notes]
    pad = glass_pad([n("C4"), n("G4"), n("E5")], 2.8, attack=0.4, release=1.2, amp=0.42)
    m = pad_to([(pad, 0.0)] + bells, dur)
    return finalize(m, mix=0.32, decay=2.0, width=0.42, seed=12, peak=0.84)


def s_logout():
    dur = 2.8
    notes = [("G5", 0.0, 0.8), ("E5", 0.16, 0.85), ("C5", 0.34, 0.9), ("G4", 0.56, 1.0)]
    bells = [(bell(n(nm), 2.0, bright=0.65, decay=dc, amp=0.5), off) for nm, off, dc in notes]
    pad = glass_pad([n("C4"), n("G4"), n("E5")], 2.5, attack=0.25, release=1.3, amp=0.38)
    m = pad_to([(pad, 0.0)] + bells, dur)
    return finalize(m, mix=0.33, decay=2.0, width=0.4, seed=13, peak=0.80)


def s_shutdown():
    dur = 3.6
    notes = [("A5", 0.0, 0.8), ("F5", 0.18, 0.85), ("D5", 0.40, 0.85), ("A4", 0.68, 0.95), ("D4", 1.02, 1.1)]
    bells = [(bell(n(nm), 2.4, bright=0.6, decay=dc, amp=0.5), off) for nm, off, dc in notes]
    pad = glass_pad([n("D3"), n("A3"), n("F4"), n("D5")], 3.2, attack=0.3, release=1.5, amp=0.55)
    m = pad_to([(pad, 0.0)] + bells, dur)
    return finalize(m, mix=0.36, decay=2.4, width=0.42, seed=14, peak=0.82)


def s_notification():
    dur = 1.5
    seq = [(bell(n("E5"), 1.25, bright=0.7, decay=0.55, amp=0.55), 0.0),
           (bell(n("B5"), 1.25, bright=0.75, decay=0.6, amp=0.50), 0.11)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.24, decay=1.2, width=0.36, seed=15, peak=0.78)


def s_message():
    dur = 1.6
    seq = [(bell(n("D6"), 1.1, bright=0.65, decay=0.4, amp=0.5), 0.0),
           (bell(n("A5"), 1.2, bright=0.65, decay=0.5, amp=0.5), 0.16),
           (bell(n("F#6"), 1.1, bright=0.6, decay=0.36, amp=0.30), 0.32)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.1, width=0.38, seed=16, peak=0.76)


def s_information():
    dur = 1.3
    seq = [(bell(n("A5"), 1.2, bright=0.55, decay=0.5, amp=0.55), 0.0),
           (bell(n("E6"), 1.1, bright=0.55, decay=0.42, amp=0.40), 0.13)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.0, width=0.32, seed=17, peak=0.72)


def s_warning():
    dur = 1.5
    # descending gentle two-tone with mellow body
    seq = [(pluck(n("D5"), 0.7, decay=0.28, amp=0.6, soft=0.9), 0.0),
           (pluck(n("A4"), 0.8, decay=0.34, amp=0.6, soft=0.9), 0.22),
           (bell(n("D5"), 1.0, bright=0.35, decay=0.4, amp=0.25), 0.0)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.1, width=0.3, seed=18, peak=0.76)


def s_error():
    dur = 1.6
    # soft minor second + low body, glassy not harsh
    seq = [(pluck(n("E4"), 0.9, decay=0.36, amp=0.65, soft=0.8), 0.0),
           (pluck(n("F4"), 0.8, decay=0.32, amp=0.45, soft=0.8), 0.02),
           (pluck(n("C4"), 0.9, decay=0.4, amp=0.5, soft=0.9), 0.18),
           (bell(n("E5"), 0.9, bright=0.35, decay=0.3, amp=0.18), 0.0)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=1.0, width=0.25, seed=19, peak=0.76)


def s_critical():
    dur = 2.4
    seq = [(pluck(n("E4"), 1.1, decay=0.45, amp=0.65, soft=0.8), 0.0),
           (pluck(n("F4"), 1.0, decay=0.42, amp=0.4, soft=0.8), 0.02),
           (pluck(n("B3"), 1.3, decay=0.55, amp=0.65, soft=0.9), 0.26),
           (pluck(n("E4"), 1.2, decay=0.5, amp=0.6, soft=0.85), 0.26),
           (pluck(n("F4"), 1.1, decay=0.45, amp=0.4, soft=0.85), 0.28),
           (pluck(n("B3"), 1.6, decay=0.7, amp=0.6, soft=0.9), 0.68),
           (bell(n("B5"), 0.9, bright=0.25, decay=0.25, amp=0.12), 0.0)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.26, decay=1.5, width=0.28, seed=20, peak=0.80)


def s_device_added():
    dur = 1.2
    seq = [(bell(n("G5"), 0.9, bright=0.6, decay=0.35, amp=0.5), 0.0),
           (bell(n("D6"), 1.0, bright=0.6, decay=0.42, amp=0.5), 0.10)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=0.9, width=0.3, seed=21, peak=0.72)


def s_device_removed():
    dur = 1.2
    seq = [(bell(n("D6"), 0.9, bright=0.5, decay=0.32, amp=0.45), 0.0),
           (bell(n("G5"), 1.0, bright=0.5, decay=0.4, amp=0.5), 0.11)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=0.9, width=0.3, seed=22, peak=0.70)


def s_usb_connected():
    dur = 1.5
    seq = [(bell(n("C6"), 1.0, bright=0.65, decay=0.36, amp=0.45), 0.0),
           (bell(n("E6"), 1.0, bright=0.65, decay=0.38, amp=0.42), 0.11),
           (bell(n("G6"), 1.2, bright=0.65, decay=0.46, amp=0.42), 0.22),
           (pluck(n("C5"), 0.8, decay=0.3, amp=0.25, soft=0.8), 0.0)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.0, width=0.34, seed=23, peak=0.74)


def s_usb_disconnected():
    dur = 1.5
    seq = [(bell(n("G6"), 0.9, bright=0.55, decay=0.34, amp=0.38), 0.0),
           (bell(n("E6"), 0.9, bright=0.55, decay=0.36, amp=0.38), 0.11),
           (bell(n("C6"), 1.2, bright=0.55, decay=0.46, amp=0.42), 0.22),
           (pluck(n("C5"), 0.8, decay=0.3, amp=0.22, soft=0.8), 0.0)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.0, width=0.34, seed=24, peak=0.72)


def s_volume():
    dur = 0.42
    # short glass bubble tick
    m = bell(n("A5"), dur, bright=0.45, decay=0.14, amp=0.55)
    m += bell(n("E5"), dur, bright=0.3, decay=0.16, amp=0.35) * 0.7
    m += glass_pad([n("A5")], dur, attack=0.02, release=0.2, amp=0.15)
    return finalize(m, mix=0.14, decay=0.5, width=0.25, seed=25, peak=0.62)


def s_trash_empty():
    dur = 1.6
    # airy whoosh + resolved chime
    tt = t_axis(dur)
    nz = noise(len(tt), 31)
    e = np.exp(-((tt - 0.25) / 0.16) ** 2)
    whoosh = bandpass(nz, 500, 3800) * e * 0.35
    seq = [(whoosh, 0.0),
           (bell(n("G5"), 1.0, bright=0.6, decay=0.42, amp=0.45), 0.25),
           (bell(n("C6"), 1.1, bright=0.6, decay=0.5, amp=0.45), 0.36),
           (bell(n("E6"), 1.0, bright=0.5, decay=0.4, amp=0.28), 0.47)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.24, decay=1.2, width=0.36, seed=26, peak=0.74)


def s_screenshot():
    dur = 0.85
    # gentle glass camera shutter: short filtered clicks + airy chime
    tt = t_axis(dur)
    click = bandpass(noise(len(tt), 33), 1800, 6500) * (np.exp(-tt / 0.018) + 0.6 * np.exp(-((tt - 0.09) / 0.02) ** 2))
    chime = bell(n("C6"), dur, bright=0.55, decay=0.26, amp=0.40) + bell(n("G6"), dur, bright=0.45, decay=0.2, amp=0.22)
    m = click * 0.28 + chime
    return finalize(m, mix=0.18, decay=0.8, width=0.28, seed=27, peak=0.68)


def s_window_open():
    dur = 0.55
    tt = t_axis(dur)
    # soft rising airy sweep
    nz = bandpass(noise(len(tt), 35), 900, 5200)
    sweep = np.sin(2 * math.pi * (n("E5") + (tt / dur) * (n("A5") - n("E5"))) * tt) * 0.25
    e = np.sin(np.clip(tt / dur, 0, 1) * math.pi) ** 1.5
    m = (nz * 0.18 + sweep) * e
    return finalize(m, mix=0.16, decay=0.5, width=0.32, seed=28, peak=0.42)


def s_window_close():
    dur = 0.5
    tt = t_axis(dur)
    nz = bandpass(noise(len(tt), 37), 700, 4200)
    sweep = np.sin(2 * math.pi * (n("A5") - (tt / dur) * (n("A5") - n("E5"))) * tt) * 0.22
    e = np.sin(np.clip(tt / dur, 0, 1) * math.pi) ** 1.5
    m = (nz * 0.15 + sweep) * e
    return finalize(m, mix=0.16, decay=0.5, width=0.3, seed=29, peak=0.38)


def s_app_launch():
    dur = 0.75
    seq = [(bell(n("F5"), 0.7, bright=0.55, decay=0.22, amp=0.42), 0.0),
           (bell(n("C6"), 0.75, bright=0.55, decay=0.26, amp=0.38), 0.065)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.16, decay=0.6, width=0.28, seed=30, peak=0.55)


def s_complete():
    dur = 1.4
    seq = [(bell(n("C5"), 1.2, bright=0.6, decay=0.5, amp=0.45), 0.0),
           (bell(n("E5"), 1.2, bright=0.6, decay=0.5, amp=0.42), 0.1),
           (bell(n("G5"), 1.2, bright=0.6, decay=0.5, amp=0.42), 0.2),
           (bell(n("C6"), 1.3, bright=0.65, decay=0.6, amp=0.5), 0.32)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.24, decay=1.3, width=0.36, seed=31, peak=0.76)


def s_bell():
    dur = 1.6
    m = bell(n("E5"), dur, bright=0.5, decay=0.75, amp=0.6, attack=0.002)
    m += bell(n("B5"), dur, bright=0.4, decay=0.5, amp=0.22)
    return finalize(m, mix=0.24, decay=1.4, width=0.3, seed=32, peak=0.68)


def s_question():
    dur = 1.1
    seq = [(bell(n("E5"), 0.9, bright=0.5, decay=0.34, amp=0.45), 0.0),
           (bell(n("A5"), 1.0, bright=0.55, decay=0.45, amp=0.5), 0.16)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.0, width=0.32, seed=33, peak=0.70)


def s_email():
    dur = 1.4
    seq = [(bell(n("A5"), 0.9, bright=0.65, decay=0.32, amp=0.45), 0.0),
           (bell(n("E6"), 0.9, bright=0.65, decay=0.36, amp=0.42), 0.1),
           (bell(n("A6"), 1.0, bright=0.55, decay=0.42, amp=0.3), 0.2)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.0, width=0.34, seed=34, peak=0.72)


def s_net_up():
    dur = 1.2
    seq = [(bell(n("D5"), 0.9, bright=0.55, decay=0.32, amp=0.42), 0.0),
           (bell(n("A5"), 1.0, bright=0.6, decay=0.4, amp=0.46), 0.12),
           (bell(n("D6"), 1.0, bright=0.55, decay=0.42, amp=0.32), 0.24)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=1.0, width=0.3, seed=35, peak=0.70)


def s_net_down():
    dur = 1.2
    seq = [(bell(n("D6"), 0.9, bright=0.5, decay=0.32, amp=0.35), 0.0),
           (bell(n("A5"), 0.9, bright=0.5, decay=0.36, amp=0.4), 0.12),
           (bell(n("D5"), 1.0, bright=0.5, decay=0.42, amp=0.44), 0.24)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=1.0, width=0.3, seed=36, peak=0.68)


def s_service_login():
    dur = 1.6
    seq = [(bell(n("C5"), 1.0, bright=0.6, decay=0.4, amp=0.42), 0.0),
           (bell(n("G5"), 1.1, bright=0.6, decay=0.46, amp=0.44), 0.14),
           (bell(n("C6"), 1.3, bright=0.6, decay=0.55, amp=0.48), 0.3)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.24, decay=1.3, width=0.34, seed=37, peak=0.74)


def s_service_logout():
    dur = 1.5
    seq = [(bell(n("C6"), 1.0, bright=0.55, decay=0.4, amp=0.4), 0.0),
           (bell(n("G5"), 1.0, bright=0.55, decay=0.44, amp=0.42), 0.14),
           (bell(n("C5"), 1.2, bright=0.55, decay=0.52, amp=0.44), 0.3)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.24, decay=1.3, width=0.34, seed=38, peak=0.72)


def s_alarm():
    dur = 2.0
    seq = []
    for i, off in enumerate([0.0, 0.28, 0.56, 0.98]):
        f = n("E5") if i % 2 == 0 else n("C5")
        seq.append((bell(f, 1.1, bright=0.7, decay=0.45, amp=0.55), off))
    m = pad_to(seq, dur)
    return finalize(m, mix=0.22, decay=1.2, width=0.32, seed=39, peak=0.78)


def s_attention():
    dur = 1.0
    seq = [(bell(n("G5"), 0.8, bright=0.6, decay=0.3, amp=0.45), 0.0),
           (bell(n("G5"), 0.9, bright=0.6, decay=0.34, amp=0.45), 0.2)]
    m = pad_to(seq, dur)
    return finalize(m, mix=0.2, decay=0.9, width=0.3, seed=40, peak=0.70)


# map output file name -> generator
EVENTS = {
    # required 20 Fruitiger events
    "startup.oga": s_startup,
    "shutdown.oga": s_shutdown,
    "desktop-login.oga": s_login,
    "desktop-logout.oga": s_logout,
    "notification.oga": s_notification,
    "message-new-instant.oga": s_message,
    "dialog-error.oga": s_error,
    "dialog-warning.oga": s_warning,
    "dialog-information.oga": s_information,
    "device-added.oga": s_device_added,
    "device-removed.oga": s_device_removed,
    "usb-connected.oga": s_usb_connected,
    "usb-disconnected.oga": s_usb_disconnected,
    "audio-volume-change.oga": s_volume,
    "trash-empty.oga": s_trash_empty,
    "camera-shutter.oga": s_screenshot,
    "window-new.oga": s_window_open,
    "window-close.oga": s_window_close,
    "application-launch.oga": s_app_launch,
    "dialog-error-serious.oga": s_critical,
    # FreeDesktop / KDE compatibility extras
    "bell.oga": s_bell,
    "bell-window-system.oga": s_bell,
    "complete.oga": s_complete,
    "dialog-question.oga": s_question,
    "message-new-email.oga": s_email,
    "message.oga": s_message,
    "service-login.oga": s_service_login,
    "service-logout.oga": s_service_logout,
    "network-connectivity-established.oga": s_net_up,
    "network-connectivity-lost.oga": s_net_down,
    "alarm-clock-elapsed.oga": s_alarm,
    "window-attention.oga": s_attention,
    "window-maximize.oga": s_attention,
    "window-minimize.oga": s_window_close,
    "window-unmaximize.oga": s_window_open,
    "dialog-warning-auth.oga": s_warning,
}


INDEX_THEME = """[Sound Theme]
Name=Fruitiger Aero
Name[ru]=Fruitiger Aero
Comment=Original glassy Frutiger Aero sound theme for Fruitiger OS
Comment[ru]=Оригинальная стеклянная звуковая тема Fruitiger Aero для Fruitiger OS
Inherits=freedesktop
Directories=stereo
Example=notification

[stereo]
OutputProfile=stereo
"""


def main():
    only = sys.argv[1:]
    os.makedirs(STEREO, exist_ok=True)
    for fname, fn in EVENTS.items():
        if only and fname not in only:
            continue
        audio = fn()
        p = write_ogg(fname, audio)
        dur = len(audio) / SR
        print(f"wrote {fname} ({dur:.2f}s)", flush=True)
    with open(os.path.join(OUT, "index.theme"), "w") as f:
        f.write(INDEX_THEME)
    print("sound theme complete:", OUT)


if __name__ == "__main__":
    main()
