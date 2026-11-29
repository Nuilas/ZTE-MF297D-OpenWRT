#!/usr/bin/env python3
"""Match MF297D DSA netdevice names to the enclosure LAN labels."""
import argparse
from pathlib import Path
import re

def fix(tree):
    source=tree/'target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts'
    text=source.read_text(encoding='utf-8')
    for port,label in ((2,'lan1'),(3,'lan2'),(4,'lan3'),(5,'wan')):
        pattern=rf'(ethernet-port@{port}\s*\{{[^}}]*?label\s*=\s*)"[^"]+"'
        text,count=re.subn(pattern,rf'\1"{label}"',text)
        if count!=1:
            raise SystemExit(f'Unexpected MF297D switch port {port}; DTS left unchanged')
    source.write_text(text,encoding='utf-8',newline='\n')
    print('MF297D labels: physical LAN1=p2, LAN2=p3, LAN3=p4, WAN=p5')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tree',type=Path)
    fix(p.parse_args().tree.resolve())
