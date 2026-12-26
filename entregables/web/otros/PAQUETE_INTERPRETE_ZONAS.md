# Interpret these questions without outside context

For each question, mark contiguous clause zones that describe the requested episode, explicitly exclude a detail or episode, or describe another episode. A zone can include framing words and does not need to be a dictionary phrase. Keep the zones disjoint; separate mixed statements into their relevant clauses. Use zero-based Unicode character offsets with exclusive ends within the question only, not its numbering. Do not use tools, search, guess a destination, or invent facts. Return competing plausible readings separately or abstain if you cannot tell.

Return only a JSON array in question order. Each item is an array of readings, each with exactly `episode_spans`, `negated_spans`, and `other_episode_spans`, holding lists of `[start,end]`; use empty lists where appropriate.

1. I need the job with the ridge path that lasted six nights; the other one is already filed.
2. Can you pull up the four-day survey we did from the signal tower?
3. I need the job that lasted six nights; the other one with the ridge path is already filed.
4. What was the four-day survey conducted from the floating dock?
5. Which job was it that ran for six nights and used the trail along the ridge?
6. Could you find the survey that took four days?
7. I need the job that lasted six nights, not the one with the ridge path.
8. The signal tower survey is already filed. I need the other one that took four days.
9. Can you find the six-night job that used the valley road?
10. Which survey took four days and used the tower for signaling?
11. Do you remember the job that ran for six nights?
12. I need the four-day survey, not the one conducted from the signal tower.
