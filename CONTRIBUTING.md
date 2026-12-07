# Contributing

Issues and pull requests are welcome.

## Development

You need Python 3.11 or newer, `make`, `pip3` and `pip install pytest`.

```
make test     # unit tests, no checkmk or CloudVision needed
make lint     # syntax check
make build    # downloads cvprac and builds the .mkp
```

The tests replace `cmk.agent_based.v2` with a stub, so test changes to plugins or rulesets on a
real checkmk site as well.

A new file in the package must be listed in both `build_mkp.py` and the `Makefile`.

## Pull requests

- Branch from `main` and use conventional commit messages (`feat:`, `fix:`, `docs:`, ...).
- Add tests for behaviour changes.
- Never commit tokens, passwords or real inventory data. CI scans the whole history with gitleaks.

Contributions are licensed under the [MIT License](LICENSE).
