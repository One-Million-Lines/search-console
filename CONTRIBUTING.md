# Contributing

Thanks for your interest in OrganicLoop.

## Local setup

```bash
make install
```

Run the app in two terminals:

```bash
make backend
make frontend
```

## Validation

Before opening a PR, run:

```bash
make test
make build
```

## Guidelines

- Keep docs aligned with the current pipeline and route structure.
- If you add or change env vars, update `.env.example` and `backend/.env.example` together.
- Do not commit local credential JSON files, OAuth tokens, or exported content.
- For backend workflow changes, include the endpoints or services affected.

## Pull requests

Please include:

- a short summary
- why the change is needed
- test notes
- screenshots for frontend changes when relevant

## Coordination

See `public.md` for the public collaboration note.
