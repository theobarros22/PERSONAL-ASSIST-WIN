**English** · [Português (Brasil)](CONTRIBUTING.pt-BR.md)

# Contribute to Skydiver for Windows

Want to make a lesson easier to follow or help the assistant recognize when a task has actually finished? A reproducible observation is as welcome as a code change. We test on Windows x64. English and Brazilian Portuguese are both welcome.

## Pick a first task

| Interest | Try one small test | Share |
| --- | --- | --- |
| Reader testing without coding | With a test copy of the reader, use the [sample passage](README.md#try-the-reader). Pause during the second sentence and ask to hear it again. | Where speech resumed, whether highlighting matched it if applicable, and whether focus moved. |
| Accessibility | Pick NVDA, 200% display scaling or high contrast for [accessibility test V05](docs/superpowers/plans/leitura-inteligente/VALIDACAO.md). | Your Windows version, configuration, focus order, expected announcement and what you heard. |
| Documentation | Follow [setup](README.md#set-up-a-development-environment) in a new directory on a data drive. | The first unclear step, how you understood it and wording that would have helped. |
| Regression tests | Pick an open case in the [Windows inventory](docs/CASOS-WINDOWS.md). Search for existing tests and agree on scope before starting. | The case ID, trigger, expected result, synthetic reproduction and a test that catches the regression. |

Check [issues](https://github.com/theobarros22/skydiver-for-windows/issues) and [open pull requests](https://github.com/theobarros22/skydiver-for-windows/pulls) first. If someone is already working on a case, offer to reproduce it independently. For a feature idea, describe the problem and how we could tell it was solved.

## Report a problem

Copy these fields into an issue. Use invented text and test windows. Never attach recordings, work screenshots, keys, configuration files, personal paths or raw logs. Report sensitive security or privacy concerns privately to the maintainer.

```text
One-sentence summary
Windows version, architecture and project revision
Feature and settings
Numbered steps using synthetic data
Expected result
Actual result and frequency
Impact and any workaround
```

## Submit a change

1. Read the [project rules](AGENTS.md) and [parity criteria](docs/PARIDADE.md). Keep licenses and compatibility identifiers intact. The first reader version already exists.
2. [Set up your environment](README.md#set-up-a-development-environment). Check your remote and working tree. If work is underway, leave it untouched and use a separate copy on a data drive.
3. Start from the latest `origin/main`. Choose a descriptive branch name and keep each PR focused on one change.

```powershell
git remote -v
git status --short --branch
git fetch origin main
git switch -c docs/reader-first-steps origin/main
```

4. For a bug fix, reproduce the problem first and add a regression test. Use synthetic data, mock providers and disabled real input. Do not control the mouse or keyboard or install over an everyday environment.
5. Follow the [Python and Rust test instructions](README.md#test-without-controlling-the-desktop) and run `git diff --check`. Review selected files with `git diff --cached`. Keep binaries, caches and local outputs out of the PR.
6. Push only your branch and open a PR targeting `main`. Explain the change, reproduction steps, passes, failures, skipped cases and remaining hardware checks. Check CI. Wait for review and merge authorization.

A simulation demonstrates only the scenario it models. For a real-world case, include the evidence required by the [Windows plan](docs/WINDOWS.md).

## Keep both languages useful

Update the English page and its Brazilian Portuguese counterpart together. Keep links, commands, UI labels and test IDs consistent. Use the language switch at the top to check both pages.

## Suggested test for a future document workflow

Design a synthetic expense sheet with a missing date, an impossible date, a missing amount and a likely duplicate. Write the expected answers before testing. Keep the original unchanged. Work on a copy. Flag uncertain rows, leave undated amounts unassigned and preserve suspected duplicates for review. Reopen the saved copy and independently check row counts, formulas, totals and any requested chart. Change one sample amount to confirm the formulas recalculate. Report silent guesses and false claims of completion separately from speed.

This is a proposed test case. It does not require a live desktop or access to personal files.
