# dbt three ways

`dbt-core`, dbt Fusion and `dbt-oss` have very similar names and quite different opinions about your mistakes.

This repo installs all three next to each other, makes the same four mistakes in each, and shows you who noticed. No warehouse, no account, no credentials. It runs on DuckDB on your own machine.

## Quick start

You need Git and Python 3.11 or newer.

```bash
git clone https://github.com/austinAbraham/dbt-three-ways
cd dbt-three-ways
python3 try.py
```

On Windows, use `python` instead of `python3`.

The first run downloads all three, so give it a couple of minutes. Each one gets its own virtual environment inside `.venvs/`, so your own dbt install isn't touched.

## Which one is which?

| | Also called | Install | Pinned in |
|---|---|---|---|
| **dbt-core** | dbt v1 | `pip install dbt-core` | [`envs/dbt-core.txt`](envs/dbt-core.txt) |
| **dbt Fusion** | dbt v2, or officially just "dbt" | `pip install dbt` | [`envs/dbt-fusion.txt`](envs/dbt-fusion.txt) |
| **dbt-oss** | dbt Core v2, for a while | `pip install dbt-oss` | [`envs/dbt-oss.txt`](envs/dbt-oss.txt) |

They need separate environments. Fusion and dbt-oss can't share one.

## The mistakes

| Folder | What's wrong |
|---|---|
| [`1-yaml-typo`](mistakes/1-yaml-typo) | `desciption` instead of `description` |
| [`2-missing-macro`](mistakes/2-missing-macro) | Calls a macro that doesn't exist |
| [`3-missing-variable`](mistakes/3-missing-variable) | Uses a variable nobody set. This is [the exact example from dbt's docs](https://docs.getdbt.com/docs/dbt-versions/dbt-upgrade/upgrading-to-v2) |
| [`4-missing-column`](mistakes/4-missing-column) | Selects `amuont` instead of `amount` |

Each one is copied over a clean copy of [`project/`](project) in a temporary folder, so they never pile up. For the column check, Fusion and dbt-oss also get `--static-analysis strict`, which dbt-core doesn't have.

## What happened when I ran it

30 December 2026, with dbt-core 1.12.8, Fusion 2.0.20 and dbt-oss 2.0.15. Linux, Mac and Windows all gave the same results.

| | dbt-core | dbt Fusion | dbt-oss |
|---|---|---|---|
| No mistakes: build | Passed | Passed | Passed |
| YAML typo: parse | Passed | Stopped | Stopped |
| Missing macro: parse | Passed | Stopped | Stopped |
| Missing variable: parse | Passed | Passed | Passed |
| Missing variable: compile | Stopped | Stopped | Stopped |
| Missing column: compile (strict for v2) | Passed | Stopped | Warned, passed |
| Missing column: run | Stopped | Stopped | Stopped |

**Stopped** means dbt refused to carry on. **Passed** means exit code 0 and no complaint.

Two rows to look at twice:

- In strict mode, Fusion finds the missing column before anything is built. dbt-oss prints a warning that the check didn't run, then exits 0, so a CI job would go green.
- The last row is a plain `dbt run`, without strict mode. All three send the query, and it's DuckDB that says no.

The full output is in the [Actions tab](https://github.com/austinAbraham/dbt-three-ways/actions).

## See the real output

`try.py` runs dbt for you and collects the results. To see exactly what dbt prints, colours and all, run it yourself on the `missing-column` branch. It's the same project with [one word misspelt](https://github.com/austinAbraham/dbt-three-ways/compare/main...missing-column): `amuont` instead of `amount`.

Run `python3 try.py` once first, because that installs all three. Then switch branch:

```bash
git switch missing-column
cd project
```

**dbt Fusion** stops before anything is built:

```bash
source ../.venvs/fusion/bin/activate
dbt compile --static-analysis strict
```

**dbt-oss** warns you that it didn't check, then passes. The `0` at the end is what your CI would see:

```bash
source ../.venvs/oss/bin/activate
dbt compile --static-analysis strict
echo $?
```

**dbt-core** only finds out when the database says no:

```bash
source ../.venvs/core/bin/activate
dbt run
```

Fix the typo in `models/revenue.sql` and run them again to see all three pass. When you're done, undo your changes and go back:

```bash
deactivate
git restore .
cd ..
git switch main
```

On Windows PowerShell, use `..\.venvs\fusion\Scripts\Activate.ps1` instead of the `source` line, and `$LASTEXITCODE` instead of `echo $?`.

Run `try.py` from `main`. On the other branch, its "No mistakes" row has a mistake in it.

## Other things to try

```bash
python3 try.py oss       # just one of them: core, fusion or oss
python3 try.py --show    # print everything dbt said
python3 try.py --today   # which version an unpinned install would pick right now
```

## Why 2 February 2027 matters

Today, `pip install dbt-core` gives you v1. [dbt's docs](https://docs.getdbt.com/docs/dbt/dbt-namespace-migration) say that from 2 February 2027, the same command with no version pinned will give you dbt-oss. Unpinned `dbt-snowflake`, `dbt-bigquery` and `dbt-redshift` will bring in the full v2.

Run `python3 try.py --today` before and after that date and compare. If you want to stay on v1, pin it:

```
dbt-core==1.12.8
```

## Licence

The code in this repo is MIT. The three dbts have their own licences: `dbt-core` and `dbt-oss` are Apache 2.0, and Fusion is partly proprietary. This repo doesn't include any of them, it only installs them from PyPI. I'm not affiliated with dbt Labs.

Made by Austin for [Totally “Normal” Data](https://totallynormaldata.substack.com). Question the data.
