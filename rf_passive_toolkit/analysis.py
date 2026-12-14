"""Measurements for single-ended Touchstone sweeps. See METHODS.md for conventions."""

from pathlib import Path

import numpy as np
import skrf as rf


def _db(z):
    with np.errstate(divide="ignore"):
        return 20.0 * np.log10(np.abs(z))


def _wrap(angle):
    return (angle + 180.0) % 360.0 - 180.0


def _pair_matrix(n):
    return np.kron(np.eye(n), [[1, -1], [1, 1]]) / np.sqrt(2)


def _impedance(s, z0, drive):
    """Project Z onto drive vectors, tolerating an unobservable floating mode."""
    eye = np.eye(len(s))
    a = eye - s
    if np.linalg.cond(a) < 1e12:
        waves = np.linalg.solve(a, drive.T)
    else:
        inverse = np.linalg.pinv(a, rcond=1e-12)
        waves = inverse @ drive.T
        if (not np.allclose(a @ waves, drive.T, atol=1e-9, rtol=1e-9)
                or not np.allclose(drive @ (eye + s) @
                                   (eye - inverse @ a),
                                   0, atol=1e-9)):
            raise ValueError("unresolved singular impedance in the requested mode")
    return z0 * drive @ (eye + s) @ waves


def _series(z, omega, kind, prefix=""):
    r, x = z.real, z.imag
    valid = x < 0 if kind == "capacitor" else x > 0
    if kind == "capacitor":
        name, value = "c_fF", -1e15 / (omega * x) if valid else np.nan
    else:
        name, value = "l_pH", 1e12 * x / omega if valid else np.nan
    q = abs(x) / r if valid and r > 0 else np.nan
    return {prefix + k: v for k, v in (
        ("r_ohm", r), ("x_ohm", x), (name, value), ("q", q))}


def _line(s, zref):
    if len(s) > 4:
        # Short reference terminals in the wave domain before converting to Z.
        s = s[:4, :4] - s[:4, 4:] @ np.linalg.solve(
            np.eye(len(s) - 4) + s[4:, 4:], s[4:, :4])
    z = _impedance(s, zref, np.eye(4))
    t = _pair_matrix(2)
    m = t @ z @ t.T
    odd, even = m[::2, ::2], m[1::2, 1::2]
    coupling = max(np.linalg.norm(m[::2, 1::2]), np.linalg.norm(m[1::2, ::2]))
    scale = max(np.linalg.norm(odd), np.linalg.norm(even))
    if not scale or any(abs(a[1, 0]) < 1e-12 * scale for a in (odd, even)):
        raise ValueError("degenerate line transfer")
    # B/C = det(Z) in the ABCD convention with output current directed out.
    zo, ze = np.sqrt(np.linalg.det(odd)), np.sqrt(np.linalg.det(even))
    return {"odd_re_ohm": zo.real, "odd_im_ohm": zo.imag,
            "even_re_ohm": ze.real, "even_im_ohm": ze.imag,
            "diff_re_ohm": 2 * zo.real, "diff_im_ohm": 2 * zo.imag,
            "common_re_ohm": ze.real / 2, "common_im_ohm": ze.imag / 2,
            "mode_coupling_ratio": coupling / scale}


def _hybrid(s, target):
    if len(s) == 8:
        t = _pair_matrix(4)[::2]
        s = t @ s @ t.T
    refl, through, coupled, isolated = s[:, 0]
    phase = np.nan
    if abs(coupled) > 1e-15 and abs(through) > 1e-15:
        phase = _wrap(np.angle(coupled * through.conjugate(), deg=True))
    return {"through_db": _db(through), "coupled_db": _db(coupled),
            "imbalance_db": abs(_db(through) - _db(coupled)) if np.isfinite(phase) else np.nan,
            "phase_deg": phase, "phase_error_deg": _wrap(phase - target),
            "isolation_db": -_db(isolated), "return_loss_db": -_db(refl)}


def analyze(source, kind, ports, *, short=(), target=90):
    """Return per-frequency dicts. Map every port once, using one-based numbers.

    source is a path or a scikit-rf Network. For lines, append any ideal ground
    terminals via short. Hybrid targets are signed, in degrees.
    """
    if isinstance(source, rf.Network):
        net = source
    else:
        net = rf.Network()
        net.read_touchstone(str(Path(source)))
    ports, short = tuple(ports), tuple(short)
    order = ports + short
    sizes = {"capacitor": (2,), "inductor": (2,), "windings": (4,),
             "line": (4,), "hybrid": (4, 8)}
    if kind not in sizes or len(ports) not in sizes[kind]:
        raise ValueError(f"check measurement and port count: {sizes}")
    if short and kind != "line":
        raise ValueError("only lines accept shorted reference terminals")
    if target not in (-90, 90):
        raise ValueError("hybrid phase target must be +90 or -90")
    if (any(type(i) is not int for i in order)
            or sorted(order) != list(range(1, net.nports + 1))):
        raise ValueError("map every one-based file port exactly once")
    if (len(net.f) == 0 or np.any(net.f <= 0) or np.any(np.diff(net.f) <= 0)
            or not all(np.isfinite(a).all() for a in (net.f, net.s, net.z0))):
        raise ValueError("need finite data and strictly increasing positive frequencies")
    if (np.any(net.z0.real <= 0) or np.any(net.z0.imag != 0)
            or not np.allclose(net.z0, net.z0[:, :1], atol=0, rtol=1e-10)):
        raise ValueError("renormalize to a shared positive real reference first")
    if any(str(mode) != "S" for mode in net.port_modes):
        raise ValueError("expected single-ended input ports")
    idx = np.asarray(order) - 1
    rows = []
    for hz, matrix, zref in zip(net.f, net.s, net.z0[:, 0].real):
        s = matrix[np.ix_(idx, idx)]
        omega = 2 * np.pi * hz
        try:
            if kind == "hybrid":
                values = _hybrid(s, target)
            elif kind == "line":
                values = _line(s, zref)
            elif kind == "windings":
                drive = np.array([[1, -1, 1, -1], [1, -1, -1, 1]]) / 2
                z = _impedance(s, zref, drive)
                values = _series(z[0, 0], omega, kind, "even_")
                values.update(_series(z[1, 1], omega, kind, "odd_"))
            else:
                z = _impedance(s, zref, np.array([[1., -1.]]))
                values = _series(z[0, 0], omega, kind)
        except (np.linalg.LinAlgError, ValueError) as exc:
            raise ValueError(f"{hz:g} Hz: {exc}") from exc
        rows.append({"frequency_hz": float(hz), **{k: float(v) for k, v in values.items()}})
    return rows


def summarize(rows):
    """Finite sample statistics. Each frequency contributes one observation."""
    if not rows:
        raise ValueError("empty sweep")
    result = []
    for name in rows[0]:
        if name == "frequency_hz":
            continue
        values = np.array([row[name] for row in rows])
        valid = values[np.isfinite(values)]
        lo, med, hi = np.percentile(valid, [0, 50, 100]) if len(valid) else [np.nan] * 3
        result.append({"metric": name, "finite": len(valid), "total": len(values),
                       "min": lo, "median": med, "max": hi})
    return result

