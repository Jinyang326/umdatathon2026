"""Candidate package code: the submitted package's files, the bank network module, and the lines that call it.

    python scripts/candidate_code/bank_network_lines.py PACKAGE_FOLDER REPOSITORY OUTPUT_FOLDER

PACKAGE_FOLDER holds the unpacked submitted ZIP. The repository's generator files must equal the submitted ZIP
(tests/test_submission_package.py), so until a package is built the calling lines are applied to a copy.
With a model that has no `bank_network_version`, the copy writes the same output as the submitted package.
"""
import shutil
import sys
from pathlib import Path

package, repo, out = map(Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
for file in package.glob("*.py"):
    shutil.copy(file, out / file.name)
shutil.copy(repo / "bank_network.py", out / "bank_network.py")

generator = (out / "synthetic_generator.py").read_text()
old = "        self.m=model;self.seed=seed;self.rows=rows;self.rng=np.random.default_rng(seed)\n"
new = ("        self.bank_network=None\n"
       "        if model.get('bank_network_version',0)>=2:\n"
       "            # Final round: bank pairs are stored packed and expanded here; a rule draws the pairs that are not stored.\n"
       "            from bank_network import BankNetwork\n"
       "            self.bank_network=BankNetwork(model,seed);model=self.bank_network.model\n" + old)
assert generator.count(old) == 1
generator = generator.replace(old, new)
old = "            if self.endpoint_novelty is not None:\n"
new = ("            if self.bank_network is not None:\n"
       "                first,target=self.bank_network.unlisted_pairs(first,target)\n" + old)
assert generator.count(old) == 1
generator = generator.replace(old, new)
(out / "synthetic_generator.py").write_text(generator)

novelty = (out / "endpoint_novelty.py").read_text()
old = "            if length >= 3:\n"
new = "            if length >= 3 or model.get(\"bank_network_version\", 0) >= 1:\n"
assert novelty.count(old) == 1
(out / "endpoint_novelty.py").write_text(novelty.replace(old, new))
print("patched", sorted(p.name for p in out.glob("*.py")))
