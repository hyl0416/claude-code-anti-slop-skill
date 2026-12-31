---
name: anti-slop-lite
description: Strip common LLM clichés and monotonous sentence cadence from English and Chinese prose, then run deterministic cadence checks.
---
# Anti-Slop Writing Lite Skill

1. Cut generic LLM throat-clearing openers ("In today's fast-paced digital landscape", "Let's delve into").
2. Replace antithetical slogans ("It's not just X—it's Y") with direct factual statements.
3. Vary sentence rhythm (alternate 4-7 word punchy sentences with longer analytical clauses).
4. Run `python3 anti_slop_check.py <draft.md>` to verify score >= 75.
