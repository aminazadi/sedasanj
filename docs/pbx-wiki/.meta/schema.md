# YAML frontmatter schema for pbx-wiki pages

Required fields:

- `title` (string): page title as on source.
- `source` (string, URL): canonical source URL.
- `system` (enum): `asterisk` | `freepbx` | `issabel` | `shared`.
- `component` (string): top-level section, e.g. `Configuration`, `Deployment`.
- `version` (string): target version or `all`.
- `kind` (enum): `concept` | `reference` | `howto` | `api` | `troubleshooting`.
- `tags` (list[string]): lowercase keywords.
- `last_verified` (date, ISO): when content was fetched/verified.

Optional fields:

- `related` (list[string]): relative paths to related wiki pages.
- `deprecated` (bool): whether the feature is deprecated.
- `since` (string): version introduced.
- `removed_in` (string): version removed.

Rules:

1. One topic per file. Split long pages (> ~400 lines) into sub-pages.
2. Filenames: lowercase, hyphenated, ASCII only.
3. Cross-references must be relative Markdown links.
4. Code blocks must declare a language.
5. Never include secrets or credentials in examples.
