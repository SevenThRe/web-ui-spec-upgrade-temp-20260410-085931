# Phase 7: Release Command & Publish Flow - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Give maintainers a single command that builds wheel + manifest + installer/update scripts for distribution.

</domain>

<decisions>
## Implementation Decisions

- Reuse the existing CLI entrypoint and add a maintainer-facing `release` subcommand.
- Emit installer scripts and manifest in the same output directory so the release folder can be published as-is.

</decisions>
