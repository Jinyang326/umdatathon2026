"""Candidate party text: cut lines as the Swift file cuts them, and a party written as its own bank code.

    python scripts/candidate_code/party_text_lines.py CANDIDATE_FOLDER

Applied to a copy of the package code (see bank_network_lines.py). Both rules are switched on by entries of the
party text table (`cut_between_pieces`, `bank_code_share`), which `scripts/candidate_model.py --party-text-rules`
writes; without them the copy writes the same output as before.
"""
import sys
from pathlib import Path

folder = Path(sys.argv[1])
text = (folder / "party_text.py").read_text()

# 2. render: bank codes, the party's bank code for a text that is one short code, and the cut
old = '''    def render(self, role, business, countries, accounts, account_tokens, account_hash, record_hash):'''
new = '''    def render(self, role, business, countries, accounts, account_tokens, account_hash, record_hash, banks=None):'''
assert text.count(old) == 1; text = text.replace(old, new)

old = '''        self.pools, self.country_locales, self.country_names = {}, {}, {}
'''
new = '''        self.pools, self.country_locales, self.country_names = {}, {}, {}
        # Final round: how the file cuts a long line, and the share of one-code texts that are the party's bank code.
        self.cut_as_file = bool(table.get("cut_between_pieces"))
        self.bank_code_share = table.get("bank_code_share")
'''
assert text.count(old) == 1; text = text.replace(old, new)

old = '''            for numbered, steps in lines:
                text, tags, first = "", "", True
'''
new = '''            code_only = (self.bank_code_share is not None and banks is not None and len(lines) == 1 and not lines[0][0]
                         and len(lines[0][1]) == 1 and not isinstance(lines[0][1][0], str) and lines[0][1][0][0] == "chr")
            for numbered, steps in lines:
                text, tags, first, spans = "", "", True, []
'''
assert text.count(old) == 1; text = text.replace(old, new)

old = '''                    kind, param, tag = step
'''
new = '''                    kind, param, tag = step
                    begin = len(text)
'''
assert text.count(old) == 1; text = text.replace(old, new)

old = '''                        if kind == "chr":
                            mask = masks[min(bisect_right(mask_cdf, (draw % 1000003) / 1000003.0), len(masks) - 1)]
                            piece = ""
                            for char in mask:
                                draw = (draw * 2862933555777941757 + 3037000493) & MASK64
                                piece += DIGITS[(draw >> 30) % 10] if char == "9" else LETTERS[(draw >> 30) % 26] if char == "A" else char
                            tags += f"<chr:{mask}>"
'''
new = '''                        if kind == "chr" and code_only and ((draw >> 7) % 1000003) / 1000003.0 < self.bank_code_share[role][int(prefix == "N")]:
                            # In the file a text that is one bank code is the code of the party's own bank.
                            piece = str(banks[row])
                            tags += "<chr:" + "".join("9" if char.isdigit() else "A" if char.isalpha() else char for char in piece) + ">"
                        elif kind == "chr":
                            mask = masks[min(bisect_right(mask_cdf, (draw % 1000003) / 1000003.0), len(masks) - 1)]
                            piece = ""
                            for char in mask:
                                draw = (draw * 2862933555777941757 + 3037000493) & MASK64
                                piece += DIGITS[(draw >> 30) % 10] if char == "9" else LETTERS[(draw >> 30) % 26] if char == "A" else char
                            tags += f"<chr:{mask}>"
'''
assert text.count(old) == 1; text = text.replace(old, new)

old = '''                    text += piece
                    first = False
                width = NUMBERED_WRAP if numbered else WRAP
                if len(text) > width:
'''
new = '''                    text += piece
                    spans.append((begin, len(text)))
                    first = False
                width = NUMBERED_WRAP if numbered else WRAP
                if len(text) > width and self.cut_as_file:
                    # The file cuts every `width` characters, drops the spaces at the cut, and writes a line break
                    # in TOKENS only when the cut falls inside a piece.
                    marks = "".join(f"<line_break:{cut}>" for cut in range(width, len(text), width)
                                    if any(start < cut < end for start, end in spans))
                    token_lines.append(marks + numbered + tags)
                    for start in range(0, len(text), width):
                        part = text[start:start + width].strip()
                        if part:
                            text_lines.append(numbered + part)
                elif len(text) > width:
'''
assert text.count(old) == 1; text = text.replace(old, new)
(folder / "party_text.py").write_text(text)

generator = (folder / "synthetic_generator.py").read_text()
old = '''                    mix64(ids + np.uint64(self.seed + 77003 + role)), mix64(np.asarray(record_tags, dtype=np.uint64) + np.uint64(self.seed + 91019 + role)))'''
new = '''                    mix64(ids + np.uint64(self.seed + 77003 + role)), mix64(np.asarray(record_tags, dtype=np.uint64) + np.uint64(self.seed + 91019 + role)),
                    banks=out['ob' if side == 's' else 'bb'].to_numpy())'''
assert generator.count(old) == 1
(folder / "synthetic_generator.py").write_text(generator.replace(old, new))
print("party text patched")
