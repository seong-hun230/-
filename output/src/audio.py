# -*- coding: utf-8 -*-
"""BGM(100BPM, Am-F-C-G) + 효과음 합성 → mix.wav"""
import numpy as np, wave, sys

SR = 44100
DUR = 36.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
tt = np.arange(N) / SR


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, s, nd)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lp(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode='same')


def add(buf, sig, t0, g=1.0):
    i = int(t0 * SR)
    j = min(N, i + len(sig))
    if i < N:
        buf[i:j] += sig[:j - i] * g


# ---------------- BGM ----------------
BPM = 100
beat = 60 / BPM
bar = beat * 4
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
roots = [45, 41, 36, 43]
bgm = np.zeros(N)
nbars = int(DUR / bar) + 1
for b in range(nbars):
    t0 = b * bar
    ch = chords[b % 4]
    n = int(bar * SR)
    ts = np.arange(n) / SR
    pad = np.zeros(n)
    for m in ch:
        f = note(m + 12)
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            pad += sum(np.sin(2 * np.pi * ff * k * ts) / k ** 1.6 for k in range(1, 5))
    pad = lp(pad, 6) * env_adsr(n, 0.25, 0.3, 0.8, 0.35) * 0.05
    add(bgm, pad, t0)
    # 베이스(8분 펄스)
    for k in range(8):
        nn = int(beat / 2 * SR)
        ts2 = np.arange(nn) / SR
        f = note(roots[b % 4])
        bs = (np.sin(2 * np.pi * f * ts2) + 0.3 * np.sin(2 * np.pi * 2 * f * ts2)) * np.exp(-ts2 * 7)
        add(bgm, bs * 0.16, t0 + k * beat / 2)
    # 플럭 아르페지오(16분)
    arp = [ch[0] + 24, ch[1] + 24, ch[2] + 24, ch[1] + 24]
    for k in range(16):
        nn = int(0.25 * SR)
        ts2 = np.arange(nn) / SR
        f = note(arp[k % 4])
        pl = (np.sin(2 * np.pi * f * ts2) + 0.25 * np.sin(2 * np.pi * 3 * f * ts2)) * np.exp(-ts2 * 18)
        add(bgm, pl * 0.045, t0 + k * beat / 4)
    # 드럼
    for k in range(4):
        tb = t0 + k * beat
        nk = int(0.35 * SR); tk = np.arange(nk) / SR
        fk = 50 + 90 * np.exp(-tk * 28)
        kick = np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tk * 9)
        if k in (0, 2):
            add(bgm, kick * 0.42, tb)
        else:
            ns = int(0.18 * SR); tn = np.arange(ns) / SR
            snap = lp(rng.normal(0, 1, ns), 3) * np.exp(-tn * 30)
            add(bgm, snap * 0.10, tb)
        for h in (0, 0.5):
            nh = int(0.05 * SR); th = np.arange(nh) / SR
            hat = np.diff(rng.normal(0, 1, nh + 1)) * np.exp(-th * 90)
            add(bgm, hat * 0.035, tb + h * beat)

# BGM 볼륨 곡선: 기본 / 컷4(10~15s, 무음 구간) +6dB / 33~36s 페이드아웃
g = np.full(N, 0.42)
up = (tt >= 10.0) & (tt < 15.0)
g[up] = 0.84
ramp = int(0.15 * SR)
for edge, a, b in ((10.0, 0.42, 0.84), (15.0, 0.84, 0.42)):
    i = int(edge * SR)
    g[i - ramp // 2:i - ramp // 2 + ramp] = np.linspace(a, b, ramp)
fo = tt >= 33.0
g[fo] *= np.linspace(1, 0, fo.sum()) ** 1.5
bgm *= g

# ---------------- 효과음 ----------------
sfx = np.zeros(N)


def impact():
    n = int(1.2 * SR); t = np.arange(n) / SR
    f = 40 + 120 * np.exp(-t * 12)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    hit = lp(rng.normal(0, 1, n), 4) * np.exp(-t * 22)
    return np.tanh((boom * 1.0 + hit * 0.5) * 1.6) * 0.85


def typing():
    n = int(0.06 * SR); t = np.arange(n) / SR
    c = np.diff(rng.normal(0, 1, n + 1)) * np.exp(-t * 160)
    c += np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 220) * 0.6
    return c * 0.45


def whoosh(d=0.45):
    n = int(d * SR); t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    out = np.zeros(n); k = 2
    e = np.sin(np.pi * t / d) ** 2
    seg = 512
    for i in range(0, n, seg):
        kk = int(40 - 34 * (i / n))  # 점점 밝아지는 노이즈
        out[i:i + seg] = lp(noise[i:i + seg], max(2, kk))
    return out * e * 1.4


def check():
    n = int(0.22 * SR); t = np.arange(n) / SR
    a = np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 25)
    b = np.sin(2 * np.pi * 1980 * t) * np.exp(-np.maximum(t - 0.06, 0) * 25) * (t > 0.06)
    return (a + b) * 0.30


def glitch_sfx():
    n = int(0.14 * SR); t = np.arange(n) / SR
    sq = np.sign(np.sin(2 * np.pi * 220 * t * (1 + 3 * t))) * 0.2
    bits = np.repeat(rng.normal(0, 1, n // 300 + 1), 300)[:n] * 0.35
    return (sq + bits) * np.exp(-t * 8) * 0.5


add(sfx, impact(), 0.0)                       # 컷1 임팩트
add(sfx, glitch_sfx(), 86 / 30)               # 컷1→2 글리치
for i in range(6):                            # 컷3 타이핑
    add(sfx, typing(), (186 + 5 * i) / 30)
add(sfx, impact() * 0.9, 15.0)                # 컷5 임팩트
add(sfx, whoosh(), 19.0)                      # 컷6 전환(왼쪽)
add(sfx, whoosh() * 0.8, 19.4)                # 컷6 전환(오른쪽 0.4초 늦게)
for i in range(3):                            # 컷7 체크
    add(sfx, check(), 24.0 + (12 + i * 7.5) / 30)
add(sfx, glitch_sfx(), 836 / 30)              # 컷7→8 글리치

mix = bgm + sfx
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix /= np.max(np.abs(mix)) / 0.89
st = np.stack([mix, mix], 1)
pcm = (st * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('ok', len(mix) / SR)
