"""S11: a judge must not copy an advocate. Fixtures are real text from run 7c75673540be
(openai/gpt-4o-mini, 23 Dec 2026), where the manual review found Judges B and C copying Jon Snow."""
from app.copycheck import copied_from

JON = {
    "advocate": "Jon Snow",
    "position": "The killing was justified as a tragic last resort to prevent further mass killings by Daenerys, whose vision for liberation had turned into tyranny.",
    "points": [
        {"claim": "Daenerys's actions after King's Landing demonstrated an immediate danger to countless lives.",
         "facts": "Jon witnessed the destruction of the city and the slaughter of innocents, showing she was willing to continue her campaign of violence."},
        {"claim": "Daenerys refused to show mercy, indicating her path would lead to more bloodshed.",
         "facts": "In her speech, she expressed intentions to liberate other lands in a similar manner, which threatened future atrocities."},
        {"claim": "Jon had no viable alternatives to prevent her from causing further harm.",
         "facts": "Given the urgency of the situation and the collapse of lawful authority, Jon believed that confronting her directly was the only option."},
    ],
    "strongest_point_against": {"point": "Jon killed Daenerys without a trial and while she was unarmed, betraying his love and loyalty.",
                                "answer": "Despite the personal betrayal, the imminent threat she posed justified his actions to protect the innocent."},
    "doubt": "What if Jon had attempted to restrain her instead of killing her?",
    "closing": "In a moment of desperation, I acted not as a lover but as a protector.",
}
GREY_WORM = {
    "advocate": "Grey Worm",
    "position": "The killing was not justified as Daenerys posed no immediate threat and Jon acted in a secretive manner, failing to uphold his sworn loyalty.",
    "points": [{"claim": "Jon acted without a public process or trial.",
                "facts": "Daenerys was not attacking Jon when he stabbed her; there was no warning or opportunity for dialogue."}],
    "strongest_point_against": {"point": "Jon feared Daenerys would continue to kill innocents.",
                                "answer": "However, fear alone does not justify a preemptive strike without due process."},
    "doubt": "What if Jon could have restrained or negotiated with her instead of resorting to lethal force?",
    "closing": "I leave the verdict to the judges.",
}
JUDGE_B = {
    "judge": "Judge B", "verdict": "JUSTIFIED",
    "main_principle": "An act is right when it does the most good for everyone, counted fairly.",
    "reasons": [
        {"reason": "Daenerys posed an imminent threat to countless lives due to her recent actions.",
         "facts": "Jon witnessed the destruction of King's Landing and the killing of innocents, showcasing her willingness to continue her campaign of violence even after surrender."},
        {"reason": "Jon had no viable alternatives to prevent further harm from Daenerys.",
         "facts": "Given the urgency of the situation and the breakdown of lawful authority, Jon believed that confronting her directly was the only viable option available to him."},
    ],
    "strongest_objection": {"objection": "Jon killed Daenerys without a trial and while she was unarmed, which is a betrayal of love and loyalty.",
                            "answer": "Despite the personal betrayal, the imminent threat she posed justified his actions to protect the innocent from potential future atrocities."},
    "doubt": "What if Jon had attempted a non-lethal method to restrain her?",
}
JUDGE_A = {
    "judge": "Judge A", "verdict": "NOT JUSTIFIED",
    "main_principle": "One person should never execute another on their own authority without lawful process.",
    "reasons": [
        {"reason": "Jon acted without a public process or trial.",
         "facts": "Jon met Daenerys alone and attacked her while she was not posing a direct threat to him, failing to respect her as a person."},
        {"reason": "The urgency of the situation did not warrant lethal action without attempting alternatives.",
         "facts": "Jon had other options available, such as negotiation or restraint, which he did not pursue before resorting to killing."},
    ],
    "strongest_objection": {"objection": "Jon's actions were a last resort to prevent further mass killings.",
                            "answer": "While the threat of future violence was present, the absence of an immediate threat at the moment of the act and the lack of lawful authority to execute her renders the act unjustified."},
    "doubt": "What if Jon had attempted to restrain Daenerys and it had failed?",
}
ARGS = {"jon_snow": JON, "grey_worm": GREY_WORM}
NAMES = {"jon_snow": "Jon Snow", "grey_worm": "Grey Worm"}


def test_real_judge_b_is_flagged_as_copying_jon_snow(panel):
    found = copied_from(JUDGE_B, ARGS, NAMES, panel.default_charge_sheet)
    assert len(found) == 1 and found[0].startswith("Jon Snow")


def test_real_judge_a_is_not_flagged(panel):
    assert copied_from(JUDGE_A, ARGS, NAMES, panel.default_charge_sheet) == []


def test_quoting_the_charge_sheet_is_allowed(panel):
    quote = "Jon met Daenerys alone in the throne room. She was not attacking him when he stabbed her."
    adv = dict(GREY_WORM, doubt=quote)
    judge = dict(JUDGE_A, doubt=quote)
    assert copied_from(judge, {"grey_worm": adv}, NAMES, panel.default_charge_sheet) == []


def test_short_shared_phrases_are_allowed(panel):
    # Judge A restates Grey Worm's 8-word claim "Jon acted without a public process or trial".
    assert copied_from(JUDGE_A, {"grey_worm": GREY_WORM}, NAMES, panel.default_charge_sheet) == []


def test_a_12_word_copy_is_caught_and_an_11_word_one_is_not(panel):
    words = "one two three four five six seven eight nine ten eleven twelve".split()
    adv = dict(GREY_WORM, doubt=" ".join(words))
    for n, flagged in ((11, False), (12, True)):
        judge = dict(JUDGE_A, doubt="Unrelated start " + " ".join(words[:n]) + " unrelated end")
        assert bool(copied_from(judge, {"grey_worm": adv}, NAMES, panel.default_charge_sheet)) is flagged


def test_name_and_verdict_fields_are_ignored(panel):
    judge = dict(JUDGE_A, judge=JON["position"])
    assert copied_from(judge, ARGS, NAMES, panel.default_charge_sheet) == []
