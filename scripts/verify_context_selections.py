"""Independent full-population row-index equivalence check in deployed pandas."""
import json
from collections import defaultdict
from pathlib import Path

from api.config import api_settings
from api.context_review import snapshot


def verify(values, selectors):
    expected = defaultdict(list)
    for position, value in enumerate(values):
        expected[value].append(position)
    assert expected.keys() == selectors.keys()
    slices = 0
    for key, positions in expected.items():
        selector = selectors[key]
        if isinstance(selector, slice):
            observed = list(range(selector.start, selector.stop))
            slices += 1
        else:
            observed = [int(value) for value in selector]
        assert positions == observed
    return {'rows_checked': len(values), 'groups_checked': len(expected), 'zero_copy_groups': slices,
            'positions_equal': True}


def main():
    _, annotations, relationships, _, ai, ri = snapshot(api_settings.context_review_dir,
        api_settings.context_review_manifest_sha256, api_settings.context_review_locus_sha256)
    result = {'annotations': verify([str(v) for v in annotations.variation_id], ai),
              'relationships': verify(list(relationships.variant_key), ri),
              'gate_blocked': True, 'scientific_approval': False,
              'scope': 'Full-population row selection equivalence; no biological interpretation or new gate credit'}
    Path('/perf-evidence/selection_equivalence.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
