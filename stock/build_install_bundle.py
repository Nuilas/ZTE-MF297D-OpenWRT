#!/usr/bin/env python3
"""Add persistent sysupgrade support to a generic first-install NAND bundle.

Developer packaging tool; runs on Linux with squashfs-tools and an ARM64
cross compiler. Never connects to a device or includes an owner's overlay.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import tarfile
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nand', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cc', default='aarch64-linux-gnu-gcc')
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location('enable_sysupgrade', source/'nss/tools/enable-sysupgrade.py')
    enable = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(enable)
    with tempfile.TemporaryDirectory(prefix='mf297d-install-root-') as directory:
        work = Path(directory)
        with tarfile.open(args.nand) as archive:
            expected = {'mf297d-nand/' + n for n in ['kernel.bin', 'rootfs.bin', 'NAND-MANIFEST.json']}
            members = archive.getmembers()
            if len(members) != 3 or {m.name for m in members} != expected or not all(m.isfile() for m in members):
                raise ValueError('Unexpected NAND bundle')
            for member in members:
                (work/Path(member.name).name).write_bytes(archive.extractfile(member).read())
        manifest = json.loads((work/'NAND-MANIFEST.json').read_text())
        for name in ['kernel.bin', 'rootfs.bin']:
            data = (work/name).read_bytes()
            assert len(data) == manifest['files'][name]['bytes']
            assert hashlib.sha256(data).hexdigest() == manifest['files'][name]['sha256']
        root = work/'root'
        subprocess.run(['unsquashfs', '-d', str(root), str(work/'rootfs.bin')], check=True)
        platform = root/'lib/upgrade/platform.sh'
        platform.write_text(enable.patch_platform(platform.read_text()), encoding='utf-8')
        hook = root/'lib/upgrade/mf297d.sh'
        shutil.copyfile(source/'nss/overlay/files/lib/upgrade/mf297d.sh', hook)
        shutil.copyfile(source/'nss/overlay/files/etc/mf297d-sysupgrade-version', root/'etc/mf297d-sysupgrade-version')
        guard = root/'usr/libexec/mf297d-upgrade-guard'
        guard.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([args.cc, '-static', '-Os', '-s', '-Wall', '-Wextra', '-Werror', '-Wno-misleading-indentation', str(source/'nss/src/upgrade_guard.c'), '-o', str(guard)], check=True)
        guard.chmod(0o755)
        for script in [platform, hook]:
            script.chmod(0o644)
            subprocess.run(['sh', '-n', str(script)], check=True)
        raw = work/'new-root.squashfs'
        subprocess.run(['mksquashfs', str(root), str(raw), '-noappend', '-all-root', '-no-xattrs', '-comp', 'xz', '-b', '256k', '-nopad'], check=True)
        data = raw.read_bytes()
        data = data.ljust((len(data)+4095)//4096*4096, b'\0')
        (work/'rootfs.bin').write_bytes(data)
        manifest['files']['rootfs.bin'] = {'bytes':len(data), 'sha256':hashlib.sha256(data).hexdigest()}
        manifest['sysupgrade_ready_after_first_install'] = True
        manifest['boot_schema'] = 'fit-v1'
        # A NAND bundle remains distinct from the LuCI sysupgrade format.
        manifest['sysupgrade_compatible'] = False
        (work/'NAND-MANIFEST.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(args.out, 'w', format=tarfile.USTAR_FORMAT) as archive:
            for name in ['kernel.bin', 'rootfs.bin', 'NAND-MANIFEST.json']:
                archive.add(work/name, arcname='mf297d-nand/'+name)
        print('First-install rootfs includes persistent sysupgrade support:', args.out)


if __name__ == '__main__':
    main()
