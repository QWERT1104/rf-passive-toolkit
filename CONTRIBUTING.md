# Contributing

Report a numerical discrepancy with the command, one-based port roles, reference impedance, Python and dependency versions, expected value and observed value at one frequency. Use a minimal synthetic network that you have permission to share. Omit customer data and proprietary simulation files.

For a change to a formula, show the derivation, add a known-answer test and test a polarity or port permutation. Run `python -m unittest discover -s tests -v` from the repository root. Regenerate examples with `python examples/generate.py` if the physical model changes. Explain any changes to units, signs or public CSV columns in the changelog.

