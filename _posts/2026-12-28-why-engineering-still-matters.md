---
layout: post
tags: [ai, claudecode, programming, productivity]
title: "Why engineering still matters as of Dec 2026 / Claude Opus 5.6, and other tricky findings while vibe-coding"
---

Clean code is still a useful and respectable goal, however strong AI gets. Every duplicate costs reading, tokens, edits and missed fixes. AI adds code cheaply, which makes the discipline matter more.

## Not tilting at windmills

Some examples from one week of vibe-coding on an app and its SDK:

- Two list screens in the app were near-identical, while the SDK already had a paged grid. Copies hide the part that exists. Moving both screens onto it removed about three lines for every line it added.
- A button was hard to read on a details page. The fix was one line, and it reached all three kinds of details page at once.
- I asked for one more tab, and the agent began reading how the existing screen worked so the new one would work "the same way", that is, as a copy. I stopped it and asked for a shared base.
- Renaming every type in the SDK was safe because the tests held behaviour still. Clean code and tests pay for each other.
- My memory tool, [mmm](https://kraev.net/blog/building-mmm/), still keeps its package list in two places, the command line tool and the installer. It is on the task list only because two lists can disagree.
- I had to ask for its unattended runner to use the same task picker as its weekly report. Two pickers would have ranked the same tasks differently.

It isn't only my code. [GitClear's 2026 report](https://www.gitclear.com/the_ai_code_quality_maintainability_gap), covering 623 million changes, finds duplicated blocks up 81% from 2023 to 2026 so far, and the share of moved (that is, refactored) lines down from 21% in 2022 to 3.8%. This is a correlation with the spread of AI, and it does not prove the cause.

## After a big feature, groom

Implemented or, god forbid, vibe-coded a big feature? See what happened to your code metrics. Then spend at least the same time grooming and untangling the code before layering on more features.

## Rules I give my agents

- Write DRY and functional code.
- A new feature slots into what exists. Reordering an existing step, instead of adding a parallel path, is usually the sign that it composes.
- Leave the site cleaner than you found it, and ask first only when the cleanup is big or lossy.
- Don't name a helper that has one caller. A new function needs a second one.
- Docs, notes and comments state how things are now. History lives in git and release notes.
- Keep numbers that will go stale out of messages and docs.
- Add no dependency for what the standard library or a common tool already does.
- Report lines added and removed for each feature. Deleting code is the goal.
- Review your own work for over-engineering before calling it done.

## Shape it like an SDK, even if you never sell it

What you get:

- A boundary the compiler enforces, so shared code can't reach into the app.
- One place for each thing. Fix or restyle once, and every screen gets it.
- Cheap new features. A third tab of paged tiles reused the list, the tile and the details page.
- A smaller app, even while gaining features.
- Shared parts that are tested once, without app setup.
- Having to name things and decide who owns them.
- Less to read per change, for people and for AI.
- Parts that other apps can use later.

What happens without it can be seen elsewhere. In the Claude Code command line, I can voice dictate in the main prompt but not in the "by the way" panel. It looks like the input wasn't reused.

What it costs:

- Two repositories and version pin bumps.
- A public API to document and keep stable.
- Longer names to avoid collisions.
- Extra product polish, such as a changelog and examples, that pays off only with outside users.

I even think we should restructure the SDK monthly to keep the code in shape. It is forced grooming: asking what the boundary requires already shapes the code, and eventually the SDK form crystallizes. Crazy talk, I know.

## Extract at the first sign of reuse

Move a thing to a base as soon as it is about to be used again, before the second copy exists.

- There is one original, still fresh in mind, and nothing has drifted yet.
- Waiting for the second copy is like rebasing weekly instead of daily.
- The sign is obvious. A second paginated list of tiles is a carbon copy.
- For AI, generalized code means fewer tokens, so it should be faster too.

The risk is that with one real case and one planned, I can guess the shared shape wrong and need to reshape it. Reshaping early is cheap: a form I moved between packages right after building it cost little, with one app using it and the old widget left as a thin wrapper. Once released, the same move can break other people's code.

AI doesn't do this unprompted yet. It follows a clean structure well, but I still had to say "reuse".

## Bloc

Bloc, the Flutter state management library, is verbose and forces cut-and-paste anti-patterns. I've hated it since I saw it in the project's initial commit, and wanted it gone for a long time.

My problem with the design:

- Ceremony. Event classes, state classes and handlers for what a method call would do. The verbosity is astonishing.
- It is hard to do right and easy to do wrong. It gets in the way of proper patterns and invites anti-patterns.
- Copy-paste is the easy path. Each feature gets its own folder of boilerplate, so the next one starts as a copy.
- More code to maintain forever, with more lines, more files and more places to fix the same thing.

From this app:

- A details screen emitted "updating" and "updated" states just to repaint a selected tag. It is now one `setState`.
- That screen also kept its data both in bloc fields and in the emitted state.
- I added a shared base bloc as an intermediate step. The two list screens stayed near-duplicates until the list became one shared component.

## Comments are technical debt

This one is deliberately controversial.

> Comments are technical debt the moment they are written. Good APIs, clean and expected, document themselves, so I reshape code whenever it helps. Developers don't read the code any more; comments survive as tradition, hence "minimal, single line". They add work for every agent that touches the code: a true one tells it little, and a stale one misleads it. Net negative.

Trivial comments are evil. A comment earns its place only if it is non-trivial, or if it documents public API surface with one line that says what the name can't.

Non-trivial means that the reason lives outside the code, so a competent reader would likely "fix" it and break something:

- `// this workaround is here until we migrate to Y 1.2.3` also says when it can be deleted.
- `// a modal sheet is not moved by the keyboard` stops the padding being removed as redundant.

A comment that restates code is pure cost, a "why" comment is cheap insurance, and a "why" that could be a test should be one. A test fails when it stops being true. Some things resist testing, such as a quirk that only shows on a real phone.

One more check is whether the comment would stay true if the code moved. A platform quirk travels with the code. A comment naming the package, the owner or the caller goes stale on the first move, and nothing fails. I moved a class from an app into an SDK and its comment went along, still saying "What only the logged-in app has". Static analysis and tests passed, since neither can fail on a comment.

In fairness, a "why" comment carries what no name can, people using an SDK see its doc comments on hover, and agents do read comments, which is exactly why a stale one misleads them.

## What I can't claim yet

- Moving code does not create reuse. One component was used in three places before the move and in the same three after. Another did gain reuse, going from two tabs to four.
- Reuse beyond one app stays a promise until a second consumer exists.
- Part of the gain comes from any careful rewrite, not from the SDK boundary.
- The app shrank while gaining features, but total lines grew. Features were added in the same period, so the cost of the structure alone is not known.
- All of this is safe only with tests that hold behaviour unchanged.
- I have not yet measured the comments claim, by giving an agent the same tasks with comments kept, removed and deliberately stale.

## Sources

- GitClear, [The Maintainability Gap: AI Code Quality in 2026](https://www.gitclear.com/the_ai_code_quality_maintainability_gap)
- ivector, [a summary of the GitClear report](https://www.ivector.co/blog/gitclear-2026-ai-code-maintainability-debt)
- DevClass, [on GitClear's 2025 report](https://www.devclass.com/ai-ml/2025/02/20/ai-is-eroding-code-quality-states-new-in-depth-report/1626250)
