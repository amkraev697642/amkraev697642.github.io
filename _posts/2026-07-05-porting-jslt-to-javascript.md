---
layout: post
tags: [javascript, java, claudecode, ai]
topic: jslt
title: "Porting the JSLT Java Runtime to JavaScript with Claude Code"
---

*How AI, a mature codebase, and an excellent conformance suite turned a porting project into an exercise in preserving behavior rather than rewriting software.*

When I started integrating JSLT into one of our backend projects, the need for a JavaScript implementation appeared almost immediately. Not because Node.js had suddenly become part of the backend, but because browser-based testing and editing of .jslt files quickly became an obvious next step. A playground, an interactive mapper, CI jobs that could validate transformations without dragging a JVM into the workflow—all of these become substantially easier once the runtime itself is available in JavaScript.

There wasn’t one, so I decided to port the reference runtime — or, more accurately, to orchestrate Claude Code while it ported it. That distinction matters because this was never an exercise in asking an LLM to invent a transformation language from scratch. The language already existed, the runtime already existed and, perhaps most importantly, the behavioral specification already existed in the form of a mature Java codebase accompanied by an extensive upstream conformance suite.

Given good source code and good tests, today’s coding assistants become remarkably good at preserving behavior. My job therefore consisted much less of writing JavaScript than of deciding *what* should be preserved, reviewing every significant architectural decision, and resisting the temptation to let the implementation drift away from the original simply because JavaScript offered shinier alternatives.

## Choosing parity over idiomatic JavaScript

I still have warm feelings for Java; twenty-five years of writing Java is no joke. JavaScript, on the other hand, has always been more of a *mean to an ends* for me. That made the architectural decision surprisingly straightforward.

The objective was never to produce an idiomatic JavaScript library. It was to make the Java runtime continue to exist under a different execution environment. Consequently, the implementation strategy was intentionally conservative:

- Mirror packages and source files one-to-one.
- Preserve naming whenever practical.
- Keep algorithms recognizable.
- Prefer behavioral parity over stylistic elegance.

Every ported file carries a comment pointing back to its original Java counterpart. That may seem old-fashioned, but it turns future maintenance into a two-pane comparison rather than an archaeological expedition through a clever rewrite. The resulting code is not particularly “JavaScripty,” and that is entirely intentional. Future contributors should be able to compare the Java and JavaScript implementations side by side and immediately understand how one maps onto the other.

Better yet, most future changes should be almost mechanically portable — a task I would happily delegate to Sonnet again, or perhaps even to Haiku, on the assumption that creativity remains unnecessary.

Using Plan mode is essential for such endeavours. I have it as default when Claude starts, in fact. Claude proposed a dependency-aware migration plan that closely followed the structure of the original runtime. I used Opus to construct that overall strategy and Sonnet for the implementation itself. Surprisingly little required correction, which immediately increased my confidence that Claude had understood both the architecture of the runtime and the constraints of a faithful port.

The port naturally divided into several stages, each corresponding to a major subsystem of the original implementation and each presenting a different class of compatibility problems. Sonnet would ask 1–2 clarification questions before each stage, again, very sharp and confidence inspiring, and then it’s smooth sailing without me steering until the next stage.

It could have been even faster, and even less hands-on, but I intentionally went stage by stage, because I wanted to do a review after each stage and I wanted to actually read what Claude was saying while implementing it. And then maybe even stop for a few seconds to reflect on implementation details. Like in the good old days, like I actually had time to reflect.

## Stage 1 — Rebuilding Jackson’s JSON tree

JSLT does not evaluate plain Java objects internally. Like many JVM projects, it operates on Jackson’s JsonNode hierarchy, so the first task was not writing a parser but recreating the entire value model.

NullNode, BooleanNode, TextNode, ArrayNode, ObjectNode, together with a complete numeric hierarchy capable of distinguishing integers, floating-point values and arbitrary-precision numbers, all had to exist before meaningful evaluation could begin.

At first glance this appears unnecessary. JavaScript already has objects, arrays and numbers. Unfortunately, JSLT’s observable behavior depends on distinctions that JavaScript deliberately hides.

One of the first bugs discovered during implementation illustrates the point. Numeric equality initially behaved much like loose JavaScript equality, allowing 5 and 5.0 to compare as identical. Jackson—and therefore JSLT—does not.

Fixing the issue was less about changing an operator than about preserving an existing behavioral contract. Similar issues appeared around safe conversion between BigInt and Number, JSON serialization and cross-type numeric comparisons; exactly the sort of details that rarely appear in demonstrations but inevitably surface when a comprehensive test suite begins exercising edge cases.

## Stage 2 — The evaluation engine

With the value model in place came the evaluation engine itself: scopes, expression trees, variable slot management, object construction, comprehensions, operator overloading and every expression node that collectively defines how JSLT executes a transformation.

One of the first genuinely interesting challenges appeared around compile-time regular expression optimization. The Java implementation relies on marker interfaces and type relationships that have no obvious JavaScript equivalent.

