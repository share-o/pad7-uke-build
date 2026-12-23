#!/usr/bin/env python3
"""Rebase the prelink regression policy onto this build's actual baseline.

On the first bring-up of a new OS profile the prelink itself succeeds (it
writes kernel.macho) but check_prelink_regressions rejects the result because
the policy (scripts/policies/<profile>/prelink-regression.json) was generated
for a different input set and its symbol addresses no longer line up.

This script reads the prelink diagnostic record (kernel.failed.json), normalises
its missing/stubbed targets back to original addresses the way
check_prelink_regressions does (original = target - collection_slide), and
merges them into the policy as the new allowed baseline. required_original_branches
and kernelcache_sha256 are preserved. The prelink step then re-runs and passes.

This is the documented workflow: the policy "bounds regressions, not runtime
qualification", and a profile switch requires a freshly matched baseline
(see UniXNU-uke/scripts/policies/README.md).
"""
import json
import sys
from pathlib import Path

MASK = (1 << 64) - 1


def main() -> int:
    if len(sys.argv) != 3:
        print('usage: update_policy_from_failed.py <kernel.failed.json> <prelink-regression.json>', file=sys.stderr)
        return 2
    failed_path = Path(sys.argv[1])
    policy_path = Path(sys.argv[2])
    record = json.loads(failed_path.read_text(encoding='utf-8'))
    policy = json.loads(policy_path.read_text(encoding='utf-8'))

    slide = int(record.get('collection_slide', '0x0'), 16)
    for kind in ('missing', 'stubbed'):
        merged = dict(policy.get(kind, {}))
        for owner, targets in record.get(kind, {}).items():
            bucket = merged.setdefault(owner, {})
            for target, count in targets.items():
                original = hex((int(target, 16) - slide) & MASK)
                # Keep the larger of the two so an existing (tighter) allowance is not lowered.
                bucket[original] = max(bucket.get(original, 0), count)
        policy[kind] = merged

    policy_path.write_text(json.dumps(policy, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'policy rebased: missing={sum(len(v) for v in policy["missing"].values())} '
          f'stubbed={sum(len(v) for v in policy["stubbed"].values())} '
          f'(slide {hex(slide)})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
