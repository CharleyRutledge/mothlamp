# Contributing

Ideas, bug reports and pull requests are welcome.

## Report a problem

[Open an issue](https://github.com/CharleyRutledge/mothlamp/issues) with the command you ran, what you expected
and what happened. Remove passwords, keys and personal details from anything you paste.

## Send a change

1. Fork the repository and make a branch.
2. Run `./mothlamp setup`, then `.venv/bin/pytest`.
3. Lint: `ruff check .`, `ruff format --check .`, `yamllint --strict .` and `python scripts/lint.py`.
4. Open a pull request with **What changed**, **Why** and **What was tested**.

Code has no comments and no emojis. A new script or workflow needs a line in
[the system design](docs/system-design.md).

## Who approves

Only the owner, [CharleyRutledge](https://github.com/CharleyRutledge), approves and merges changes. You cannot
approve or merge your own pull request, and pull requests from others never merge automatically.

## License

Your contribution is licensed under the [Apache License 2.0](LICENSE), the same as the project.
