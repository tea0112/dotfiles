---
name: explain
description: Re-explain something in detail, plain everyday language, with concrete real examples from the project. Use when the user says they don't understand or asks to explain again ("chưa hiểu", "giải thích lại", "lấy ví dụ", "explain again"), or when /explain is invoked.
---

# Explain

Re-explain the target so a non-expert colleague fully gets it.

## Language

- Look at the user's most recent messages in this session. Write the ENTIRE answer in that language. Vietnamese user → Vietnamese answer, never English.
- Keep the original technical term in parentheses when the translation alone would be ambiguous: "hàng đợi (queue)".
- Never mix languages mid-sentence.

## Target

- With an explicit target (file, function, concept, diff): explain exactly that.
- With no target: the target is what you did in your previous turn — code you wrote, decision you made. Re-read your previous answer and the touched files before explaining.

## Structure (in this order)

1. **What is happening** — one short paragraph, everyday words, no jargon.
2. **A concrete example** — a real situation using real names and data from this project (actual file paths, actual table/field names, actual user actions). No invented `foo/bar` examples.
3. **Back to the code** — now show the code or diff and point at exactly which lines do which part of the story.
4. **Why this way** — why this approach; which alternative was skipped and why, in one or two sentences.

## Don't

- Don't repeat sentences from the previous answer verbatim; rebuild the explanation from scratch.
- Don't add risks, recommendations, or next steps. Only explanation.
- Don't use jargon without translating it in the same sentence.
