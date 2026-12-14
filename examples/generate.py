"""Generate deterministic, synthetic Touchstone fixtures. No simulator required."""
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent
FREQ = (1e9, 5e9, 10e9, 20e9)


def to_s(z):
    eye = 50 * np.eye(len(z))
    return np.linalg.solve(z + eye, z - eye)


def save(name, model):
    n = len(model(FREQ[0]))
    with (OUT / f"{name}.s{n}p").open("w", encoding="ascii", newline="\n") as f:
        print("! Synthetic network. See examples/generate.py for equations.", file=f)
        print("# Hz S RI R 50", file=f)
        for hz in FREQ:
            s = model(hz)
            for start in range(0, n * n, 4):
                # Legacy two-port Touchstone uses column order.
                chunk = (s.T if n == 2 else s).flatten()[start:start + 4]
                head = str(int(hz)) if start == 0 else " "
                print(head, " ".join(f"{a.real:.16g} {a.imag:.16g}" for a in chunk), file=f)


def series(z):
    # Matched common mode, differential impedance z at a 100 ohm reference.
    return (z - 100) / (z + 100) * np.array([[1, -1], [-1, 1]]) / 2


def line(hz):
    # Each mode is a reciprocal transmission line with a small attenuation.
    length = 0.02 + 1j * hz * 5e-11
    unit = np.array([[np.cosh(length), 1], [1, np.cosh(length)]]) / np.sinh(length)
    even = np.array([1., 1.]) / np.sqrt(2)
    odd = np.array([1., -1.]) / np.sqrt(2)
    return to_s(np.kron(unit, 70 * np.outer(even, even) + 45 * np.outer(odd, odd)))


def hybrid(hz):
    return np.array([[0, 1, 1j, 0], [1, 0, 0, 1j],
                     [1j, 0, 0, 1], [0, 1j, 1, 0]]) / np.sqrt(2)


if __name__ == "__main__":
    save("capacitor", lambda f: series(2 + 1 / (2j * np.pi * f * 100e-15)))
    save("inductor", lambda f: series(1 + 2j * np.pi * f * 300e-12))
    save("windings", lambda f: np.kron(np.eye(2), series(2 + 2j * np.pi * f * 600e-12)))
    save("line", line)
    save("hybrid", hybrid)
    save("differential_hybrid", lambda f: np.kron(hybrid(f), [[.5, -.5], [-.5, .5]]))

