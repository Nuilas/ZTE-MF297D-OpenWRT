from pathlib import Path
import importlib.util,os,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nfc_i2c',ROOT/'nss/tools/enable-nfc-i2c.py')
fix=importlib.util.module_from_spec(spec);spec.loader.exec_module(fix)
sys.path.insert(0,str(ROOT/'tools'))
from inspect_fit import fdt
class NfcHardwareTests(unittest.TestCase):
 def test_append_is_idempotent(self):
  source=(ROOT/'nss/overlay/target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts').read_text().replace(fix.FRAGMENT,'')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'board.dts';p.write_text(source)
   self.assertTrue(fix.enable_file(p));once=p.read_bytes()
   self.assertFalse(fix.enable_file(p));self.assertEqual(once,p.read_bytes())
 def test_unknown_tree_unchanged(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'board.dts';p.write_text('/dts-v1/; / {};\n')
   before=p.read_bytes()
   with self.assertRaises(ValueError):fix.enable_file(p)
   self.assertEqual(before,p.read_bytes())
 def test_compiled_hardware_and_unchanged_boot_network(self):
  dtc=os.environ.get('DTC_BINARY') or shutil.which('dtc')
  if not dtc:self.skipTest('Set DTC_BINARY to validate compiled hardware trees')
  for rel in ['nss/overlay/target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts','dts/mf297d-native.dts']:
   with self.subTest(source=rel),tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp);source=tmp/'board.dts';binary=tmp/'board.dtb'
    source.write_text((ROOT/rel).read_text().replace(fix.FRAGMENT,''))
    def compile_tree():
     subprocess.run([dtc,'-I','dts','-O','dtb','-o',str(binary),str(source)],check=True,capture_output=True)
     return fdt(binary.read_bytes())
    before=compile_tree();fix.enable_file(source);after=compile_tree()
    bus=after['/soc@0/i2c@78b7000'];self.assertEqual(bus['status'],b'okay\0')
    self.assertNotIn('dmas',bus);self.assertNotIn('dma-names',bus)
    self.assertEqual(after['/aliases']['i2c0'],b'/soc@0/i2c@78b7000\0')
    pin=after['/soc@0/pinctrl@1000000/mf297d-nfc-i2c-pins']
    self.assertEqual(pin['pins'],b'gpio33\0gpio34\0');self.assertEqual(pin['function'],b'blsp2_i2c0\0')
    self.assertEqual(bus['pinctrl-0'],pin['phandle'])
    for path,props in before.items():
     if path in ['/aliases','/soc@0/i2c@78b7000']:continue
     self.assertEqual(props,after[path],path)
if __name__=='__main__':unittest.main()
