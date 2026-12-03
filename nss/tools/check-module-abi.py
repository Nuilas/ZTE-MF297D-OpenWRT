#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Reject stale MF297D kernel modules before packaging a firmware image.

The kernel version/vermagic alone does not describe struct module's layout.
Compare its ELF section size too, using the newly built in-tree QMI driver.
This is a sanity check, not a complete replacement for kernel symbol CRCs.
"""
import argparse
import json
from pathlib import Path
import struct


def module_info(path):
    data=path.read_bytes()
    if len(data)<64 or data[:6]!=b'\x7fELF\x02\x01':
        raise ValueError('Expected little-endian ELF64 module: '+str(path))
    if struct.unpack_from('<H',data,18)[0]!=183:
        raise ValueError('Expected AArch64 module: '+str(path))
    offset=struct.unpack_from('<Q',data,40)[0]
    stride,count,index=struct.unpack_from('<HHH',data,58)
    if stride<64 or not count or index>=count or offset+stride*count>len(data):
        raise ValueError('Invalid ELF section table: '+str(path))
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*stride) for i in range(count)]
    strings=sections[index]
    names=data[strings[4]:strings[4]+strings[5]]
    result={}
    for section in sections:
        name=names[section[0]:].split(b'\0',1)[0]
        if name==b'.gnu.linkonce.this_module':result['module_bytes']=section[5]
        if name==b'.modinfo':
            for item in data[section[4]:section[4]+section[5]].split(b'\0'):
                if item.startswith(b'vermagic='):
                    result['vermagic']=item[9:].decode('ascii')
    if not result.get('module_bytes') or not result.get('vermagic'):
        raise ValueError('Missing module ABI information: '+str(path))
    return result


def compare(reference,modules):
    expected=module_info(reference)
    mismatches=[]
    for path in modules:
        actual=module_info(path)
        if actual!=expected:mismatches.append({'file':str(path),'actual':actual})
    return {'reference':expected,'mismatched':mismatches}


def check(tree):
    target=tree/'build_dir/target-aarch64_cortex-a53_musl'
    reference=target/'linux-qualcommax_ipq50xx/linux-6.18.60/drivers/net/usb/qmi_wwan.ko'
    root=target/'root-qualcommax/lib/modules/6.18.60'
    modules=sorted(root.glob('*.ko'))
    if not reference.is_file() or not modules:
        raise ValueError('Built kernel/reference modules missing; finish the MF297D build first')
    result=compare(reference,modules)
    result['checked']=len(modules)
    if result['mismatched']:
        print(json.dumps(result,indent=2))
        raise ValueError('Stale kernel modules: clean/rebuild the affected packages before packaging firmware')
    print('MF297D module ABI: '+str(len(modules))+' modules match the built kernel reference')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree',type=Path)
    args=parser.parse_args()
    try:check(args.tree.resolve())
    except (ValueError,OSError) as error:raise SystemExit(str(error))
