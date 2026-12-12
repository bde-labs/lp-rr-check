Check one saved LP line for a 16-bit preference and one absolute domain name.

[![Checks](https://github.com/bde-labs/lp-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/lp-rr-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-blue) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with `uvx --from git+https://github.com/bde-labs/lp-rr-check lp-rr-check samples/clean.txt`, or install with `pipx install git+https://github.com/bde-labs/lp-rr-check`.

From a checkout:

```sh
python3 -B -m lp_rr_check samples/clean.txt
```

```text
preference: 10
name: loc-a.sample.test.
```

## What it checks

The input is one saved LP line with an optional LP type, a 16-bit preference, and an absolute domain name. It checks presentation escapes and DNS label and wire length limits. Errors are reported without echoing the input.

## Scope and non-goals

This tool reads one file. It does not query DNS, rank records, or compare the name to an owner name.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
