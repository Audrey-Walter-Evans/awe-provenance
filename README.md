# awe-provenance

**Audrey-Walter-Evans Provenance Gates.** A small command line tool for the six gates that should pass before a test touches a source.

By **Audrey Walter-Evans**, Freedom Angel Corp, ORCID [0009-0004-9108-3995](https://orcid.org/0009-0004-9108-3995).
Version 0.1.0. Licence: MIT. Python 3.9 or newer. No other packages needed.
[![DOI](https://zenodo.org/badge/doi/10.5281/zenodo.24635595.svg)](https://doi.org/10.5281/zenodo.24635595)

| Gate | Command | What it does |
|---|---|---|
| G1 Look first | `awe-prov look` | Search folders by file name or sha256, and log what you found (or "nothing") |
| G2 Hash | `awe-prov manifest`, `awe-prov verify` | Write a sha256 manifest. Check copies against it. A mismatch stops you |
| G3 Map | `awe-prov pagemap` | Check a page map: no blanks, no duplicate ids, one page offset for each volume |
| G4 Check | (by hand) | Use the [checklist](https://doi.org/10.5281/zenodo.24635367) |
| G5 Cite | `awe-prov cite` | Print the citation for this tool |
| G6 Gap log | `awe-prov gaps` | Every gap must have an owner, a date, and a request |

It never deletes or overwrites. A manifest is only added to (`--append`).

## Install

```bash
pip install git+https://github.com/Audrey-Walter-Evans/awe-provenance.git
# or, from a clone:
pip install .
```

## Try it

```bash
awe-prov look report.pdf ~/papers ~/downloads --log look-log.tsv   # G1
awe-prov manifest ~/papers -o manifest.sha256.json --root ~/papers   # G2, new manifest
awe-prov manifest ~/papers/new.pdf -o manifest.sha256.json --root ~/papers --append
awe-prov verify manifest.sha256.json --root ~/papers
awe-prov pagemap examples/page-map-template.csv               # G3
awe-prov gaps examples/gap-log-template.csv                   # G6
```

Exit code 0 means pass. Exit code 1 means a gate failed. Write the failure down. Do not change the manifest to make it pass.

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## What is not here

This tool holds no research data, no sign lists, no readings, and no private methods. It only checks files and tables that you give it.

## How to cite

**Cite as Audrey Walter-Evans.**

> Walter-Evans, A. (2026). *awe-provenance* (Version 0.1.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24635595

The concept DOI for all versions is https://doi.org/10.5281/zenodo.24635594. GitHub shows a "Cite this repository" button from `CITATION.cff`. `awe-prov cite` prints the same text.

Related work by the same author:

- [Audrey-Walter-Evans Exact Fraction Ledger Check](https://oaudrey.com/tools/exact-fraction-ledger-check/) (web tool)
- [Linear A and Linear B Corpus Holdings Counts](https://doi.org/10.5281/zenodo.24635365) (dataset)
- [Provenance Gate Checklist](https://doi.org/10.5281/zenodo.24635367)
- [The GORILA Problem: Finding the Zombie in the Linear A Pipeline](https://doi.org/10.5281/zenodo.24635350)
- [The Whole Linear A and Linear B Corpus](https://doi.org/10.5281/zenodo.24634084)
- [Deciphering Linear A with Zombies](https://doi.org/10.5281/zenodo.24481161)

## Pending

- The public contact email will be set to audreywalterevans@gmail.com once that account is confirmed. Do not use this address until then.

## Disclaimer

Working software. It has not been peer reviewed and may change.

## Use as a GitHub Action

```yaml
- uses: actions/checkout@v4
- uses: Audrey-Walter-Evans/awe-provenance@v0.1.0
  with:
    command: verify
    args: manifest.sha256.json
```

The step fails if any hash does not match. It reads files and never deletes or overwrites them.
