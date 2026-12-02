import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "comment-mine" / "scripts"))
import mine


SQL = [
    "How do I start sql as a beginner?",
    "How do I start sql if I am a beginner?",
    "Should I start sql as a beginner today please?",
]
MIC = [
    "Which microphone should I use to record my voice?",
    "Which microphone do you use to record your voice?",
    "What microphone can record a voice clearly?",
]
SINGLE = "Where did you buy that chair?"


def comments():
    return {"comments": SQL + MIC + [SINGLE, "Nice video"]}


class MineTests(unittest.TestCase):
    def test_questions_asked_three_times_become_clusters(self):
        result = mine.mine_comments(comments())
        self.assertTrue(result["pass"], result)
        self.assertEqual(len(result["clusters"]), 2)
        self.assertTrue(all(cluster["count"] >= 3 for cluster in result["clusters"]))
        proofs = {cluster["proof_comment"] for cluster in result["clusters"]}
        self.assertIn(SQL[2], proofs)
        self.assertIn(SINGLE, {item["question"] for item in result["below_min"]})
        example = ROOT / "skills" / "comment-mine" / "examples" / "comments.json"
        self.assertTrue(mine.mine_comments(json.loads(example.read_text(encoding="utf-8")))["pass"])

    def test_one_comment_topic_does_not_make_the_list(self):
        result = mine.mine_comments({"comments": [SINGLE, "How is the weather today?"]})
        self.assertFalse(result["pass"])
        self.assertEqual(result["clusters"], [])
        self.assertGreaterEqual(len(result["below_min"]), 1)

    def test_plan_copies_the_proof_and_adds_a_title(self):
        mined = mine.mine_comments(comments())
        videos = []
        for cluster in mined["clusters"]:
            videos.append({
                "title": "Start here: " + cluster["question"],
                "hook": "The comments already asked this.",
                "proof_comment": cluster["proof_comment"],
                "question": cluster["question"],
            })
        result = mine.check_plan({"comments": comments()["comments"], "videos": videos})
        self.assertTrue(result["pass"], result["violations"])
        example = ROOT / "skills" / "comment-mine" / "examples" / "plan.json"
        self.assertTrue(mine.check_plan(json.loads(example.read_text(encoding="utf-8")))["pass"])

    def test_singleton_proof_is_rejected(self):
        result = mine.check_plan({
            "comments": comments()["comments"],
            "videos": [{
                "title": "The chair",
                "hook": "People asked once.",
                "proof_comment": SINGLE,
                "question": SINGLE,
            }],
        })
        self.assertFalse(result["pass"])
        self.assertIn("topic has fewer than 3 comments", result["violations"])

    def test_at_most_five_clusters(self):
        comments = []
        starters = ["How does", "How can", "Should", "Could", "Would", "Can", "Why does", "Where does"]
        for index in range(6):
            count = 8 - index
            comments.extend([f"{starters[n]} widget{index}?" for n in range(count)])
        result = mine.mine_comments({"comments": comments})
        self.assertEqual(len(result["clusters"]), 5)
        self.assertEqual(len(result["overflow"]), 1)
        self.assertGreater(result["clusters"][0]["count"], result["clusters"][-1]["count"])

    def test_hook_cannot_repeat_the_title(self):
        mined = mine.mine_comments(comments())
        cluster = mined["clusters"][0]
        result = mine.check_plan({
            "comments": comments()["comments"],
            "videos": [{
                "title": "Same line",
                "hook": "Same line",
                "proof_comment": cluster["proof_comment"],
                "question": cluster["question"],
            }],
        })
        self.assertFalse(result["pass"])

    def test_cli_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mine.main([]), 2)


if __name__ == "__main__":
    unittest.main()
