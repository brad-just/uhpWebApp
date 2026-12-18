# Contributing

```bash
make install     # uv sync (Python 3.12, dev group) + pre-commit hooks
make run         # dev server with demo data at http://127.0.0.1:5000
make lint typecheck test
```

- Branch from `master`; `master` is protected, so changes land through pull requests with passing CI.
- Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:` …).
- Add tests for behaviour changes and update `CHANGELOG.md` and the docs.
- Never commit secrets, `.env` files or real student data.
