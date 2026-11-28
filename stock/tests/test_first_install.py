"""Exercise the packaged entry point without connecting to a device."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'first_install.py'
spec = importlib.util.spec_from_file_location('first_install', SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class EntryPoint(unittest.TestCase):
    def test_prepare_and_corrupt_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'stock').mkdir()
            payload = root / 'payload'
            payload.write_bytes(b'firmware fixture')
            (root / 'INSTALL-SHA256SUMS').write_text(hashlib.sha256(payload.read_bytes()).hexdigest() + '  payload\n')
            with patch.object(module, '__file__', str(root / 'stock/first_install.py')):
                with patch.object(sys, 'argv', ['first_install.py', 'prepare']), patch.object(module.subprocess, 'run') as run:
                    module.main()
                    command = run.call_args.args[0]
                    self.assertNotIn('--backup', command)
                    self.assertEqual(Path(command[command.index('--kexec') + 1]), (root / 'tools/kexec-aarch64').resolve())
                with patch.object(sys, 'argv', ['first_install.py', 'prepare', '--backup']), patch.object(module.subprocess, 'run') as run:
                    module.main()
                    self.assertIn('--backup', run.call_args.args[0])
                payload.write_bytes(b'corrupted')
                with patch.object(sys, 'argv', ['first_install.py', 'prepare']), patch.object(module.subprocess, 'run') as run:
                    with self.assertRaises(SystemExit):
                        module.main()
                    run.assert_not_called()

    def test_explicit_steps(self):
        for step, flag in [('recovery', '--phase-a'), ('verify-reset', '--verify-reset'), ('nand', '--phase-b')]:
            with self.subTest(step=step), patch.object(sys, 'argv', ['first_install.py', step]), patch.object(module.subprocess, 'run') as run:
                module.main()
                self.assertEqual(run.call_args.args[0][-1], flag)


if __name__ == '__main__':
    unittest.main()