Preserving the optimization therefore required preserving intent rather than syntax — a recurring theme throughout the port. The final solution maintained identical observable behavior while using mechanisms that made considerably more sense in JavaScript.

## Stage 3 — Built-in functions

JSLT ships with roughly fifty built-in functions. Most were straightforward. Several were anything but.

parse-time() and format-time() required translating Java's SimpleDateFormat semantics onto JavaScript's Intl APIs. parse-url() had to reproduce subtle java.net.URL behavior even where WHATWG URLs disagreed. sha256() required a synchronous implementation suitable for both browsers and Node.js.

Again, the interesting work was rarely implementing functionality. It was matching behavior.

The upstream conformance suite repeatedly exposed assumptions that would have been easy to overlook:

- fallback() distinguishes missing values from false, 0 and empty strings.
- fromJson("") returns null.
- Modulo semantics differ subtly from what many developers intuitively expect.

None of these behaviors are individually difficult to implement. Collectively they define the language.

## Stage 4 — Parsing

The original runtime uses JavaCC. The JavaScript port instead implements a handwritten lexer together with a recursive-descent parser that constructs expression trees directly, eliminating the need for a separate AST pass.

Import resolution became pluggable through callback-based resolvers. Qualified function calls required several careful iterations before matching Java exactly. By this point, something interesting had happened: instead of designing new software, the work increasingly resembled archaeology. Every subtle behavior uncovered in the Java implementation became another artifact deserving preservation rather than replacement.

## Stage 5 — Verification

The final stage was not implementation but verification.

Rather than inventing a new test suite, the JavaScript runtime inherited Schibsted’s existing one: query tests, parser tests, function tests, module tests, declaration tests and error cases. The suite became the definition of “done,” not an afterthought.

Along the way it uncovered several genuine implementation bugs. applyVariables() originally accepted only Map; cross-type numeric equality differed subtly from Jackson's behavior; expected numeric literals had to be parsed using the JSLT parser rather than JSON because JSON.parse erases distinctions such as 4.0 versus 4. These are exactly the sorts of discrepancies that would have quietly reached production without upstream verification.

## Elapsed: 1 day

Java: 76 files, ~7400 LOC -> JavaScript: 74 files, ~4650 LOC

The JavaScript runtime has roughly two third of the original line count. That does not imply a simpler engine; Java simply carries considerably more structural ceremony. Parser complexity, evaluation logic and observable behavior remain effectively the same.

Most importantly, at the end of that day:

```
710 tests
710 passing
0 failures
```

That number means considerably more to me than the line count.

## What differs from Java

All 627 upstream conformance tests pass today.

- Java compliance mode (off by default) makes reading and printing JSON match Java: `1.0` stays `1.0`, big integers keep their digits, key order is kept. Turn it on when JSON text must come out exactly as the Java engine writes it.
- `group-by` returns groups in the order their keys first appear; Java orders them by hash.
- `parse-time` / `format-time` use `Intl`; timezone abbreviations are patched where ICU returns GMT+1 instead of CET.
- Java's `FunctionWrapper` (reflection over static methods) was deliberately not ported: in JavaScript a `{ getName, getMinArguments, getMaxArguments, call }` object *is* the function.
- `ClasspathResourceResolver` / `FileSystemResourceResolver`: use the `resolver` callback instead (works in browser and Node).

## Lessons learned

Two aspects of the project surprised me almost equally.

The first was JavaScript itself. It is not remotely my language of choice, yet porting Java to JavaScript turned out to be substantially more straightforward than I had expected. Had the target been Python, despite liking Python considerably more, I suspect the task would actually have been harder.

The second surprise was Claude’s abilities.

I deliberately worked slowly. One planning session, 5 implementation sessions, with pauses between to review code.

It was not coding in the traditional sense, where one gradually discovers an implementation through trial, error, experience and intuition. And not even like pair programming with a 10x developer. Felt more like having 100x amplifier of code writing ability. Claude was not replacing engineering judgment; it was dramatically increasing the amount of implementation that could be produced and validated between engineering decisions.

Proper term might be ***test-driven code generation***: given a mature implementation, a comprehensive behavioral specification encoded in several hundred conformance tests, and enough discipline to review rather than merely accept generated changes, Claude spent remarkably little effort inventing code and almost all of its effort satisfying behavioral contracts that already existed, all on its own. The engineering challenge therefore shifted away from implementation and toward understanding behavioral contracts, recovering architectural intent and ensuring that neither was accidentally lost during translation.

More than anything else, this project deepened my appreciation for Schibsted’s original implementation. A clean architecture certainly helped, but the real hero was the test suite. Without it, behavioral parity would have been little more than optimism. With it, every subtle edge case became executable documentation, and every compatibility claim became something that could be measured rather than asserted.

Whether this means source code is slowly becoming disposable, or simply that tokens have become temporarily abundant, I honestly do not know. What I do suspect is that our profession is quietly moving toward a world in which implementations become increasingly transient, while specifications, architecture and tests become the durable artifacts that outlive them. If that prediction proves correct, this project may ultimately have been less about porting JSLT to JavaScript than about catching an early glimpse of a rather different way of building software.
