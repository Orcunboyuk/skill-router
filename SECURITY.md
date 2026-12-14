# Security Policy

## Reporting a Vulnerability

If you discover a security issue in `skill-router`, please report it privately via GitHub Security Advisories or contact the maintainer before opening a public issue.

## Scope Notes

- `skill-router` only reads local `SKILL.md`, optional `catalog.json`, and optional `plugin.json` metadata files from directories you explicitly configure or standard local agent skill paths.
- It makes no outbound network requests and requires zero third-party dependencies.
