# DocAPI Product Surface Prototype

This repository now includes a static product-surface prototype for the DocAPI homepage and operator workspace.

## Routes

- `/` → product homepage
- `/app` → operator workspace

The prototype lives under `product-surface/` and is intentionally framework-free so it can be reviewed quickly alongside the planning artifacts for Phases 21-25.

## Quick Launch

From the repo root:

```powershell
python -m http.server 4173 --directory product-surface
```

Then open:

- `http://127.0.0.1:4173/`
- `http://127.0.0.1:4173/app/`

## Workspace Cleanup

This repo now includes a safe cleanup command for transient runs and probe directories.

Preview the cleanup plan:

```powershell
python -m scripts.docapi_cli cleanup --prune-versioned-output-dirs --prune-loose-output-files --json
```

Apply the cleanup:

```powershell
python -m scripts.docapi_cli cleanup --prune-versioned-output-dirs --prune-loose-output-files --apply --json
```

The cleanup keeps the latest versioned `team_demo_*` output directory per prefix, deletes known loose output garbage such as one-off batch plans and duplicate root-published workbooks, and does not touch final artifact packages unless you delete them explicitly.

## Key Docs

- `docs/product-surface-ia.md` — route model and IA contract
- `docs/product-language-system.md` — bilingual terminology and design-system rules
- `docs/product-surface-acceptance.md` — acceptance checklist and prototype limits

## Current Scope

The prototype focuses on:

- homepage positioning
- flow-centric narrative
- operator workspace information architecture
- shared English/Japanese terminology
- acceptance-ready visual polish

It does not yet include:

- live backend data
- a browser-first orchestration backend
- formal portal-native feedback intake
