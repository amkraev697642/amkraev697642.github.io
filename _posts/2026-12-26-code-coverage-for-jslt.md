---
layout: post
tags: [testing, java, json, javascript]
topic: jslt
title: "Code coverage for JSLT"
---

![A detective examines coverage with a magnifying glass, beside a dog that sleeps and one that watches](https://kraev.net/assets/coverage-holmes.png)

> "Program testing can be used to show the presence of bugs, but never to show their absence!" (Dijkstra)

He was right, and coverage does not overturn him. It answers a humbler question: which parts of the program did my tests never visit? For a mapping written in [JSLT](https://github.com/schibsted/jslt), that question had no convenient answer.

Here is a small order transform.

```
let total = sum([for (.items) .price * .qty])
{
  "id": .orderId,
  "total": $total,
  "shipping": if ($total > 100) "free" else "standard",
  "coupon": if (.coupon) uppercase(.coupon) else "none"
}
```

Feed it two orders, worth 120 and 210, and compare the output with what you expected. Everything matches, the tests are green, and yours truly would happily go for coffee.

Now ask where those two orders have been.

```js
import { readFileSync } from "node:fs";
import { compile, readTree, Coverage } from "jslt-js";

const coverage = new Coverage();
const expr = compile(readFileSync("order.jslt", "utf8"), "order.jslt",
                     { coverageListener: coverage });

expr.applyInput(readTree('{"orderId":1,"items":[{"price":60,"qty":2}]}'));
expr.applyInput(readTree('{"orderId":2,"items":[{"price":70,"qty":3}]}'));

console.log(coverage.report());
```

```
order.jslt: positions 13/16 (81%), branches 2/4 (50%)
  5:19 if=false
  5:45 LiteralExpression
  6:17 if=true
  6:26 FunctionExpression
  6:36 DotExpression
```

Half of the outcomes were never produced. No order fell short of the free-shipping cut-off, so "standard" shipping was never emitted (and the whole tree of business logic elsewhere to calculate shipping did not get to see the light of the day), and no order carried a coupon. `uppercase` has not run once. It could be misspelled in spirit, applied to the wrong field, and these tests would stay as green as before.

Sherlock Holmes solved a case by noticing that a dog did nothing in the night-time. A coverage report is a list of such dogs.

Add a third order, a small one with a coupon:

```js
expr.applyInput(readTree('{"orderId":3,"items":[{"price":5,"qty":1}],"coupon":"spring"}'));
```

```
order.jslt: positions 16/16 (100%), branches 4/4 (100%)
```

One hundred percent. This says that every part ran, and says nothing about whether it ran correctly; that remains the business of your assertions, and of Dijkstra.

## What is measured

A *position* is an expression at a place in the source. A *branch* is one of the two outcomes of a condition: the test of an `if`, the filter of a `for`, the left side of `and` or `or`. Imported modules are measured too, which matters once a mapping outgrows one file.

For a quick look, `report()` prints the text above. For numbers in a build there are `getPositionCoverage()`, `getBranchCoverage()` and `getUncovered()`.

Line and column numbers are fine for a machine and tiresome for a person. The repository has a script that colours the source itself:

```sh
node examples/coverage-open.mjs order.jslt input.json
```

Green ran, red never ran, and yellow is a condition that only ever went one way. What I enjoy most is that the report is written in JSLT: `coverage.toJson()` produces a dump, and a JSLT program turns the dump into HTML. A language reporting on itself has a pleasant circularity to it. The same dump can be painted inside [jslt-editor](https://github.com/amkraev697642/jslt-editor) with `editor.setCoverage(...)`.

## How it works, briefly

The parser wraps each expression in a small node that records a visit and then does what the expression did before. A unique key is generated for each point when the program is compiled, so recording a hit is cheap. Without a listener nothing is wrapped, so production performance is not affected.

The library defines only the hook and the data. Anything with `declare` and `hit` can listen, so you are free to count something else entirely.

## What it costs

### A real workload, in Java

I measured the Java implementation on four specs and two helper modules, about a thousand lines, run over 445,403 real JSON documents (13.5 GB) on an Apple M5 with Java 21. With coverage on, evaluating the specs takes 1.21 times as long. Over the whole run that is about 6%, because reading and parsing the input dominate. Rendering the HTML pages afterwards takes 0.3 seconds.

![Where the time goes, on four threads and on one: reading, parsing, running the specs, and coverage overhead](https://kraev.net/assets/coverage-time-breakdown.png)

### Java and JavaScript, side by side

For a comparison anyone can repeat, I ran one small mapping (the order transform above, with a list of order lines added) over 10,000 generated orders, 4.1 MB, on the same machine, with Java 25 and Node 26, both with default settings.

![Evaluation time with coverage off and on, in Java and in JavaScript](https://kraev.net/assets/coverage-java-js.png)

| | Coverage off | Coverage on | Ratio |
|---|---|---|---|
| Java | 8.4 ms | 9.8 ms | 1.16 |
| JavaScript | 11.8 ms | 14.1 ms | 1.19 |

These figures describe one small mapping on one machine, so read them as the price of coverage rather than a contest between runtimes.

Coverage is in [jslt-js](https://www.npmjs.com/package/jslt-js), from version 0.5.0: `npm install jslt-js`. For the Java library it is a [pull request](https://github.com/schibsted/jslt/pull/402), open at the time of writing, which should fix an [issue](https://github.com/schibsted/jslt/issues/151) raised ~~way back~~ ~~when~~ in the olden times, when it would have taken days to implement by hand. Both implementations produce the same dump, so one viewer serves both.

JSLT is not a popular language, and I admit to a weakness for unpopular things that are useful. Mapping code is where much of an enterprise's business logic quietly lives, and it is rarely fully covered by tests. As more of it gets written by machines, I suspect the question that matters shifts from "who wrote this?" to "did he ~~even lift~~ ever run this?"

Debugging may be next.
