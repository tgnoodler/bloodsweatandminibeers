# The newsletter desk

Three saved workflows in `.claude/workflows/` make an issue of the Mini Beer Minute with a small team of agents.
Ask Claude, in any chat with this repo, to run them by name. Tanner is the editor at every step.

| Workflow | What it does | You give it | You get back |
| --- | --- | --- | --- |
| `minute-slate` | Pulls the week, runs the home build's story slate, and has three reporters pitch from different angles; a desk editor merges them | the week | about a dozen pitches, each with its facts, headline options and a form |
| `minute-draft` | Writes the pieces you picked, has a separate checker verify every fact against Sleeper, fixes what fails, edits for voice, and writes the issue copy file the home build's `gen3.py` turns into the page | the week and your picks and notes | `home/data/editorial/editorial_wkN.py`, a built preview, and a list of anything the checker could not confirm |
| `minute-check` | Fact-checks any issue page or draft against Sleeper | a file | every claim that does not hold up, with what Sleeper says |

The house rules the writers and editors follow are in `STYLE.md`. Nothing is published by these workflows: publishing
is a separate step Tanner asks for.
