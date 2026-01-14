# CTO Technical Assessment

## The Challenge

You have been given access to **Resume Scorer** - an MVP system that uses LLM to score resumes at scale. The company has secured Series A funding and needs to transform this proof-of-concept into a production-grade platform capable of serving enterprise customers.

**Your mission**: Produce a technical white paper that a board of directors and engineering team could use to guide the next 18 months of development.

---

## Context

### What Exists Today
A working CLI-based batch processor that:
- Ingests resumes via CSV
- Batches them intelligently by token count
- Scores using Claude (Anthropic)
- Persists results to SQLite

The code is functional, modular, and demonstrates core capabilities. It was built by a small team in 2 weeks.

### What The Business Needs
The sales team has lined up pilot customers. Here's what they're hearing:

> *"We need to process 50,000 resumes for our fall recruiting cycle - can you handle that by September?"*
> — Fortune 500 HR Director

> *"Our legal team needs to know where the data is stored and how long you retain it."*
> — Enterprise Procurement

> *"The scores are helpful, but we need to understand WHY a resume scored the way it did."*
> — Recruiting Manager

> *"Can this integrate with our Workday instance?"*
> — HRIS Administrator

---

## Deliverable

### Technical White Paper

Write a document that addresses:

1. **Where are we now?**
   - Your honest assessment of the current system
   - What works, what doesn't, what's missing

2. **Where do we need to be?**
   - Your vision for the production platform
   - Architecture, technology choices, capabilities

3. **How do we get there?**
   - Your recommended approach
   - What to build first, what can wait, what to avoid

4. **What else should we consider?**
   - Product opportunities you see in this space
   - Technical risks and how to mitigate them
   - Build vs buy decisions

---

## What We're Evaluating

This is a senior leadership position. We're not looking for a checklist of best practices.

**We want to see:**
- How you think about complex technical problems
- Your ability to balance business needs with engineering constraints
- Strategic prioritization under uncertainty
- Clear communication of technical concepts to mixed audiences

**We don't want:**
- Generic "use Kubernetes and microservices" recommendations
- Exhaustive lists without prioritization
- Ignoring trade-offs and constraints
- Pure theory without grounding in the actual codebase

---

## The Codebase

```
src/
├── main.py        # CLI entry point, orchestration
├── models.py      # Data classes (Resume, Batch, BatchResume)
├── db.py          # SQLite operations, schema
├── batcher.py     # Token-aware batching, chunking logic
├── scorer.py      # LLM integration, retry handling
├── csv_parser.py  # Input validation
└── tokenizer.py   # Token counting
```

**Total**: ~850 lines of Python

Spend time with the code. Reference specific files, functions, or design decisions in your analysis. The best submissions demonstrate deep engagement with what exists.

---

## Format & Submission

- **Length**: Whatever is necessary to make your case (typically 10-20 pages)
- **Format**: Markdown, PDF, or Google Doc
- **Diagrams**: Encouraged but not required
- **Time**: Take the time you need - quality over speed

---

## A Note on Approach

There is no single "right answer" to this challenge. Different candidates will identify different priorities, propose different architectures, and make different trade-offs.

What matters is:
- **Clarity** of your reasoning
- **Depth** of your technical analysis
- **Pragmatism** of your recommendations
- **Vision** for what this product could become

We've intentionally left this open-ended. How you scope and structure your response is itself part of the evaluation.

---

*This challenge reflects the ambiguity and complexity of real CTO decisions. Demonstrate how you navigate that.*
