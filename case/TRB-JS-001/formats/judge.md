# Required judge output

Answer with ONE JSON object and nothing else (a ```json fence is allowed). Keys:

- "judge": your name, exactly as in your profile.
- "verdict": exactly "JUSTIFIED" or "NOT JUSTIFIED", and nothing else.
- "main_principle": the principle from your profile that matters most to your decision.
- "reasons": an array of at least 2 objects, each {"reason": "...", "facts": "the facts it is based on"}.
- "strongest_objection": {"objection": "the strongest objection to your verdict", "answer": "your answer to it"}.
- "doubt": the assumption that would most likely flip your verdict if it were wrong.
