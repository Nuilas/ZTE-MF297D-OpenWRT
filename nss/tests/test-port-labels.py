#!/usr/bin/env python3
"""Exercise upgrading a legacy DTS without overwriting its other properties."""
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile

integration=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(integration.parent/'tools'))
from inspect_fit import fdt
spec=importlib.util.spec_from_file_location('port_labels',integration/'tools/fix-port-labels.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
source=integration/'overlay/target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts'
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    dest=root/'target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts'
    dest.parent.mkdir(parents=True)
    correct=source.read_text()
    legacy=correct
    for port,label in ((2,'lan3'),(4,'lan1')):
        legacy=re.sub(rf'(ethernet-port@{port}\s*\{{[^}}]*?label\s*=\s*)"[^"]+"',rf'\1"{label}"',legacy)
    dest.write_text(legacy)
    module.fix(root)
    first=dest.read_bytes()
    module.fix(root)
    assert dest.read_bytes()==first,'Repeated build changed the DTS again'
    expected=root/'expected.dts';expected.write_text(correct)
    def compile(path):
        return fdt(subprocess.run(['dtc','-I','dts','-O','dtb',str(path)],check=True,capture_output=True).stdout)
    assert compile(expected)==compile(dest),'Properties outside the port labels were altered'
    malformed=dest.read_text().replace('ethernet-port@3 {','ethernet-port@33 {')
    dest.write_text(malformed)
    try:module.fix(root)
    except SystemExit:pass
    else:raise AssertionError('Unsupported switch layout was accepted')
    assert dest.read_text()==malformed,'Failed update partially rewrote the DTS'
print('PASS: legacy labels, DTB equivalence, idempotence, and unsupported-layout refusal')
