"""First install must produce the same boot schema as the live-tested migration."""
from pathlib import Path
import struct
import sys
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from images import bootcmd
from prepare_install import environment
from upgrade_boot import BOOTARGS, MAIN_BOOT, MARKER, migrate


class FirstBoot(unittest.TestCase):
    def test_matches_migration_and_preserves_recovery(self):
        kernel, recovery = b'kernel fixture', b'recovery fixture'
        command = bootcmd(kernel, recovery, BOOTARGS, 'root=/dev/ram0', 'bootipq', 'console=ttyMSM0,115200n8', '', '')
        self.assertEqual(command.count(MAIN_BOOT), 1)
        self.assertEqual(command.count('setenv verify yes'), 1)
        self.assertEqual(command.count('crc32 0x44000000'), 4)
        _, target, count, _ = environment(b'\xff'*524288, command,
            [b'bootargs=console=ttyMSM0,115200n8', b'bootcmd=bootipq'], sysupgrade=True)
        self.assertEqual(count, 3)
        self.assertIn(MARKER+b'\0', target)
        word = int.from_bytes(struct.pack('>I', zlib.crc32(kernel)), 'little')
        legacy_main = (f'if ubi read 0x44000000 owrt_kernel; then if crc32 0x44000000 {hex(len(kernel))} 0x43000000; then '
            f'if itest.l *0x43000000 == 0x{word:08x}; then if setenv bootargs \'{BOOTARGS}\'; then '
            'bootm 0x44000000#config@mp03.3; fi; fi; fi; fi;')
        legacy = command.replace(MAIN_BOOT, legacy_main)
        _, old_target, _, _ = environment(b'\xff'*524288, legacy,
            [b'bootargs=console=ttyMSM0,115200n8', b'bootcmd=bootipq'])
        _, migrated, migrated_command, _ = migrate(old_target+b'\xff'*262144)
        self.assertEqual(migrated_command, command)
        self.assertEqual(migrated, target)

    def test_marker_cannot_enable_a_fixed_crc_command(self):
        with self.assertRaises(ValueError):
            environment(b'\xff'*524288, 'bootipq', [b'bootcmd=bootipq'], sysupgrade=True)


if __name__ == '__main__':
    unittest.main()
