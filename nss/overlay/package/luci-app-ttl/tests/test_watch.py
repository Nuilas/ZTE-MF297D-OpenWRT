#!/usr/bin/env python3
"""Mocked Linux shell checks for TTL watch overhead and ECM repair latency."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'root/usr/sbin/mf297d-ttl').read_text(encoding='utf-8')


@unittest.skipUnless(os.name != 'nt' and shutil.which('sh'), 'Run on Linux')
class Watch(unittest.TestCase):
    def run_watch(self, mode='stable'):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state = root/'state'
            ecm = root/'ecm'
            count = root/'debug/ecm_nss_ipv4/accelerated_count'
            state.mkdir(); ecm.mkdir(); count.parent.mkdir(parents=True)
            (state/'signature').write_text('same\n')
            (state/'previous-ipv4').write_text('0\n')
            (ecm/'front_end_ipv4_stop').write_text('1\n')
            (ecm/'front_end_ipv6_stop').write_text('0\n')
            count.write_text('0\n')
            guard = 'guard_needs_repair()' + SOURCE.split('guard_needs_repair()')[1].split('case "${1:-}"')[0]
            guard = guard.replace('/sys/kernel/debug/ecm', str(root/'debug'))
            watch = SOURCE.split('\twatch)')[1].split('done;;')[0] + 'done\n'
            watch = watch.replace('"$0" guard', 'repair').replace('"$0" apply', 'apply')
            script = '''
STATE="$1/state"; ECM="$1/ecm"; MODE="$2"; TABLE=mf297d_ttl; cycle=0
sleep() {
 cycle=$((cycle+1))
 [ "$cycle" -le 20 ] || return 1
 if [ "$cycle" = 2 ]; then
  case "$MODE" in
   reset) printf '0\\n' > "$ECM/front_end_ipv4_stop";;
   flow) printf '1\\n' > "$COUNT";;
   missing) rm -f "$STATE/table";;
  esac
 fi
 return 0
}
load_settings() { echo "LOAD:$cycle"; enabled=1; [ "$MODE" != disabled ] || enabled=0; }
signature() { echo same; }
nft() { echo "NFT:$cycle" >> "$STATE/events"; [ -f "$STATE/table" ]; }
apply() { echo "APPLY:$cycle"; : > "$STATE/table"; }
repair() { echo "REPAIR:$cycle"; printf '1\\n' > "$ECM/front_end_ipv4_stop"; printf '0\\n' > "$COUNT"; }
: > "$STATE/table"
'''
            script += 'COUNT="' + str(count) + '"\n' + guard + watch
            run = subprocess.run(['sh', '-c', script, 'watch-test', str(root), mode], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            return run.stdout, (state/'events').read_text() if (state/'events').exists() else ''

    def test_stable_reconciles_twice_per_twenty_ticks(self):
        output, events = self.run_watch()
        self.assertEqual(output.splitlines(), ['LOAD:10', 'LOAD:20'])
        self.assertEqual(events.splitlines(), ['NFT:10', 'NFT:20'])
        self.assertNotIn('REPAIR:', output)
        self.assertNotIn('APPLY:', output)

    def test_ecm_reset_repaired_on_next_tick(self):
        output, _ = self.run_watch('reset')
        self.assertIn('REPAIR:2', output)
        self.assertEqual(output.count('REPAIR:'), 1)

    def test_accelerated_flow_repaired_on_next_tick(self):
        output, _ = self.run_watch('flow')
        self.assertIn('REPAIR:2', output)

    def test_missing_table_recreated_by_fallback(self):
        output, _ = self.run_watch('missing')
        self.assertIn('APPLY:10', output)
        self.assertEqual(output.count('APPLY:'), 1)

    def test_disabled_no_nft_queries(self):
        _, events = self.run_watch('disabled')
        self.assertEqual(events, '')


if __name__ == '__main__':
    unittest.main()
