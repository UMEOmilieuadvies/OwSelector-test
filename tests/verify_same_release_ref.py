import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from same_release_ref import same_commit

original = 'a' * 40
assert same_commit(original, original)
assert not same_commit(original, 'b' * 40)
assert not same_commit('', '')
print('Herpublicatie van dezelfde commit behoudt het vorige herstelpunt.')
