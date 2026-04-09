# DocAPI Canonical Source

This repository is now the canonical source for the DocAPI product.

It owns:

- the deterministic API workbook generation pipeline
- the portal backend (`FastAPI` + worker + artifact store)
- the portal frontend source (`portal-web/`)
- the packaged runtime assets (`assets/`, `configs/`, `data/`, `scripts/static/portal-ui`)
- the release/build metadata (`pyproject.toml`)

`C:\Users\ISI202502\Desktop\docapi-tools` and `%USERPROFILE%\.docapi\runtime` are no longer treated as separate development sources.
They are managed deployment surfaces that must be synchronized from this repository.

## Product Shape

DocAPI exists for teams that still need Excel-based API design artifacts, but do not want the result to depend on one operator's machine, local scratch scripts, or manual workbook tweaking.

The product has two operator surfaces:

- `docapi` CLI
- `docapi server` portal

Both must run the same generation logic and the same quality rules.

## Canonical Source Rule

Edit product code here first.

Do not hand-edit these deployment surfaces:

- `C:\Users\ISI202502\Desktop\docapi-tools`
- `C:\Users\ISI202502\.docapi\runtime\Lib\site-packages`

After canonical changes, use the managed sync and audit scripts:

```powershell
powershell -File .\scripts\docapi_live_audit.ps1
powershell -File .\scripts\docapi_live_sync.ps1
```

To target only one surface:

```powershell
powershell -File .\scripts\docapi_live_sync.ps1 -Target live_repo
powershell -File .\scripts\docapi_live_sync.ps1 -Target runtime
```

The managed surface contract lives in [scripts/docapi_managed_surfaces.json](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/scripts/docapi_managed_surfaces.json).

## Local Development

Run the CLI directly from this repository:

```powershell
python -m scripts.docapi_cli --version
python -m scripts.docapi_cli health
python -m scripts.docapi_cli runs
```

Start the integrated portal from this repository:

```powershell
python -m scripts.docapi_cli server
```

The same server entry can also be reached through the installed command:

```powershell
docapi server
```

## Frontend Source

The portal frontend source now belongs in this repository:

- `portal-web/src/pages/LandingPage.tsx`
- `portal-web/src/pages/AppPage.tsx`
- `portal-web/src/lib/i18n.ts`

The served bundle lives under:

- `scripts/static/portal-ui/`

If frontend code changes, rebuild the portal bundle before syncing/publishing it.

## Packaging

This repository now contains the package metadata needed to build the product directly:

- [pyproject.toml](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/pyproject.toml)

That means product packaging, portal/backend code, and workbook generation are no longer split across multiple repos by design.

## Harness Note

This repository still carries harness/planning material for iterative development.
Those files are repo-local workflow artifacts, not deployment artifacts.

The deployment sync scripts intentionally promote only the managed product surface, not the full harness/planning tree.
