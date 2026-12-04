import numpy as np, json, subprocess, sys, wave
D = sys.argv[1]; SR = 44100
ev = json.load(open(f'{D}/events.json')); OFF = ev['off']; DUR = ev['dur']; N = int(SR * DUR)
A = np.array(ev['anch']); oldA, newA = A[:, 0], A[:, 1]
def NEW(old):  # old voice time -> global time
    return float(np.interp(old, oldA, newA, left=newA[0] + (old - oldA[0]), right=newA[-1] + (old - oldA[-1]))) + OFF
G = lambda vn: vn + OFF
rng = np.random.default_rng(4)
def T(n): return np.arange(n) / SR
def lp(x, k): return np.convolve(x, np.ones(k) / k, mode='same') if k > 1 else x
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i < 0 or i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x)] += g * x
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
voice = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
vb = np.zeros(N, np.float32); add(vb, voice, OFF)
def pop():
    n = int(0.16 * SR); t = T(n); f = 520 + 900 * t / 0.16
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26) * np.minimum(1, t * 800)).astype(np.float32)
def whoosh(d=0.55):
    n = int(d * SR); t = T(n); x = rng.standard_normal(n).astype(np.float32); x = lp(x, 9) - lp(x, 60)
    return x * np.sin(np.pi * t / d) ** 2 * 1.4
def click(f=2200, d=0.03):
    n = int(d * SR); t = T(n); return (rng.standard_normal(n) * np.exp(-t * 300) * 0.6 + np.sin(2 * np.pi * f * t) * np.exp(-t * 150)).astype(np.float32)
def thud(f=90, d=0.25):
    n = int(d * SR); t = T(n); ff = f * np.exp(-t * 6) + 40; return (np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t * 12) + rng.standard_normal(n) * np.exp(-t * 60) * 0.3).astype(np.float32)
def boom(d=0.7):
    n = int(d * SR); t = T(n); ff = 70 * np.exp(-t * 4) + 30
    return (np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t * 5) + lp(rng.standard_normal(n), 20) * np.exp(-t * 9) * 1.2).astype(np.float32)
def shutter(): return np.concatenate([click(3000, 0.05), np.zeros(int(0.05 * SR), np.float32), click(1800, 0.06)])
def beep(f, d):
    n = int(d * SR); t = T(n); return (np.sign(np.sin(2 * np.pi * f * t)) * 0.3 * np.minimum(1, t * 300) * np.minimum(1, (d - t) * 300)).astype(np.float32)
def chime():
    n = int(0.8 * SR); t = T(n); return (sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 5) for f in (1568, 2093, 2637)) / 3).astype(np.float32)
def hum(d):
    n = int(d * SR); t = T(n); return ((np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 110 * t)) * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 6) * 0.5).astype(np.float32)
sfx = np.zeros(N, np.float32)
for p in ev['pops']: add(sfx, pop(), p, 0.22)
for p in ev['pans']: add(sfx, whoosh(), NEW(p) - 0.05, 0.16)
# hook (new time)
add(sfx, shutter(), G(0.08), 0.55); add(sfx, whoosh(0.6), G(0.3), 0.3)
add(sfx, boom(), G(1.48), 0.75); add(sfx, hum(1.1), G(3.4), 0.35)
add(sfx, boom(0.9), G(4.68), 0.95); add(sfx, chime(), G(4.75), 0.18)
add(sfx, whoosh(0.4), G(5.3), 0.2); add(sfx, whoosh(0.5), G(6.5), 0.25)
# body (old time -> new)
add(sfx, whoosh(0.8), NEW(4.2), 0.22); add(sfx, whoosh(0.8), NEW(58.7), 0.22)
add(sfx, thud(70, 0.3), NEW(5.2), 0.55); add(sfx, click(1200, 0.05), NEW(5.22), 0.3)
for t0 in (11.71, 12.22, 12.71): add(sfx, click(1500, 0.04), NEW(t0), 0.35)
for t0 in (18.96, 19.29): add(sfx, click(2400, 0.04), NEW(t0), 0.4)
for r in range(3):
    for i in range(8): add(sfx, click(2600 + r * 200, 0.02), NEW(20.45 + r * 0.42 + i * 0.045), 0.12)
for n in range(34): add(sfx, click(900, 0.03), NEW(24.0 + n * 0.06 + 0.98), 0.08)
for k in range(16): add(sfx, thud(140, 0.15), NEW(29.3 + k * 0.08 + 0.18), 0.18)
add(sfx, beep(880, 0.12), NEW(30.66), 0.18); add(sfx, beep(660, 0.16), NEW(30.82), 0.18)
add(sfx, thud(60, 0.35), NEW(31.85), 0.4); add(sfx, chime(), NEW(31.9), 0.25)
add(sfx, chime(), NEW(56.45), 0.2); add(sfx, thud(55, 0.4), NEW(57.72), 0.7)
add(sfx, shutter(), NEW(60.83), 0.5)
mix = vb + sfx * 0.7
mix = mix / np.abs(mix).max() * 0.89
st = np.stack([mix, mix], 1)
with wave.open(f'{D}/mix.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', len(mix) / SR)
