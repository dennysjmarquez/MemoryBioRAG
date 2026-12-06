"""Conservative QA-only gate for document follow-up citations, not NLI."""
import re

# Each rule pairs a question intent with an assertion about that relation.
# Document identity is checked by the caller; neither gold nor answer labels
# are consulted. Unknown and ambiguous intents fail closed.
RULES = (
    ('configuration', r'\b(?:profile|configuration|settings?|defaults?)\b',
     r'\b(?:argument|parameter|setting|option)\b[^.!?;]{0,120}\b(?:is|accepts|defaults to)\b[^.!?;]{0,90}\d'),
    ('cleanup', r'\b(?:clean(?:up|ing|ed)?|disposal|delet\w*|remov\w*)\b',
     r'\b(?:is|are|will be|must be|automatically)\s+(?:automatically\s+)?(?:deleted|removed|cleaned|discarded)\b'),
    ('retention', r'\b(?:retention|retain\w*|keep\w*)\b',
     r'\b(?:retain\w*|kept|stored)\b[^.!?;]{0,55}\b(?:for|up to)\s+\d+\s+(?:hours?|days?|weeks?|months?|years?)\b'),
    ('destination', r'\b(?:where|destination|which (?:folder|directory|location))\b',
     r'\b(?:written|saved|exported|sent|stored)\s+(?:to|in|under)\s+[`\w/]'),
    ('capacity', r'\b(?:capacity|how many|maximum number)\b',
     r'\b(?:holds?|supports?|maximum(?: of)?|at most|up to)\s+\d+\s+\w+'),
)


def relevant_fragment(question, body):
    """Return a quoted sentence or abstain, rejecting indication-only prose."""
    rules = [assertion for _, intent, assertion in RULES if re.search(intent, question, re.I)]
    if len(rules) != 1:
        return None
    matches = []
    for sentence in re.split(r'(?<=[.!?])\s+|\n+', body.strip()):
        if ('?' in sentence or re.search(
                r'\b(?:not|never|unless|might|may|examples?|hypothetical|unknown|proposed|whether)\b',
                sentence, re.I)):
            continue
        if re.search(rules[0], sentence, re.I):
            matches.append(sentence)
    return matches[0] if len(matches) == 1 else None
