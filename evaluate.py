"""Scores retrieval: python evaluate.py DBMS"""
import csv
import os
import sys

from dotenv import load_dotenv

from study.embed import GeminiEmbedder
from study.store import Store

FILE = "DBMS_removed.pdf"


def rank_of_hit(results, pages):
    for rank, (filename, page, _, _) in enumerate(results, start=1):
        if filename == FILE and page in pages:
            return rank
    return None


def main(subject):
    load_dotenv()
    store = Store(os.environ["DATABASE_URL"], GeminiEmbedder())
    subject_id = store.subjects()[subject]
    with open("eval/questions.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ranks = {"vector": [], "hybrid": []}
    for row in rows:
        pages = {int(p) for p in row["pages"].split(";")}
        vector = store.embedder.query(row["question"])  # one API call for both
        for mode in ranks:
            found = store.search(subject_id, row["question"], 5, mode, vector)
            rank = rank_of_hit(found, pages)
            ranks[mode].append(rank)
            if rank != 1:
                print(f"{mode}: rank {rank or 'miss'}, wanted {sorted(pages)}, "
                      f"got {[(r[0], r[1]) for r in found]} | {row['question']}")
    print(f"\n{len(rows)} questions   top1  top3  top5   MRR")
    for mode, found in ranks.items():
        top = [sum(1 for r in found if r and r <= k) for k in (1, 3, 5)]
        mrr = sum(1 / r for r in found if r) / len(found)
        print(f"{mode:<15}{top[0]:>6}{top[1]:>6}{top[2]:>6}  {mrr:.2f}")
    store.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "DBMS")
