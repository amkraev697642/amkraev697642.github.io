---
layout: post
tags: [json, etl, java, javascript]
topic: jslt
title: "ETL on the cheap: JSLT, jq, DataWeave, JSONata and JOLT"
---

JSON won the wire format war. Enterprise integration is still alive and well, it's just that XML and XSLT slowly but surely became irrelevant.
We still spend an alarming amount of time translating one data model into another. REST API A produces one schema, downstream service B expects another, analytics pipeline wants a third one. The problem hasn't changed in twenty years. Only the wire format has.
Back in XML days we had XSLT. Love it or hate its syntax, which XML didn't help with - I was firmly in the latter camp, it solved one problem remarkably well: declarative transformation. You described what the output should look like instead of writing hundreds of lines of traversal code. 
JSON became the universal interchange format, but surprisingly, nothing quite replaced XSLT. Instead, we collectively settled for writing mapping code. In Java it usually looks something like this:

```java
Order out = new Order();
out.setId(in.getOrderId());
if (in.getCustomer() != null) {
    Customer customer = new Customer();
    customer.setName(
        in.getCustomer().getFirstName() + " " +
        in.getCustomer().getLastName()
    );
    customer.setEmail(in.getCustomer().getEmail());
    out.setCustomer(customer);
}
...
```

Or perhaps slightly prettier JavaScript:

```js
return {
    id: input.orderId,
    customer: {
        name: `${input.customer.firstName} ${input.customer.lastName}`,
        email: input.customer.email
    },
    ...
}
```

It works. It also gets old remarkably quickly. Every new integration means another pile of nested property access, null checks, loops and helper methods. Kotlin is noticeably nicer for this kind of code, with null safety and data classes, and Spring supports it officially, but you still write the mapping by hand. Swift and Dart are elegant too, but do not run on the JVM. Handwriting or reviewing these mappings is tedious because the business intent is buried under plumbing. It's even boring to auto-generate them. There had to be something better.

## Enter JSLT

After what can only be described as a quick Google search, I stumbled onto Schibsted's JSLT. Think XSLT, except for JSON. Or perhaps DataWeave, if you're lucky enough to have used MuleSoft's DataWeave transform language, which is format-agnostic, and unlucky enough to have seen MuleSoft's licensing costs.
JSLT is a declarative JSON transformation language. Instead of writing code that walks an object graph, you simply describe the JSON you want. Consider a fairly typical integration task, an e-commerce platform sends us this payload:

```json
{
  "orderId": "SO-12345",
  "customer": {
    "firstName": "John",
    "lastName": "Smith",
    "email": "john@example.com"
  },
  "currency": "USD",
  "items": [
    {
      "sku": "KB-001",
      "qty": 2,
      "price": 49.95
    },
    {
      "sku": "MS-002",
      "qty": 1,
      "price": 29.99
    }
  ]
}
```

Our internal system expects something different:

```json
{
  "id": "SO-12345",
  "customer": {
    "name": "John Smith",
    "email": "john@example.com"
  },
  "lines": [
    {
      "sku": "KB-001",
      "quantity": 2,
      "subtotal": 99.90
    },
    {
      "sku": "MS-002",
      "quantity": 1,
      "subtotal": 29.99
    }
  ],
  "total": 129.89,
  "currency": "USD"
}
```

The JSLT transform is surprisingly compact:

```jsonnet
let lines =
  [for (.items)
    {
      "sku": .sku,
      "quantity": .qty,
      "subtotal": .qty * .price
    }
  ]

{
  "id": .orderId,
  "customer": {
    "name": .customer.firstName + " " + .customer.lastName,
    "email": .customer.email
  },
  "lines": $lines,
  "total": round(sum([for ($lines) .subtotal]) * 100) / 100,
  "currency": .currency
}
```

No object construction. No DTO boilerplate. No traversal logic. Just a description of the output document.
The language itself is intentionally small but complete. It includes object and array construction, if, let, for, user-defined functions, imports and extension functions, enough to build real ETL pipelines without becoming another general-purpose programming language pretending not to be one.

## The same transform in jq, DataWeave, JSONata and JOLT

In jq:

```js
[.items[] | {sku, quantity: .qty, subtotal: (.qty * .price)}] as $lines
| {
    id: .orderId,
    customer: {
      name: "\(.customer.firstName) \(.customer.lastName)",
      email: .customer.email
    },
    lines: $lines,
    total: (([$lines[].subtotal] | add // 0) * 100 | round / 100),
    currency
  }

```

In DataWeave:

```scala
%dw 2.0
output application/json

var orderLines = payload.items map (item) -> {
  sku: item.sku,
  quantity: item.qty,
  subtotal: item.qty * item.price
}
---
{
  id: payload.orderId,
  customer: {
    name: payload.customer.firstName ++ " " ++ payload.customer.lastName,
    email: payload.customer.email
  },
  lines: orderLines,
  total: sum(orderLines.subtotal),
  currency: payload.currency
}

```

In JSONata:

```js
{
  "id": orderId,
  "customer": {
    "name": customer.firstName & " " & customer.lastName,
    "email": customer.email
  },
  "lines": [items.{"sku": sku, "quantity": qty, "subtotal": qty * price}],
  "total": $round($sum(items.(qty * price)), 2),
  "currency": currency
}
```

In JOLT, where the transform is itself a JSON spec:

```json
[
  {
    "operation": "shift",
    "spec": {
      "orderId": "id",
      "customer": {
        "firstName": "customer.first",
        "lastName": "customer.last",
        "email": "customer.email"
      },
      "items": {
        "*": {
          "sku": "lines[&1].sku",
          "qty": "lines[&1].quantity",
          "price": "lines[&1].price"
        }
      },
      "currency": "currency"
    }
  },
  {
    "operation": "modify-overwrite-beta",
    "spec": { "customer": { "name": "=concat(@(1,first),' ',@(1,last))" } }
  },
  {
    "operation": "remove",
    "spec": { "customer": { "first": "", "last": "" } }
  }
]
```

The JOLT spec stops short of the target: its lines carry `price` instead of `subtotal`, and there is no `total`. JOLT's built-in functions can add, subtract and divide, but not multiply, so that part takes a custom function in Java.

For a job of this size jq, DataWeave, JSONata and JSLT are close relatives. jq is the tersest and reads like a pipeline. DataWeave reads like a small functional program, and changing its `output` line is how you ask for another format. JSONata is an expression language built around paths, at home in JavaScript. JSLT looks most like the document it produces. JOLT is the odd one out: good at moving fields around, much less at computing them.

## Why not jq?

Someone always asks. jq is fantastic. I use it regularly. But jq primarily grew up as a query language. JSLT feels like it grew up as a transformation language.
Once transforms become hundreds of lines long, with reusable modules and shared functions, JSLT starts feeling much closer to XSLT or DataWeave than to jq.
Different tools.
Different goals.

## DataWeave and templates

- Template engines — often proprietary, string-oriented, not JSON-native; easy to produce invalid JSON or lose type fidelity.
- MuleSoft with DataWeave — ETL transform language, the only paid option I witnessed. Good but costly. Migration from this middleware was one of the reasons JSLT appeared in my field of vision.

## What JSLT does not do yet

DataWeave is format-agnostic: XML, CSV and JSON are inputs and outputs of the same script. JSLT is JSON in, JSON out. The [playground](https://kraev.net/jslt-playground/) already converts XML at the edges, and reading and writing more formats is what I plan to work on next.

If your project spends a significant amount of time translating JSON into… slightly different JSON, JSLT is well worth a look. Bringing that same engine to JavaScript simply means those transforms are no longer confined to the JVM.
