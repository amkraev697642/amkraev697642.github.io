---
layout: post
tags: [claudecode, claude, ai, productivity]
topic: mmm
title: "Building mmm aka meta³: memory layer for Claude, and his frenemy Cursor — on top of oh-my-claude wiki, with Claude Code"
---

![Mikhail Bulgakov is authoring a final version of Master and Margarita, undated photo from archives](https://kraev.net/assets/mmm-bulgakov.jpeg)

*Mikhail Bulgakov is authoring a final version of Master and Margarita, undated photo from archives*

Recently, I lost 38 seconds and a few tokens — which are still cheap but who knows what follows — to a question that should have cost nothing: where’s our todo list? *Our* meaning *my*, but maintained by *oh-my-claude* plugin in a tangled net of .md files managed by the said plugin. Not because the answer was hard to find in principle, but because it didn’t live in one consistent place.

I’d been running *oh-my-claudecode*’s wiki for a few months by now — it’s genuinely good as a starting point, and it’s still what *mmm* sits on top of, not a replacement for it. Real use across N (N ~ 10) active projects in M (M ~ 5) unrelated domains, but sharing common traits — a lot of them are mobile apps and SDKs, and workflow requires launching/testing/monitoring mobile apps on devices and simulators, for example, hence global tier. This quickly exposed missing multi-project composability of knowledge in omc tooling.

Cross-project knowledge lived behind MCP tools sandboxed to a single repo, so my agent could read the global wiki from one project and never write to it from another. Every project’s wiki was git-ignored, correctly, which also meant none of it survived a laptop swap. And there was no way to ask “what do I already know about X” without manual searches. And no way to share with colleagues — be it global or per-project.

I am a consultant, plus who can resist a little vibe-coding on the side? But project and client boundaries must be strictly observed at all times — hence it’s important that this knowledge must be *compartmentalized* (per project + global), *shareable*, and *trackable* — outside of main project repository, of course. Colleagues at one client wouldn’t care about other projects, and that is the best case.

None of that needed a new wiki format. It needed a thin layer on top of the one I already had. And a cleanup pass on already accumulated knowledge.

### 0. Introducing a simple agent and human memory tool — mmm

Yet-another-attempt to upgrade memory, for my agents — they are forgetful when not managed — and my own too. It is fitting my workflow well. Like a *cat* was built for *grepp*ing, this was built for c*laud*ing. And *cursor*ing — I have teammates who prefer doing that. Unix was built from the ground up in this manner. Standard input/output, pipes, simple command line tools.

### 1. Using (meta)

The everyday loop is *mmm query* “some term” — *ripgrep* with a little wiki-structure awareness on top, ranking a title match over a body match, surfacing whatever [[links]] a page already carries — and *mmm ask* when a question needs actual synthesis, which is the same query narrowed and piped into one *claude -p* call. Neither needs an index kept in sync, because neither maintains one.

I knew this was an important requirement too: most of this loop should be on cruise control. A SessionStart hook briefs Claude Code with the open tasks before I’ve typed anything; on Cursor, a rule does the same by pointing at the index first. The agent’s own research pass consults the same memory I’d query manually — I’m often not even the first reader in a session. Instantly available to your agent and you.

### 2. Contributing (meta²)

Adding to it is *mmm import* (an interactive Claude session that reads a stray file or folder and places it properly), mmm doctor (fixes links, resolves nothing leaked into git, no secrets), and mmm pack.

Pack is where the unrelated domains I actually work across mattered most. *mmm pack --project &lt;key&gt;* archives one project’s knowledge, not the whole store — so a machine set up for one client never needs to carry another client’s notes at all, encrypted or not. That’s not a feature I added for generality. It’s the actual reason the tool has a per-project tier instead of one flat pile.

### 3. Contributing to the tool itself (meta³)

As expected — no, rather, planned, by yours truly, almost nothing here needed inventing.

The .md format *omc* uses for wiki entries already existed. *Ripgrep* already searched faster than anything I’d build. Claude Code already had an */init* command that writes documentation for a codebase with no CLAUDE.md — I didn’t need a doc generator, I needed to run that first and let my existing indexing step run second. *7z* already did AES-256 encryption — although this part needs PGP integration for actual security creds. *git check-ignore* already knew, with certainty, whether a path would leak into a commit. The discipline was noticing, every time I reached for something new, that an existing mechanism already did the job if sequenced correctly.

That habit paid for itself directly once: restructuring the entire store’s layout mid-build — splitting the tool from the data after the fact — cost zero new code, because the existing “recreate the link if it’s missing or stale” logic simply healed the new layout on the next run. I’d never architected special recovery logic. I’d written idempotent setup, and recovery turned out to be the same operation run twice.

The workflow mirrors what I’d use for any project like this: Plan mode as the default entry point, Opus for the architecture calls, Sonnet for implementation once the shape was settled. The bugs that mattered weren’t clever ones. A fresh install crashed on the first command because nothing bootstrapped the registry file if it didn’t exist — invisible on my own machine, since mine already had one. A secret-scanner I’d built to catch leaked credentials correctly flagged the word “password” inside a design document about encryption. I didn’t loosen it. That’s exactly what it was supposed to do.

### 4. Composability was the word of the evening

It took a few weeks to take shape as a *composable* idea in my head. Well-fitting, that is. Implementation — elapsed: ~8 hours 1st iteration + ~4 hours 2nd pass on *mmm* features, after using it in real life. Adoption is not very active — most devs worth their salt just vibe-code their own tools these days. Maybe later, when token budgets will be scarcer :)

Whole ordeal is about 1000 lines total — the shell script, Python helpers, three hooks, docs. The wiki underneath it, after the restructure: 57 pages, zero broken links, one secret-scan still deliberately blocked because it’s a real decision, not a false positive. Use it as code or as an idea to build your own, slightly different workflow. The future of work is now. How long it will last, we don’t know, but that has been known at least since *Mikhail Bulgakov* mentioned in his *Master and Margarita* opus — “Yes, man is mortal, but that would be only half the trouble. The worst of it is that he’s sometimes unexpectedly mortal — there’s the trick!”

*mmm* v0.0.2 is up at [https://github.com/amkraev697642/mmm](https://github.com/amkraev697642/mmm) — MIT-licensed, no account, no server, nothing beyond tools most people already have. It doesn’t replace oh-my-claudecode’s wiki. It’s the layer that makes the same wiki portable across machines and legible across projects, which is the part I actually needed.

## Now: December 2026

Everything above was written for v0.0.2. *mmm* is at v0.5.0 today, and this is what changed:

- **Domains.** A third tier between global and project: knowledge shared by every repo of one organization or topic, with its own git identity.
- **Two computers.** `mmm push` and `mmm pull` sync the store through a git repo that holds only an encrypted archive, with a real 3-way merge.
- **More agents.** Claude Code and Cursor, plus Copilot CLI, and a small MCP server for clients that cannot read the files directly.
- **Unattended work.** `mmm next` picks a project's best open task and runs it in a separate worktree with no git credentials, leaving a diff and a report. `mmm weekly` reports on budget, tasks and goals.
- **Guard rails.** `mmm verify` fails a test run that ran zero tests, and a hook stops the agent from writing to GitHub or GitLab.

The "about 1000 lines" is now more than 3000, tests and docs not counted. So much for small.
