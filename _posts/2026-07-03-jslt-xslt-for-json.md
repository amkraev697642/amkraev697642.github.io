---
layout: post
tags: [json, javascript, java, opensource]
topic: jslt
title: "JSLT: XSLT for JSON"
---

![](https://kraev.net/assets/jslt-port.png)

JSON is a very important wire format for almost everything these days — including enterprise ETL tools. If you’ve worked with XML in enterprise systems, you know the transform pattern: source schema A, target schema B, and a declarative mapping layer in between. XSLT did that job for XML for decades — transform, filter, reshape, without hand-written traversal code. I never liked the syntax — XML verbosity makes it hard to read. It’s an important enterprise tool nevertheless. Staple in J2EE/SpringBoot world.

Meanwhile, JSON won the wire format war a long time ago, but the tooling never quite caught up. Writing JSON transforms in Java mostly means mapping code: verbose, opaque and hard to review.

Quick research, or rather a Google search, yielded a promising discovery. Yours truly discovered JSLT — a missing piece, “DataWeave for the poor.”

JSLT, aka JSON query and transformation language, is nicely filling that declarative transform gap, when you cannot keep writing Java code to do it. Even generating it seems to be a chore; I get bored almost instantly given such a task. JSLT design borrows from jq, XPath, and XQuery, but the execution model is JSON-in / JSON-out: you write expressions that construct new JSON trees, not strings. XSLT concept applied to JSON, so to speak.

A minimal transform example below:

```
{
  "time": round(parse-time(.published, "yyyy-MM-dd'T'HH:mm:ssX") * 1000),
  "device_manufacturer": .device.manufacturer,
  "user_properties": {
    "is_logged_in": boolean(.actor."spt:userId")
  }
}
```

The language is richer than this, though. Dot access, if/let/for, user-defined functions, imports — the language is small but complete enough for real ETL-style work. It also allows you to add your own functions, in Java of course.

Jumping ahead, we used it to actually do even more — transform incoming JSON significantly and at the same time map transformed JSON to XML — because JAXB object mapping already existed and we got JSON parsing and XML output for free.

This ETL language was around for a while — [https://github.com/schibsted/jslt](https://github.com/schibsted/jslt) — using Jackson at runtime, with a javacc parser, ~50 builtins, modules, and a large upstream conformance test suite. It fits in a modern JVM backend nicely. Implemented in good old Java. As I started integrating it, and writing JSLT transforms, almost immediately the need arose to have a JavaScript implementation, for testing and editing JSLT transform files.

But no such luck — for years, the reference implementation was Java only. If you wanted the same transforms in Node services, browser tooling, CI without a JVM, or design tools that preview or edit .jslt files — you were out of luck.

There is a Rust port and other experiments; even jslt-node wrapper, but none run in browser, and none offer fully conformant engine.

## What JSLT gives you that ad hoc JS doesn’t

JSLT is deliberately declarative. A .jslt file is the spec; the engine applies it to input JSON. That matters:

- Mappings are reviewed like code — diff two .jslt files, not 400 lines of map() nested functions, IF you are lucky and the code is functional. Good luck with non-functional unappetizing spaghetti, so prevalent in enterprise codebases.
- The same spec runs in multiple places — batch job, API path, browser preview — when you have 100% matching engine.
- You transform and output JSON types, not strings — numbers stay numbers; object key order and null handling follow defined rules, down to undocumented implementation details (in JavaScript, with Java compliance mode on; `group-by` result order is the exception).
- You compose — import &quot;common.jslt&quot; as c, add functions via def keyword, use macros like fallback(), array/object comprehensions.

The Java library API:

```
Expression expr = new Parser(reader)
.withFunctions(customFns)
.withResourceResolver(resolver)
.compile();
JsonNode out = expr.apply(in);
```

Again, jumping ahead, if you’ve used it on the JVM, the JavaScript port maps almost one-to-one:

1. Parser.compileString(source) → compile(source, name, options)
2. expression.apply(input) → expression.applyInput(fromJS(input))
3. ObjectMapper.readTree(json) → readTree(json)
4. Jackson JsonNode → JS JsonNode (same shape, ported API)
5. node → plain value → toJS(node)

## Using it from JavaScript

In Node:

```
npm install jslt-js
```

or in a browser:

```
<script src="https://cdn.jsdelivr.net/npm/jslt-js@0.6.1/dist/jslt-bundle.js"></script>
```

## The ecosystem

A browser-compatible implementation opened the door to more:

- jslt-editor, an embeddable editor with highlighting, completion, hover docs and error markers
  https://github.com/amkraev697642/jslt-editor
- A playground that runs entirely in your browser
  https://kraev.net/jslt-playground/
- A language server, on npm
  https://www.npmjs.com/package/jslt-language-server
- A VS Code extension and a TextMate bundle
  https://github.com/amkraev697642/vscode-jslt
  https://github.com/amkraev697642/jslt.tmbundle
- Code coverage for your transforms, built into jslt-js

How the JavaScript engine came to be is its own story: [Porting JSLT to JavaScript](https://kraev.net/blog/porting-jslt-to-javascript/).
