"""Accept stock rebuilds without pinning unrelated build bytes."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare_install import stock_defaults


class StockDefaults(unittest.TestCase):
    def image(self):
        image = bytearray(b'\xff' * 0x140000)
        image[:6] = b'\x7fELF\x01\x01'
        struct.pack_into('<H', image, 18, 40)
        entries = [b'bootargs=console=ttyMSM0,115200n8', b'bootcmd=bootipq']
        entries += [f'fixture{i}=value'.encode() for i in range(12)]
        data = b'\0'.join(entries) + b'\0\0'
        image[256:256 + len(data)] = data
        return image, entries

    def test_rebuild_bytes_need_not_match(self):
        image, entries = self.image()
        self.assertEqual(stock_defaults(bytes(image)), entries)
        image[0x80000:0x80010] = b'new build bytes!'
        self.assertEqual(stock_defaults(bytes(image)), entries)

    def test_non_arm_and_non_stock_defaults_rejected(self):
        image, _ = self.image()
        struct.pack_into('<H', image, 18, 183)
        with self.assertRaises(ValueError):
            stock_defaults(bytes(image))
        image, _ = self.image()
        image = image.replace(b'bootcmd=bootipq', b'bootcmd=invalid')
        with self.assertRaises(ValueError):
            stock_defaults(bytes(image))


if __name__ == '__main__':
    unittest.main()
