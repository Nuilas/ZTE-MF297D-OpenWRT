#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Apply the MF297D QMAP data-path patch to uqmi and any image override.

Preflight all inputs before writing. Unsupported source revisions fail closed;
re-running this tool on the same revision is safe. No router commands are run.
"""
import argparse
from pathlib import Path
import re
import shutil

INTEGRATION = Path(__file__).resolve().parents[1]


def patch_hunks(patch):
    hunks = []
    for line in patch.splitlines(keepends=True):
        if line.startswith('@@ '):
            hunks.append([[], []])
        elif hunks and line[:1] in (' ', '+', '-'):
            if line[0] != '+':
                hunks[-1][0].append(line[1:])
            if line[0] != '-':
                hunks[-1][1].append(line[1:])
    if not hunks:
        raise ValueError('Empty QMAP patch')
    return [(''.join(old), ''.join(new)) for old, new in hunks]


def transform(text):
    hunks = patch_hunks((INTEGRATION/'patches/uqmi-qmap.patch').read_text(encoding='utf-8'))
    # A partially applied or different QMAP patch must never be silently accepted.
    if all(text.count(new) == 1 for _, new in hunks):
        return text
    if 'proto_config_add_boolean qmap' in text:
        raise ValueError('Different/partial QMAP implementation; restore the uqmi source first')
    for old, new in hunks:
        if text.count(old) != 1:
            raise ValueError('Unsupported uqmi source: QMAP patch context does not match uniquely')
        text = text.replace(old, new, 1)
    return text


def network_defaults(text):
    """Only fill absent options in the existing named LTE QMI section."""
    sections = re.split(r'(?=^config\s)', text, flags=re.M)
    for index, section in enumerate(sections):
        if not re.match(r"config\s+interface\s+['\"]?lte['\"]?\s*(?:\n|$)", section):
            continue
        if not re.search(r"^\s*option\s+proto\s+['\"]?qmi['\"]?\s*$", section, re.M):
            continue
        for key, value in [('qmap', '1'), ('mux_id', '1'), ('dl_max_size', '16384'), ('dl_max_count', '32')]:
            if not re.search(r'^\s*option\s+' + key + r'\s', section, re.M):
                section = section.rstrip() + f"\n\toption {key} '{value}'\n"
        sections[index] = section
    return ''.join(sections)


def enable(tree):
    package = tree/'package/network/utils/uqmi/files/lib/netifd/proto/qmi.sh'
    override = tree/'files/lib/netifd/proto/qmi.sh'
    if not package.is_file():
        raise ValueError('uqmi protocol source missing: ' + str(package))
    updates = []
    for path in (package, override):
        if path.is_file():
            try:
                updates.append((path, transform(path.read_text(encoding='utf-8'))))
            except ValueError as error:
                raise ValueError(str(path) + ': ' + str(error)) from error
    network = tree/'files/etc/config/network'
    if network.is_file():
        updates.append((network, network_defaults(network.read_text(encoding='utf-8'))))
    # All source checks succeeded; write only now. Never touch watchdog files.
    for path, content in updates:
        path.write_text(content, encoding='utf-8', newline='\n')
    for name in ('etc/uci-defaults/97-mf297d-qmap',):
        dest = tree/'files'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(INTEGRATION/'overlay/files'/name, dest)
        dest.chmod(0o755)
    print('MF297D QMAP: uqmi data aggregation integrated; watchdog unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    args = parser.parse_args()
    enable(args.tree.resolve())
