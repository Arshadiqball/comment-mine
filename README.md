# comment-mine

Audience questions asked at least three times become the next videos: a title, a hook, and the comment that proves the demand.

The script clusters. Claude writes the title and the hook. A topic with one comment does not make the list.

## Hard rule

A question asked fewer than three times does not become a video. The batch is the top five clusters.

## Install

```bash
npx skills add Arshadiqball/comment-mine
```

Manual:

```bash
cp -r skills/comment-mine ~/.claude/skills/comment-mine
```

## Commands

Cluster first:

```bash
python skills/comment-mine/scripts/mine.py mine skills/comment-mine/examples/comments.json
```

Then check the titles and hooks:

```bash
python skills/comment-mine/scripts/mine.py check skills/comment-mine/examples/plan.json
```

`below_min` is the one-comment and two-comment topics. `overflow` is a real cluster past the top five. Neither becomes a video in this batch. The proof comment and the question are copied from the cluster, not paraphrased.

## Test

```bash
python -m unittest discover -s tests -v
```

Python 3.11 or newer. The standard library is enough.

## What it does not do

It does not log into YouTube or Instagram, and it does not reply to comments.
