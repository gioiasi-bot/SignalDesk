# Contributing

SignalDesk welcomes focused contributions to research data handling, simulation,
risk controls, documentation, and tests. The project currently targets Python
3.12 and intentionally does not implement real-money trading.

## Development setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

Before opening a pull request:

1. Keep changes focused and document user-visible behavior.
2. Add or update pytest coverage for code changes.
3. Run the complete test suite with `python -m pytest`.
4. Do not include credentials, private strategies, real user data, or live
   trading execution.

The CI workflow runs the test suite on Python 3.12 for pushes and pull requests.
