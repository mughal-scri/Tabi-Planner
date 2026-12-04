# Changelog

## Unreleased

- Added offline E1, E2, and E3 experiment tables and measured Phase 5 report notes; optional E1/E2 figures are generated when Matplotlib is installed.
- Added an optional worked-example notebook for the existing five-day, multi-city planning pipeline, with tables, maps, and an animated day route.
- Made interest matching exact on category id throughout the expert system and planner; tag-only matches no longer receive an R6 bonus.
- Added notebook structure and optional execution tests without adding notebook dependencies to CI.
- Updated project documentation and usage commands for the completed multi-city phases and optional notebook tooling.

## 0.1.0

- Initial project scaffold, shared models, configuration, and Tokyo seed data.
- Added offline knowledge helpers and validation tests.
- Completed Phases 1 to 4B: master dataset, expert rules, A* and Greedy, multi-city trip planning, CLI, interests, and local web UI.
