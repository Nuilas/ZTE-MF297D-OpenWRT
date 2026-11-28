#!/usr/bin/env python3
"""Offline regression check for the stock -> ARM64 CPU handoff."""
from pathlib import Path
import argparse, re, sys

ROOT = Path(__file__).resolve().parents[1]


def check_source():
    text = (ROOT / 'images.py').read_text(encoding='utf-8')
    if "maxcpus=1 nr_cpus=1" not in text:
        raise AssertionError('stock/images.py must retain maxcpus=1 and nr_cpus=1')


def check_dtb(path):
    sys.path.insert(0, str(ROOT.parent / 'tools'))
    from inspect_fit import fdt
    tree = fdt(Path(path).read_bytes())
    args = tree['/chosen']['bootargs'].rstrip(b'\0').decode()
    if not re.search(r'(^| )maxcpus=1( |$)', args):
        raise AssertionError('DTB is missing maxcpus=1')
    if not re.search(r'(^| )nr_cpus=1( |$)', args):
        raise AssertionError('DTB is missing nr_cpus=1')
    return args


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dtb', type=Path)
    a = p.parse_args()
    check_source()
    result = {'source_bootargs': True}
    if a.dtb:
        result['dtb_bootargs'] = check_dtb(a.dtb)
    print(result)


if __name__ == '__main__':
    main()
