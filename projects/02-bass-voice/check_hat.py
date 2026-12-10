"""How noise-like is one closed hat hit? Old design vs new (spectral flatness 3-14 kHz:
1 = white noise, near 0 = pure tones)."""
import numpy as np
from scipy import signal

from continuo import SR
from continuo.drums import Kit, _band, _env, _metal, _noise, hat


def old_hat(rng, decay=0.045):
    n = int((decay * 6 + 0.01) * SR)
    t = np.arange(n) / SR
    return _band(_metal(n) + 2 * _noise(n, rng), 7000, 16000, order=3) * _env(t, decay)


def flatness(x):
    f, p = signal.welch(x, SR, nperseg=2048)
    m = (f > 3000) & (f < 14000)
    return np.exp(np.mean(np.log(p[m] + 1e-30))) / np.mean(p[m])


rng = np.random.default_rng(0)
print(f"old hat flatness: {flatness(old_hat(rng)):.3f}")
for name, kit in [("new bright", Kit()),
                  ("new dark", Kit(hat_lo_hz=1800.0, hat_hi_hz=10000.0, hat_noise=0.12, hat_decay=0.06))]:
    print(f"{name:10s} flatness: {flatness(hat(kit, 0.8, rng)):.3f}")
