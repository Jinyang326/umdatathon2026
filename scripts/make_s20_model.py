"""s20's model from s19's: company keywords written at their fitted length, and the extra line of a sender split by kind.

    python scripts/make_s20_model.py S19_MODEL.pkl OUT.pkl [ALWAYS_WORDS CAPABLE FIXED_LAYOUT REFERENCE_WHEN_ALWAYS]

Read from the Swift file (sender side, a tenth of the payments): a reference line of characters or numbers at the end
of a sender's details is on every payment of that sender or on none, with its characters changing from one payment to
the next; a line of free words (finance words, stop words, other words) comes on about one payment in five for three
quarters of the senders, on every payment for 2.6% and never for the rest. Company keywords longer than any value of
a pool are two surnames joined by a hyphen, as in the file.
"""
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main(source, output, *split):
    m = pickle.loads(Path(source).read_bytes())
    m["party_text"]["exact_join_lengths"] = 40
    if split:
        m["party_text"]["sender_t3_split"] = tuple(float(x) for x in split)
    added = ["party_text.exact_join_lengths: a company keyword longer than any pool value is two surnames joined by a hyphen (lengths up to 40)"]
    if split:
        added.append("party_text.sender_t3_split: a sender's reference line is on every payment or none and changes its characters per payment; free words come on some payments only")
    m["s20_fit"] = {"base": "s19 96174e2a", "added": added}
    Path(output).write_bytes(pickle.dumps(m, protocol=4))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]))
