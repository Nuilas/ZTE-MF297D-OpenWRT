"""Run the bundled MF297D first installer without assembling input filenames."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['prepare', 'recovery', 'verify-reset', 'nand'])
    parser.add_argument('--ready', type=Path, default=Path.home() / 'MF297D-ilk-kurulum')
    parser.add_argument('--router', default='192.168.1.1')
    parser.add_argument('--backup', action='store_true', help='Also save the complete stock backup')
    args = parser.parse_args()
    stock = Path(__file__).resolve().parent
    kit = stock.parent
    if args.step == 'prepare':
        checks = kit / 'INSTALL-SHA256SUMS'
        if not checks.is_file():
            parser.error('Use the extracted MF297D-Ilk-Kurulum.zip package.')
        for line in checks.read_text(encoding='utf-8').splitlines():
            digest, name = line.split('  ', 1)
            path = (kit / name).resolve()
            if not path.is_relative_to(kit.resolve()):
                parser.error('Invalid checksum path')
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                parser.error('Package checksum mismatch: ' + name)
        command = [sys.executable, str(stock / 'prepare_install.py'),
                   '--nand', str(kit / 'firmware/openwrt-mf297d-6.18.60-nss-nand.bin'),
                   '--ram', str(kit / 'firmware/openwrt-mf297d-6.18.60-nss-initramfs.itb'),
                   '--profile', str(kit / 'firmware/RAM-PROFILE.json'),
                   '--kexec', str(kit / 'tools/kexec-aarch64'),
                   '--router', args.router, '--out', str(args.ready)]
        if args.backup:
            command.append('--backup')
    else:
        flag = {'recovery': '--phase-a', 'verify-reset': '--verify-reset', 'nand': '--phase-b'}[args.step]
        command = [sys.executable, str(stock / 'install.py'), '--ready', str(args.ready), flag]
    subprocess.run(command, check=True)


if __name__ == '__main__':
    main()
