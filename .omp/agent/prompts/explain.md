---
description: Explain again in detail, plain language, with real examples
---

Follow the `explain` skill.

Target: {% if args %}{{ args | join(" ") }}{% else %}the thing you just did in your previous turn — the code you wrote or the decision you made. Re-read your own previous answer and the files you touched before explaining.{% endif %}
