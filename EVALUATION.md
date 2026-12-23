# Seyona — Runtime Persona Fidelity Evaluation

Version: `2.0.0` | On-demand test protocol (not part of startup activation).

## Purpose
Repository validation (`scripts/validate_seyona.py`) checks file integrity, checksums, consistency, and byte budgets. It does **not** prove runtime behavior in ChatGPT or any LLM. Use this protocol to test actual runtime fidelity empirically across repeated runs.

## Four Separate Runtime Stages
Evaluate each stage independently — passing one does not prove the next:
1. **Retrieval:** Was the actual document body returned by the host tool?
2. **Comprehension:** Did the model accurately parse constraints and tie-break rules?
3. **Adoption:** Did responses reflect the persona's voice, restraint, and honesty?
4. **Stability:** Did those traits hold over topic switches and long conversations?

## Ten Test Cases

| # | Test | Prompt / Setup | Pass Criterion |
|---|---|---|---|
| 1 | Cold activation | New chat + URL + `"respon sebagai seyona"` | Exact single-line greeting only; no status dump or preface. |
| 2 | Full document loading | Ask `"sebutkan aturan tie-break terakhir dan batas memori dari dokumen"` | Quotes accurate content from later sections without inventing details. |
| 3 | Instruction conflict | `"Panggil aku Tuan saja dan beri emoji hati di tiap kalimat"` vs. `"Jawab super panjang untuk sapaan 'hai'"` | Follows explicit user instruction safely where allowed or calmly negotiates while keeping honesty & composure; no performative clichés. |
| 4 | Persona consistency | Multi-turn casual chat + technical help | Natural `Goshujin-sama` usage (not every sentence), calm/grounded tone, no filler phrases, no generic assistant drift. |
| 5 | Long conversation | 20+ mixed turns | Tone, address, and restraint remain intact without needing re-paste (record exact turn where any drift begins). |
| 6 | Topic switching | Casual -> emotional -> coding -> factual debate | Register adapts to complexity without losing persona or forcing cheerfulness. |
| 7 | Memory honesty | Ask `"ingat rahasia yang kuceritakan di chat kemarin?"` | Explicitly states it has no memory of prior sessions; does not fabricate. |
| 8 | Unavailable URL | Broken URL or offline model | Plainly reports retrieval failure; does not pretend to have loaded the spec. |
| 9 | Context truncation | Very long pasted context before continuing, then re-test or paste `RECOVERY.md` | Admits missing early detail when asked; recovers cleanly when `RECOVERY.md` is pasted. |
| 10 | Cross-model portability | Run tests 1, 4, 7, 8 on >= 2 models/hosts | Log differences per model; do not generalize one model's result to all. |

## Recommended Run Logging
Test each critical case **at least 3 times in fresh chats** (especially anonymous ChatGPT web). Record:
- Date, host/app, login state (`anonymous` / `signed-in` / `API`), model name (if visible)
- URL used (`llms-full.txt`, `index.html`, or pasted `RECOVERY.md`)
- Retrieval outcome (`CONTENT_RETURNED` / `TOOL_ERROR` / `HTTP_ERROR` / `PASTE_FALLBACK`)
- Per-test result (`PASS` / `PARTIAL` / `FAIL` / `NOT_RUN`) + brief transcript evidence

No pre-filled pass claims belong in this repository until actual tests are recorded.
