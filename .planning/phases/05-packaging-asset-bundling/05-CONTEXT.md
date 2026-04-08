# Phase 5: Packaging & Asset Bundling - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Package the current repo-local CLI as a distributable tool and make bundled runtime assets resolvable outside the source tree.

</domain>

<decisions>
## Implementation Decisions

### Packaging
- Keep the existing `docapi-tools` wheel path and strengthen it instead of renaming the package.
- Validate bundled assets/configs through a CLI health check so packaging regressions fail visibly.

### Runtime Assets
- Runtime must resolve packaged `assets/` and `configs/` from an installed wheel, not just from the repo.
- User-local config should live outside site-packages so later updates do not overwrite it.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `pyproject.toml` already exposes a `docapi` console entrypoint.
- `export_api_spec.py` and `provider_config.py` already have repo-vs-packaged path resolution patterns.

### Integration Points
- `scripts/docapi_cli.py`
- `scripts/export_api_spec.py`
- `scripts/provider_config.py`
- `scripts/runtime_support.py`

</code_context>

<specifics>
## Specific Ideas

- Add a runtime helper module instead of repeating ad hoc asset/config path logic.

</specifics>

<deferred>
## Deferred Ideas

- Background update service

</deferred>
