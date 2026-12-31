# Read these questions without outside context

For each question, identify exact spans that describe the episode being requested, spans that the question excludes, and spans that describe another episode. Use zero-based Unicode character offsets, with the end exclusive, measured within each question (not the number prefix). If multiple readings are plausible, return each. If you cannot identify a requested episode, return an empty list. Do not search, use tools, guess a destination, or invent missing facts.

Return only JSON: an array with one element per question in the given order. Each element is an array of readings; each reading has exactly the keys `episode_spans`, `negated_spans`, `other_episode_spans`. Each span is `[start, end]`. Use `[]` when a role has no spans.

1. Can you pull up the five-night job that used a temporary footbridge?
2. Which three-day project was it, the one done in the upstairs studio?
3. I'm looking for the five-night job; the temporary footbridge was part of a different one.
4. Do you remember the three-day project that took place in the basement workshop?
5. What was the job where we used a temporary footbridge and were done after five nights?
6. Can you find that thing that took three days?
7. The five-night job, but not the one where we crossed on a temporary footbridge.
8. The upstairs studio project is already sorted. I need the other one that lasted three days.
9. Can you bring back the five-night job where we used a service tunnel?
10. What did we finish in three days in that studio on the upper floor?
11. What was that thing we spent five nights on?
12. I mean the project that lasted three days, not the one done in the upstairs studio.
