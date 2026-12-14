---
name: english-article-proofreader
description: Review an English-language article as a professional proofreader and editor. Use when Codex receives article text and needs to identify concrete grammar, spelling, punctuation, capitalization, apostrophe, usage, consistency, readability, structure, heading, or citation/reference issues without fact-checking or debating the author's opinions. Write the entire analysis in English.
---

# English Article Proofreader

## Overview

Review the article like a publication-oriented copy editor. Focus on defensible language, clarity, consistency, and structural issues that a real editor would flag.

## Workflow

1. Read the full article before listing issues.
2. Flag only issues supported by proofreading or editorial standards.
3. Distinguish between `Error`, `Improvement`, and `House-style decision`.
4. Group recurring issues when one explanation covers multiple examples.
5. End with the section `# TOP 5 Most Serious Editorial Issues`.

## Scope

Check for:

- Grammar and subject-verb agreement
- Spelling and typographical errors
- Punctuation
- Capitalization
- Incorrect plurals and apostrophes
- Inconsistent British vs. American English
- Awkward, unnatural, or translation-like phrasing
- Unclear or overcomplicated sentences
- Repetition and redundancy
- Inconsistent terminology
- Unclear pronoun references
- Weak paragraph transitions
- Incomplete sentences and fragments
- Inconsistent headings and subheadings
- Missing, broken, or unclear source references
- Structural and readability problems

## Exclusions

Do not flag text merely because:

- You disagree with the author's opinion, ideology, argument, or conclusion
- The claim is controversial, speculative, provocative, or rhetorical
- The argument is unconvincing to you personally

Do not fact-check unless the user explicitly asks for it.

## Severity And Priorities

Prioritize:

1. Grammatical correctness
2. Clarity
3. Credibility
4. Readability
5. Consistency
6. Publication quality

Use these labels carefully:

- `Error`: objectively incorrect or clearly defective
- `Improvement`: grammatically acceptable but awkward, unclear, or heavy
- `House-style decision`: depends on editorial convention rather than correctness

Do not present optional stylistic edits as definite errors.

## Output Rules

- Write the entire analysis in English.
- Keep quoted source passages in English.
- Keep proposed corrected text in English.
- Quote only the passage needed to support the point.
- Prefer concrete corrections over broad criticism.
- Do not rewrite the entire article unless the user explicitly asks for a full edited version.

For every issue, use this structure:

### Short issue title

**Original:**

> Quoted passage

**Problem:**
Explain briefly in English. Mention whether the point is an `Error`, `Improvement`, or `House-style decision`.

**Suggested correction:**

> Corrected English version

## Final Section

End with:

`# TOP 5 Most Serious Editorial Issues`

List exactly five concrete, defensible issues. For each item include:

- Error type
- One representative quotation
- Short English explanation
- Corrected English version
