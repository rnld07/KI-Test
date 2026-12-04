import numpy as np, json, subprocess, sys, wave
D = sys.argv[1]; SR = 44100; DUR = 64.0; OFF = 0.35; N = int(SR * DUR)
rng = np.random.default_rng(4)
def T(n): return np.arange(n) / SR
def lp(x, k):  # simple moving-average low-pass
    if k <= 1: return x
    return np.convolve(x, np.ones(k) / k, mode='same')
def add(buf, x, t, g=1.0):
    i = int(t * SR); 
    if i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x)] += g * x
# ---------- voice ----------
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
vb = np.zeros(N, np.float32); add(vb, voice, OFF)
env = lp(np.abs(vb), 4410); env = env / (env.max() + 1e-9)
# ---------- music ----------
bpm = 104; beat = 60 / bpm
def note(f, dur, kind='pluck'):
    n = int(dur * SR); t = T(n)
    if kind == 'pluck':
        s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 30) + 0.15 * np.sin(2 * np.pi * 2 * f * t)
        e = np.exp(-t * 6.5) * np.minimum(1, t * 400)
    elif kind == 'bass':
        s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t); e = np.exp(-t * 3) * np.minimum(1, t * 200)
    elif kind == 'pad':
        s = sum(np.sin(2 * np.pi * f * (1 + d) * t) for d in (-0.004, 0, 0.004)) / 3; e = np.minimum(1, t * 2) * np.minimum(1, (dur - t) * 2)
    return (s * e).astype(np.float32)
def mf(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]  # C G Am F
mus = np.zeros(N, np.float32)
bar = 4 * beat; t = 0.0; ci = 0
arp = [0, 1, 2, 1, 0, 2, 1, 2]
while t < DUR:
    ch = chords[ci % 4]
    add(mus, note(mf(ch[0] - 24), beat * 1.8, 'bass'), t, 0.32); add(mus, note(mf(ch[0] - 24), beat * 1.8, 'bass'), t + 2 * beat, 0.26)
    for k in range(8):
        m = ch[arp[k]] + 12; add(mus, note(mf(m), 0.5), t + k * beat / 2, 0.13 if k % 2 == 0 else 0.09)
    add(mus, note(mf(ch[1]), bar, 'pad'), t, 0.05); add(mus, note(mf(ch[2]), bar, 'pad'), t, 0.05)
    for k in range(4):  # soft kick on 1,3 ; hat on offbeats
        if k % 2 == 0:
            n = int(0.25 * SR); tt = T(n); f = 110 * np.exp(-tt * 18) + 45; add(mus, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14)).astype(np.float32), t + k * beat, 0.22)
        n = int(0.06 * SR); h = rng.standard_normal(n).astype(np.float32); h = h - lp(h, 6); add(mus, h * np.exp(-T(n) * 70), t + k * beat + beat / 2, 0.05)
    t += bar; ci += 1
fade = np.minimum(1, T(N) / 0.8) * np.minimum(1, (DUR - T(N)) / 2.0)
mus *= fade * (1 - 0.5 * np.clip(env * 1.6, 0, 1))
# ---------- sfx ----------
sfx = np.zeros(N, np.float32)
def pop():
    n = int(0.16 * SR); t = T(n); f = 520 + 900 * t / 0.16
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26) * np.minimum(1, t * 800)).astype(np.float32)
def whoosh(d=0.55):
    n = int(d * SR); t = T(n); x = rng.standard_normal(n).astype(np.float32); x = lp(x, 9) - lp(x, 60)
    e = np.sin(np.pi * t / d) ** 2; return x * e * 1.4
def click(f=2200, d=0.03):
    n = int(d * SR); t = T(n); return (rng.standard_normal(n) * np.exp(-t * 300) * 0.6 + np.sin(2 * np.pi * f * t) * np.exp(-t * 150)).astype(np.float32)
def thud(f=90, d=0.25):
    n = int(d * SR); t = T(n); ff = f * np.exp(-t * 6) + 40; return (np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t * 12) + rng.standard_normal(n) * np.exp(-t * 60) * 0.3).astype(np.float32)
def shutter():
    return np.concatenate([click(3000, 0.05), np.zeros(int(0.05 * SR), np.float32), click(1800, 0.06)])
def beep(f, d):
    n = int(d * SR); t = T(n); return (np.sign(np.sin(2 * np.pi * f * t)) * 0.3 * np.minimum(1, t * 300) * np.minimum(1, (d - t) * 300)).astype(np.float32)
def chime():
    n = int(0.8 * SR); t = T(n); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 5) for f in (1568, 2093, 2637)).astype(np.float32) / 3
ev = json.load(open(f'{D}/events.json'))
for p in ev['pops']: add(sfx, pop(), p, 0.22)
for p in ev['pans']: add(sfx, whoosh(), p - 0.05, 0.16)
V = lambda v: v + OFF
add(sfx, shutter(), V(0.70), 0.5); add(sfx, shutter(), V(60.83), 0.5)
add(sfx, whoosh(0.8), V(4.2), 0.22); add(sfx, whoosh(0.8), V(58.7), 0.22)
add(sfx, thud(70, 0.3), V(5.2), 0.55); add(sfx, click(1200, 0.05), V(5.22), 0.3)
for t0 in (11.71, 12.22, 12.71): add(sfx, click(1500, 0.04), V(t0), 0.35)
for t0 in (18.96, 19.29): add(sfx, click(2400, 0.04), V(t0), 0.4)
for r in range(3):
    for i in range(8): add(sfx, click(2600 + r * 200, 0.02), V(20.45 + r * 0.42 + i * 0.045), 0.12)
for n in range(34): add(sfx, click(900, 0.03), V(24.0 + n * 0.06 + 0.98), 0.08)
for k in range(16): add(sfx, thud(140, 0.15), V(29.3 + k * 0.08 + 0.18), 0.18)
add(sfx, beep(880, 0.12), V(30.66), 0.18); add(sfx, beep(660, 0.16), V(30.82), 0.18)
add(sfx, thud(60, 0.35), V(31.85), 0.4); add(sfx, chime(), V(31.9), 0.25)
add(sfx, chime(), V(56.45), 0.2)
add(sfx, thud(55, 0.4), V(57.72), 0.7)
mix = vb * 1.0 + mus * 0.55 + sfx * 0.8
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix = mix / np.abs(mix).max() * 0.89
st = np.stack([mix, mix], 1)
with wave.open(f'{D}/mix.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', len(mix) / SR)
