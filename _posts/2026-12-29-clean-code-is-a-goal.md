---
layout: post
tags: [ai, claudecode, programming, productivity]
title: "Asking for clean code is not enough: give the agent a measure"
---

[Clean code still matters](/blog/why-engineering-still-matters/) when an AI writes it, and asking for it is not the same as getting it. [GitClear's 2026 report](https://www.gitclear.com/the_ai_code_quality_maintainability_gap), covering 623 million changes, finds duplicated blocks up 81% from 2023 to 2026 so far, and the share of moved (that is, refactored) lines down from 21% in 2022 to 3.8%. This is a correlation with the spread of AI, and it does not prove the cause.

I am usually very vigilant, and it still took me several rounds.

## A general rule does nothing

My `CLAUDE.md` says "Always write DRY and functional code". With that loaded, I asked for one more tab, and the agent started reading an existing screen so the new one would work "the same way". That is a copy, and I stopped it.

A rule like this is text an agent can skip. It names no moment to act and asks for nothing I can check.

## A sharper rule and a hook help

So we rewrote it together:

- **When:** before writing a new screen, class or function, and whenever "like" or "same way as" describes it.
- **Do:** search for an existing part first. Reading a file in order to imitate it means extract from it.
- **Show:** say "Reuse: what exists; extracting: what", or what was searched. A missing line is easy to spot and reject.

A rule is still only a nudge, so I also added a hook to [mmm](/blog/building-mmm/), my memory tool. A hook runs whether or not the agent remembers: every time a new source file appears, it asks what was searched for to reuse.

## Still copied

The same day the agent had to hide a button from one user role. It wrote one more copy of a role check that already existed in several places. It had seen them, and the hook stayed quiet, because no new file was created.

"Why reuse IS NOT DEFAULT?" The honest answer was that the rule said so, and it added the copy anyway.

## Principles nobody wrote down

The next day it planned around a public class that held nearly everything about the signed-in account, from the data to how the screen looked. That class should never have been public. That is object-oriented design 101.

My `CLAUDE.md` mentioned OOP and OOD once, in passing, as an example of a habit. It stated no principle. I had assumed them. Now they are written down: one reason to change per class, dependencies point one way, public means somebody outside needs it.

An AI does not yet know by feel what clean code is. What it feels like to me has to be spelled out, and even then it is followed only most of the time.

# The result: a goal the agent can measure

What finally worked is a goal with a measure that is easy to reproduce and deterministic: same code, same number. I use [kimun](https://github.com/lnds/kimun), a code metrics tool whose command is `km`.

- **A file the change touches must not get worse.**
- **Import cycles must not grow.**
- **Every plan names its measure, today's value and the goal before work starts.** A cleanup improves it, a feature holds it.

With that in the plan, I let the agent run unattended. `mmm verify` also names the files that got worse on a branch.

Picking the measure took a few tries:

- The score of the whole project moved by about 0.6 over an entire branch, and it can fall when you delete clean code. It gates nothing.
- The same score limited to changed files named names: a player timeline went from 100 to 72, a filter view from 99.6 to 81.1.
- The class I had just called bad design scored 96, an A+. A good score inside a file says nothing about the design between files, so I count import cycles too.
- In the app, 92 files all depended on each other in one circle. Removing two imports took that to 47.

A number does not argue, and the agent can run it as often as it likes.

## Why Dart in kimun matters to me

I found an open source project I love, and I am going to contribute to it. kimun measured Dart files one at a time, but it could not follow one Dart file to another.

- [Pull request 369](https://github.com/lnds/kimun/pull/369) adds Dart to its dependency and impact commands. kimun's own gate rejected my first version, because one more copy of the same code took a file's score down. I had to clean up before asking anyone to review it.
- [Issue 370](https://github.com/lnds/kimun/issues/370) proposes metrics per class: coupling, cohesion and depth of inheritance, Dart first. These are the measures closest to the design mistakes above.

Better Dart support in the analyzer means a tighter goal for my agent, and that means better code from AI in my own projects.

## Holistic distributed software development, so to speak

The loop now spans more than the code I am writing. A mistake becomes a rule. A rule that gets skipped becomes a hook. What a hook cannot see becomes a metric. A metric the tool lacks becomes a pull request to the tool. People and agents work across several repositories and somebody else's project, and each round makes the next one cheaper.

## What I can't claim yet

- The pull request is open, not merged, and the class metrics are only a proposal.
- This is a couple of days of data from my own projects, not a study.
- No measure I have says that a class is badly named or should not be public. That is still my job.

## Sources

- GitClear, [The Maintainability Gap: AI Code Quality in 2026](https://www.gitclear.com/the_ai_code_quality_maintainability_gap)
- ivector, [a summary of the GitClear report](https://www.ivector.co/blog/gitclear-2026-ai-code-maintainability-debt)
- DevClass, [on GitClear's 2025 report](https://www.devclass.com/ai-ml/2025/02/20/ai-is-eroding-code-quality-states-new-in-depth-report/1626250)
- [kimun](https://github.com/lnds/kimun)
