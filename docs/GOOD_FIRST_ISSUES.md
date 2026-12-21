# Good first issues

## 1. Suggest the right anchor

When a heading is not found, suggest the closest one: `no heading "#instalation"; did you mean "#installation"?`

## 2. Report permanent redirects

Add `--redirects` to list web links that answer with 301 or 308, with the new address.

## 3. Read reStructuredText

Check links in `.rst` files, starting with `` `text <url>`_ `` and image directives.

## 4. Settings file

Read options from `[tool.link-rot]` in `pyproject.toml` or from `.link-rot.toml` (Python 3.11 has `tomllib`).

## 5. JSON output

Add `--json` to print the result for other tools.
