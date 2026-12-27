"""Turn 6: each agent's binding rules sit at the head and the foot of its prompt."""
from app import prompts
from tests.conftest import advocate_json


def test_advocate_rules_at_head_and_foot(panel):
    for adv in panel.advocates:
        system, _ = prompts.advocate_prompt(panel, adv, panel.default_charge_sheet)
        rules = prompts.advocate_rules(adv)
        assert system.count(rules) == 2
        assert system.index(rules) < system.index(panel.advocate_format)
        assert system.rstrip().endswith(prompts.ADVOCATE_REMINDER.format(name=adv.name))
        assert adv.sections["Must admit"] in rules and adv.sections["Must not"] in rules
        assert '"Guess:"' in rules


def test_judge_rules_name_its_own_lens_and_questions_only(panel):
    args = {a.id: __import__("json").loads(advocate_json(a.name)) for a in panel.advocates}
    for judge in panel.judges:
        system, _ = prompts.judge_prompt(panel, judge, panel.default_charge_sheet, args)
        rules = prompts.judge_rules(judge)
        assert system.count(rules) == 2
        assert judge.sections["Main focus"] in rules
        assert judge.sections["Questions this judge must ask"] in rules
        assert "own words" in rules and '"Guess:"' in rules
        for other in panel.judges:
            if other.id != judge.id:
                assert other.sections["Main focus"] not in system
                assert other.sections["Questions this judge must ask"] not in system


def test_every_profile_has_the_sections_the_rules_need(panel):
    for adv in panel.advocates:
        assert adv.sections.get("Must admit") and adv.sections.get("Must not")
    for judge in panel.judges:
        for key in ("Main focus", "What matters most", "Questions this judge must ask", "Limits"):
            assert judge.sections.get(key), (judge.name, key)
