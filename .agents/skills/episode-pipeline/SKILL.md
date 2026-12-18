---
name: episode-pipeline
description: Take an episode from idea to a ready release manifest — script, prompts, asset records, rights data. Use when drafting or producing a new short-form episode.
---
# Episode pipeline
1. Characters: reuse `vault/Characters/` notes; never redefine a character in a script — link it.
2. Episode note from `vault/Episodes/_Template.md` (id like `EP012`, status `idea→scripted→generated→edited→ready→published`).
3. Script from `vault/Scripts/_Template.md`; keep hook in the first 2 seconds, length target ≤ 60 s.
4. Prompts from `vault/Prompts/_Template.md`; store the exact prompt, model, seed and cost per generation. Paid generation needs the user's explicit go-ahead.
5. Assets: one note per final asset in `vault/Assets/` with license, source, `ai_generated`, hash. Media stays out of git.
6. Release manifest: copy `vault/Publishing/releases/EXAMPLE-yt-short.json`; declare every asset (rights data), `audience.made_for_kids`, `ai_disclosure.synthetic` explicitly.
7. Hand off to `publish-short`.
