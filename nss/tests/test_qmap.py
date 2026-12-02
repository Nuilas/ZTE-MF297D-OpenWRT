#!/usr/bin/env python3
"""Offline integration and mocked shell tests; never contact a modem."""
from pathlib import Path
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('enable_qmap', ROOT/'tools/enable-qmap.py')
qmap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qmap)
ORIGINAL = (ROOT/'tests/fixtures/qmi.sh.pre-qmap').read_text(encoding='utf-8')
PATCHED = qmap.transform(ORIGINAL)


class Integration(unittest.TestCase):
    def test_reapply(self):
        self.assertEqual(qmap.transform(PATCHED), PATCHED)

    def test_foreign_and_partial_sources_rejected(self):
        for text in (ORIGINAL.replace('proto_config_add_defaults', 'foreign_defaults'),
                     PATCHED.replace('proto_config_add_int mux_id', 'foreign_mux')):
            with self.assertRaises(ValueError):
                qmap.transform(text)

    def test_private_network_settings_preserved(self):
        source = "config interface 'lte'\n option proto 'qmi'\n option apn 'private'\n option auto '1'\n option qmap '0'\n"
        result = qmap.network_defaults(source)
        self.assertIn("option apn 'private'", result)
        self.assertIn("option auto '1'", result)
        self.assertEqual(result.count("option qmap '0'"), 1)
        self.assertNotIn("option qmap '1'", result)
        self.assertIn("option dl_max_size '16384'", result)
        self.assertEqual(qmap.network_defaults(result), result)

    def test_non_qmi_unchanged(self):
        text = "config interface 'lte'\n option proto 'dhcp'\n"
        self.assertEqual(qmap.network_defaults(text), text)

    def test_override_preflight_and_watchdog_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            tree = Path(temp)
            package = tree/'package/network/utils/uqmi/files/lib/netifd/proto/qmi.sh'
            override = tree/'files/lib/netifd/proto/qmi.sh'
            for path, text in ((package, ORIGINAL), (override, 'foreign source')):
                path.parent.mkdir(parents=True)
                path.write_text(text, encoding='utf-8')
            watchdog = tree/'files/usr/share/divine-talaria/watchdog.sh'
            watchdog.parent.mkdir(parents=True)
            watchdog.write_bytes(b'watchdog unchanged\n')
            with self.assertRaises(ValueError):
                qmap.enable(tree)
            self.assertEqual(package.read_text(encoding='utf-8'), ORIGINAL)
            override.write_text(ORIGINAL, encoding='utf-8')
            qmap.enable(tree)
            qmap.enable(tree)
            self.assertEqual(package.read_text(encoding='utf-8'), PATCHED)
            self.assertEqual(override.read_text(encoding='utf-8'), PATCHED)
            self.assertEqual(watchdog.read_bytes(), b'watchdog unchanged\n')


@unittest.skipUnless(os.name != 'nt' and shutil.which('bash'), 'Run mocked shell tests on Linux')
class Shell(unittest.TestCase):
    def run_setup(self, mode='ok', mux='1', enabled='1'):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            sysfs = path/'net/wwan0'
            (sysfs/'qmi').mkdir(parents=True)
            (sysfs/'qmi/add_mux').touch()
            (sysfs/'qmi/raw_ip').touch()
            (sysfs/'upper_qmimux0').mkdir()
            (sysfs/'upper_qmimux0/qmap').mkdir()
            (sysfs/'upper_qmimux0/qmap/mux_id').write_text('0x01\n')
            # An unrelated first upper must not capture the LTE addresses.
            (sysfs/'upper_aaa').mkdir()
            (sysfs/'upper_aaa/qmap').mkdir()
            (sysfs/'upper_aaa/qmap/mux_id').write_text('0x02\n')
            endpoint = path/'usb'
            endpoint.mkdir()
            (endpoint/'bInterfaceNumber').write_text('04\n')
            block = PATCHED.split('\t# QMAP:')[1].split('\n\tuqmi -s -d "$device" -t 1000 --sync')[0]
            block = '\t# QMAP:' + block
            finder = 'proto_qmi_qmap_find_mux()' + PATCHED.split('proto_qmi_qmap_find_mux()')[1].split('proto_qmi_setup()')[0]
            finder = finder.replace('/sys/class/net/', str(path/'net')+'/')
            block = block.replace('/sys/class/net/', str(path/'net')+'/').replace('/sbin/ip', 'fake_ip')
            header = '''
fake_ip() { echo "IP:$*"; [ "$MODE" != mtu-fail ] || return 1; }
proto_notify_error() { echo "ERROR:$2"; }
uqmi() { echo "UQMI:$*" >&2; [ "$MODE" != format-fail ]; }
json_load() { :; }
json_get_var() {
 case "$2" in
 link-layer-protocol) printf -v "$1" '%s' raw-ip;;
 *aggregation-protocol) if [ "$MODE" = refused ]; then printf -v "$1" '%s' disabled; else printf -v "$1" '%s' qmap; fi;;
 *max-size) printf -v "$1" '%s' 16384;;
 esac
}
setup() {
 local qmap="$ENABLED" mux_id="$MUX" dl_max_size=16384 dl_max_count=32
 local ifname=wwan0 devpath="$ENDPOINT" device=/dev/mock interface=lte mtu=1500
 local muxif= ep_iface= dataformat=
'''
            command = finder + header + block + '\n echo "L3:$muxif"\n}\nsetup\n'
            env = dict(os.environ, MODE=mode, MUX=mux, ENABLED=enabled, ENDPOINT=str(endpoint))
            return subprocess.run(['bash', '-c', command], env=env, capture_output=True, text=True)

    def test_aggregate_mtu_and_data_interface(self):
        run = self.run_setup()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('dev wwan0 mtu 16385', run.stdout)
        self.assertIn('dev qmimux0 mtu 1500 up', run.stdout)
        self.assertIn('L3:qmimux0', run.stdout)

    def test_format_refusal_is_not_plain_ip_fallback(self):
        for mode in ('refused', 'format-fail'):
            run = self.run_setup(mode)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('ERROR:QMAP_FORMAT_FAILED', run.stdout)
            self.assertNotIn('L3:', run.stdout)

    def test_invalid_mux_rejected_before_modem_change(self):
        for mux in ('0', '255', 'abc', '99999999999999999999'):
            run = self.run_setup(mux=mux)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn('QMAP_INVALID_CONFIG', run.stdout)
            self.assertNotIn('UQMI:', run.stderr)

    def test_mtu_failure_stops_setup(self):
        run = self.run_setup('mtu-fail')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('QMAP_MTU_FAILED', run.stdout)

    def test_disabled_keeps_ordinary_data_path(self):
        run = self.run_setup(enabled='0')
        self.assertEqual(run.returncode, 0)
        self.assertNotIn('UQMI:', run.stderr)
        self.assertNotIn('IP:', run.stdout)


if __name__ == '__main__':
    unittest.main()
