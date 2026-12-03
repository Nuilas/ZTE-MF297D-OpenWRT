#!/usr/bin/env python3
from pathlib import Path
import importlib.util
import struct
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('abi',Path(__file__).resolve().parents[1]/'tools/check-module-abi.py')
abi=importlib.util.module_from_spec(spec);spec.loader.exec_module(abi)


def elf(size=1088,vermagic='6.18.60 SMP mod_unload aarch64'):
    names=b'\0.shstrtab\0.gnu.linkonce.this_module\0.modinfo\0'
    info=b'vermagic='+vermagic.encode()+b'\0'
    data=bytearray(64+4*64)
    data[:6]=b'\x7fELF\x02\x01'
    struct.pack_into('<H',data,18,183)
    struct.pack_into('<Q',data,40,64)
    struct.pack_into('<HHH',data,58,64,4,1)
    at=len(data);data+=names
    struct.pack_into('<IIQQQQIIQQ',data,64+64,1,3,0,0,at,len(names),0,0,1,0)
    at=len(data);data+=bytes(size)
    struct.pack_into('<IIQQQQIIQQ',data,64+128,names.index(b'.gnu'),1,0,0,at,size,0,0,64,0)
    at=len(data);data+=info
    struct.pack_into('<IIQQQQIIQQ',data,64+192,names.index(b'.modinfo'),1,0,0,at,len(info),0,0,1,0)
    return data


class ModuleABI(unittest.TestCase):
    def compare(self,other):
        with tempfile.TemporaryDirectory() as temp:
            ref=Path(temp)/'reference.ko';ref.write_bytes(elf())
            module=Path(temp)/'module.ko';module.write_bytes(other)
            return abi.compare(ref,[module])

    def test_matching(self):self.assertEqual(self.compare(elf())['mismatched'],[])
    def test_same_vermagic_different_layout(self):
        self.assertEqual(len(self.compare(elf(size=704))['mismatched']),1)
    def test_wrong_vermagic(self):
        self.assertEqual(len(self.compare(elf(vermagic='other'))['mismatched']),1)
    def test_invalid_elf(self):
        with self.assertRaises(ValueError):self.compare(b'not an ELF')
    def test_truncated_elf(self):
        with self.assertRaises(ValueError):self.compare(elf()[:75])


if __name__=='__main__':unittest.main()
