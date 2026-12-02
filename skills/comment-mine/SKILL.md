---
name: comment-mine
description: Clusters audience questions asked at least three times and checks the next five videos against those clusters. Use when turning YouTube or Instagram comments into titles, hooks, and proof comments. A topic with fewer than three comments does not make the list.
license: MIT
---

# Comment mine

The script finds the clusters. Claude writes the title and the hook. A topic with fewer than three comments does not make the list. Do not reply to the comments.

## Ask for these inputs

The comment export, one comment per string. Paste what the user exported. Do not log into YouTube or Instagram.

## Step 1

```json
{"comments": ["How do I start sql as a beginner?", "Nice video"]}
```

From this skill directory:

```bash
python scripts/mine.py mine comments.json
```

Read `clusters`, `below_min`, `overflow`, and `ignored`.

- A cluster needs at least 3 questions. The list is capped at 5.
- `below_min` is every topic that asked once or twice. Do not make a video from it.
- `overflow` is a real cluster past the top 5. Name it, and do not turn it into a video in this batch.
- `ignored` is comments that are not questions.

Copy `question` and `proof_comment` from a cluster. Do not paraphrase them.

## Step 2

Add a title and a hook for each cluster you will keep. The hook must not repeat the title.

```json
{
  "comments": ["..."],
  "videos": [
    {
      "question": "copied from the cluster",
      "proof_comment": "copied from the cluster",
      "title": "the video title",
      "hook": "the first line, different from the title"
    }
  ]
}
```

```bash
python scripts/mine.py check plan.json
```

If `pass` is false, fix the plan and run `check` again. Do not keep a video the script removed.

## Show this, then stop

For each video in the passing plan: title, hook, the question, the count, and the proof comment as a quote.

Then one line on what was left out, from `below_min` and `overflow`.

Ask: Ship it, or change it?

Do not post the comments or the videos.
