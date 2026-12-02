#!/usr/bin/env python3
"""comment-mine — a question asked once never becomes a video."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MIN_COUNT = 3
MAX_VIDEOS = 5
THRESHOLD = 0.34
STOP = {
    "a", "an", "the", "and", "or", "but", "if", "then", "for", "to", "of", "in",
    "on", "at", "by", "with", "from", "as", "is", "are", "was", "were", "be",
    "been", "it", "this", "that", "these", "those", "i", "you", "we", "they",
    "he", "she", "my", "your", "our", "their", "me", "us", "them", "do", "does",
    "did", "doing", "can", "could", "should", "would", "will", "just", "so",
    "than", "too", "very", "about", "into", "over", "after", "before", "not",
    "no", "yes", "what", "when", "where", "who", "why", "how", "which", "have",
    "has", "had", "having", "am", "im", "its",
}
STARTERS = ("who", "what", "when", "where", "why", "how", "can", "should", "is", "are", "do", "does", "did", "could", "would")


def fold(text: str) -> str:
    return text.casefold().replace("’", "'").replace("`", "'")


def tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9']+", fold(text)) if word not in STOP and len(word) > 2}


def is_question(text: str) -> bool:
    stripped = text.strip()
    if "?" in stripped:
        return True
    return bool(re.match(rf"({'|'.join(STARTERS)})\b", fold(stripped)))


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def question_label(members: list[str]) -> str:
    asked = [member for member in members if "?" in member]
    pool = asked or members
    return sorted(pool, key=lambda member: (len(member), member.casefold()))[0]


def proof_comment(members: list[str]) -> str:
    return sorted(members, key=lambda member: (-len(tokens(member)), -len(member), member.casefold()))[0]


def cluster_questions(comments: list[str]) -> tuple[list[dict], list[str], list[dict]]:
    questions = []
    ignored = []
    for comment in comments:
        text = str(comment).strip()
        if not text:
            continue
        if not is_question(text) or not tokens(text):
            ignored.append(text)
            continue
        questions.append(text)
    clusters: list[dict] = []
    for question in sorted(questions, key=str.casefold):
        toks = tokens(question)
        best_at = None
        best = 0.0
        for index, cluster in enumerate(clusters):
            score = jaccard(toks, cluster["shared"])
            if score > best:
                best = score
                best_at = index
        if best_at is not None and best >= THRESHOLD:
            clusters[best_at]["members"].append(question)
            clusters[best_at]["shared"] &= toks
        else:
            clusters.append({"members": [question], "shared": set(toks)})
    kept = []
    below = []
    for cluster in clusters:
        record = {
            "question": question_label(cluster["members"]),
            "count": len(cluster["members"]),
            "proof_comment": proof_comment(cluster["members"]),
            "members": list(cluster["members"]),
        }
        if record["count"] >= MIN_COUNT:
            kept.append(record)
        else:
            below.append({"question": record["question"], "count": record["count"]})
    kept.sort(key=lambda item: (-item["count"], item["question"].casefold()))
    return kept[:MAX_VIDEOS], kept[MAX_VIDEOS:], ignored, below


def mine_comments(packet: dict) -> dict:
    comments = packet.get("comments")
    if not isinstance(comments, list) or not comments:
        raise ValueError("comments required")
    clusters, overflow, ignored, below = cluster_questions([str(comment) for comment in comments])
    return {
        "pass": bool(clusters),
        "clusters": clusters,
        "overflow": overflow,
        "ignored": ignored,
        "below_min": below,
        "violations": [] if clusters else ["no question was asked 3 times"],
    }


def check_plan(packet: dict) -> dict:
    mined = mine_comments(packet)
    videos = packet.get("videos")
    if not isinstance(videos, list) or not videos:
        raise ValueError("videos required")
    if len(videos) > MAX_VIDEOS:
        raise ValueError("expected at most 5 videos")
    violations: list[str] = []
    used: set[str] = set()
    by_proof = {}
    overflow_proof = set()
    for cluster in mined["clusters"]:
        for member in cluster["members"]:
            by_proof[member] = cluster
    for cluster in mined["overflow"]:
        for member in cluster["members"]:
            overflow_proof.add(member)
    checked = []
    for index, video in enumerate(videos, start=1):
        if not isinstance(video, dict):
            violations.append(f"video {index} must be an object")
            continue
        title = str(video.get("title", "")).strip()
        hook = str(video.get("hook", "")).strip()
        proof = str(video.get("proof_comment", "")).strip()
        question = str(video.get("question", "")).strip()
        if not title or not hook or not question:
            violations.append(f"video {index} needs a title, a hook, and a question")
        elif fold(title) == fold(hook):
            violations.append(f"video {index} hook repeats the title")
        cluster = by_proof.get(proof)
        if proof in overflow_proof:
            violations.append("only the top 5 clusters become videos")
        elif cluster is None:
            violations.append("topic has fewer than 3 comments")
        elif question and question not in cluster["members"] and question != cluster["question"]:
            violations.append(f"video {index} question is not in the cluster")
        elif cluster["question"] in used:
            violations.append(f"video {index} repeats a cluster")
        else:
            used.add(cluster["question"])
        checked.append({"title": title, "hook": hook, "proof_comment": proof, "question": question})
    if not mined["clusters"]:
        violations.append("no question was asked 3 times")
    return {
        "pass": not violations,
        "videos": checked if not violations else [],
        "clusters": mined["clusters"],
        "below_min": mined["below_min"],
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    commands = {"mine": mine_comments, "check": check_plan}
    if len(argv) != 2 or argv[0] not in commands:
        payload = {"pass": False, "violations": ["usage: mine.py mine <comments.json> | mine.py check <plan.json>"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    path = Path(argv[1])
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        payload = {"pass": False, "violations": [f"could not read {path.name}: {exc}"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    if not isinstance(packet, dict):
        payload = {"pass": False, "violations": ["expected a JSON object"]}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 2
    try:
        result = commands[argv[0]](packet)
    except ValueError as exc:
        result = {"pass": False, "violations": [str(exc)]}
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 1
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
