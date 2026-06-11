# Security Policy

## Supported scope

Security fixes are handled on a best-effort basis for the current public branch.

## Reporting a vulnerability

Please do **not** open a public issue for sensitive disclosures.

Use the maintainer contact route listed in `public.md` and include the impact, affected files or endpoints, and reproduction steps.

## Security notes

- Keep `backend/.env`, credential JSON files, and OAuth token files local only.
- SQLite data, exports, and generated assets under `backend/data/` may contain sensitive project information.
- If a credential JSON or token file was ever committed, rotate it and remove it from history.
- Review exported content before publishing it.
