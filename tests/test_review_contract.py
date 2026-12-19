import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
FINDING_FIELDS = [
    "Location", "Problem", "Why it matters", "Evidence", "Failure path",
    "Evidence grade", "Check", "Scope", "Suggested direction",
]
VERDICTS = ["Approve", "Approve with minor concerns", "Changes requested", "Major redesign required"]
SCOPES = ["Current behavior", "Pre-existing", "Future risk (latent)"]


class ReviewContractTests(unittest.TestCase):
    def setUp(self):
        self.review = (SKILLS / "code-review" / "SKILL.md").read_text()
        self.contract = (SKILLS / "code-review-large" / "references" / "review-contract.md").read_text()

    def test_finding_fields_match(self):
        for field in FINDING_FIELDS:
            self.assertIn("**%s:**" % field, self.review, field)
            self.assertIn("**%s:**" % field, self.contract, field)

    def test_verdicts_and_scopes_match(self):
        for name in VERDICTS:
            self.assertIn("**%s**" % name, self.review, name)
            self.assertIn("**%s**" % name, self.contract, name)
        for name in SCOPES:
            self.assertIn("`%s`" % name, self.review, name)
            self.assertIn(name, self.contract, name)

    def test_large_skill_does_not_depend_on_code_review_files(self):
        base = SKILLS / "code-review-large"
        for path in [base / "SKILL.md", *(base / "references").glob("*.md")]:
            text = path.read_text()
            body = text.split("---", 2)[-1] if path.name == "SKILL.md" else text
            if path.name == "review-contract.md":
                body = re.sub(r"`code-review` skill", "", body)
            self.assertNotRegex(body, r"read its `SKILL\.md`|of the `code-review` skill", path.name)


if __name__ == "__main__":
    unittest.main()
