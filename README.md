# RF Passive Toolkit

Turn a Touchstone sweep into a CSV of component values, quality factors, modal impedances or hybrid balance. The same Python functions work with a scikit-rf network in a notebook. **Every command specifies which ports form each pair** through an explicit, one-based argument. Keep that command with the results so a collaborator can reproduce the measurement.

RFIC designers can check an electromagnetic extraction, and students can try all five measurements with the included synthetic networks. No layout editor, process kit or solver is needed.

## Reproduce a known result

From a clean Python 3.10+ environment, run the following commands.

```sh
git clone https://github.com/QWERT1104/rf-passive-toolkit.git
cd rf-passive-toolkit
python -m pip install .
rfpassive capacitor examples/capacitor.s2p --ports 1 2
```

The [fixture generator](examples/generate.py) sets a 100 fF series capacitor and 2 Ω of loss. At 10 GHz the tool recovers **100 fF, 2 Ω and Q ≈ 79.58**. Try the inductor to see how the same resistance model affects Q as frequency rises.

![Series Q recovered at four frequencies from synthetic capacitor and inductor networks](examples/q-sweeps.png)

## Pick a measurement

| Command | Ports in argument order | Results |
| --- | --- | --- |
| `capacitor` | positive, negative | Series C in fF, Q, R and X |
| `inductor` | positive, negative | Series L in pH, Q, R and X |
| `windings` | A+, A−, B+, B− | Even and odd L and Q with unit-norm excitation |
| `line` | near+, near−, far+, far− | Odd, even, differential and common impedance plus mode coupling |
| `hybrid` | input, through, coupled, isolated | Amplitude imbalance, signed phase error, isolation and return loss |

```sh
rfpassive inductor examples/inductor.s2p --ports 1 2 --summary
rfpassive windings examples/windings.s4p --ports 1 2 3 4
rfpassive line examples/line.s4p --ports 1 2 3 4
rfpassive hybrid examples/hybrid.s4p --ports 1 2 3 4 --target 90
rfpassive hybrid examples/differential_hybrid.s8p --ports 1 2 3 4 5 6 7 8 -o hybrid.csv
```

For eight-port hybrids each role takes a positive and negative port. Swap ports 5 and 6 in the last command and the coupled phase changes from +90° to −90°. This is why polarity belongs in a regression test. For lines with extra conductors, list only terminals at ideal ground under `--short`.

## Python and plotting

```python
from rf_passive_toolkit import analyze, summarize

rows = analyze("examples/line.s4p", "line", [1, 2, 3, 4])
print(round(rows[0]["diff_re_ohm"], 2))  # 90.0
print(summarize(rows))
```

To recreate the figure, run `python -m pip install ".[plot]"` followed by `python examples/plot_q.py`. The script writes `q-sweeps.png` in the current directory.

## Scope and maintenance

Inputs must be single-ended with a common positive real reference impedance per frequency. Confirm the exported port order. The line model assumes a uniform section with weak mode conversion. See [measurement conventions](METHODS.md) for normalization, invalid samples and limitations.

Run `python -m unittest discover -s tests -v` to check numerical baselines, port permutations, invalid maps and singular networks. [Contributing](CONTRIBUTING.md) explains how to reproduce a failure without publishing private data. See the [changelog](CHANGELOG.md) for version history.

For matching layout examples, see [RF PCells for Virtuoso](https://github.com/QWERT1104/rf-pcells). The datasets here are analytical examples, independent of any fabrication process.

[MIT license](LICENSE)

