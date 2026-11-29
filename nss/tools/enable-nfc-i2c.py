#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Enable the MF297D stock NFC QUP controller on GPIO33/SCL and GPIO34/SDA."""
from pathlib import Path
import argparse
FRAGMENT='''
// MF297D NFC I2C: stock board pin routing; PIO avoids unnecessary BAM DMA.
&{/soc@0/pinctrl@1000000} {
	mf297d_nfc_i2c_pins: mf297d-nfc-i2c-pins {
		pins = "gpio33", "gpio34";
		function = "blsp2_i2c0";
		drive-strength = <8>;
		bias-disable;
	};
};

&{/soc@0/i2c@78b7000} {
	status = "okay";
	pinctrl-names = "default";
	pinctrl-0 = <&mf297d_nfc_i2c_pins>;
	/delete-property/ dmas;
	/delete-property/ dma-names;
};

/ {
	aliases {
		i2c0 = "/soc@0/i2c@78b7000";
	};
};
'''
def enable_file(path):
 text=path.read_text(encoding='utf-8')
 if FRAGMENT in text:return False
 if '// MF297D NFC I2C:' in text:raise ValueError('Different NFC fragment already exists: '+str(path))
 if 'i2c@78b7000 {' not in text or 'pinctrl@1000000 {' not in text:raise ValueError('Unexpected MF297D hardware tree: '+str(path))
 path.write_text(text.rstrip()+'\n'+FRAGMENT,encoding='utf-8',newline='\n')
 return True
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('tree',type=Path);a=p.parse_args()
 enable_file(a.tree.resolve()/'target/linux/qualcommax/dts/ipq5018-zte-mf297d.dts')
 print('MF297D NFC: QUP I2C0 enabled, SCL=GPIO33 SDA=GPIO34, PIO transfers')
if __name__=='__main__':main()
