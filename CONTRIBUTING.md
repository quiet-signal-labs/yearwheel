# Contributing to Yearwheel

Pull requests, bug reports, and behavioral design suggestions are very welcome!

## Privacy & Fixture Hygiene (Strict Rule)
This is a public repository. **Never** include real personal journal entries, private names, real financial numbers, Telegram tokens, or API keys in code, tests, screenshots, or commit messages. Use fictional demo data only.

## Local Dev Setup
```bash
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e ".[dev]"
cd frontend && npm install && npm run build && cd ..
```

Run backend + frontend dev servers side by side:
```bash
# Terminal 1
.venv/bin/yearwheel demo --no-open

# Terminal 2
cd frontend && npm run dev
```

## Quality Checks (Run Before Opening a PR)
```bash
.venv/bin/ruff check yearwheel tests
.venv/bin/mypy yearwheel
.venv/bin/pytest -v
cd frontend && npm run build
```

## Behavioral Attribution Convention
If you add or adjust a habit, streak, scheduling, or coaching mechanic, include a brief `Behavioral Basis:` docstring citing the empirical reasoning and link it in [RESEARCH.md](RESEARCH.md).
