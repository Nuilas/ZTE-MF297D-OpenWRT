# MF297D NFC hardware support

The stock board routes the NTAG 5 NFC chip at address `0x54` through QUP
`i2c@78b7000`, GPIO33/SCL and GPIO34/SDA. Earlier project DTS files left this
controller disabled and omitted its pin configuration. Installing the LuCI
application and i2c-tools alone consequently produced no `/dev/i2c-0`.

`nss/build.sh` now enables the controller and its stock pin routing. The
`i2c0` alias keeps its device number stable. Small NFC transfers use PIO rather
than the unused BAM DMA channels. The kernel needs `CONFIG_I2C_QUP=y` and
`CONFIG_I2C_CHARDEV=y`; both are present in the verified current build.

Keep `luci-app-mf297d-nfc` and `i2c-tools` selected in your own build. Existing
build trees receive the hardware fix by updating this repository and running
the normal build command. A new firmware build and installation are needed
for the corrected QUP DTS to run. Existing release images are unchanged.

## Validation and limits

On the user's MF297D, the stock pin routing was independently tested using a
temporary GPIO I2C adapter. The chip acknowledged, its capability container
read `e1 40 80 09`, and the existing 1 KiB tag memory was backed up privately.
The supplied application wrote Wi-Fi data and reported ONLINE. The user
confirmed that a phone displayed the Wi-Fi connection prompt.

The already installed firmware uses a kernel-identity-guarded GPIO fallback
startup service as a compatibility fix. That is separate from the QUP DTS
change. The QUP controller change is checked by compiling and inspecting the
DTB; a reboot with the new QUP firmware has not yet been validated. These are
different validation levels and should not be treated as equivalent.

The third-party NFC application is a one-shot writer. A service status of
`active with no instances` alone does not mean the chip is offline. Check its
hardware status and a real tag read. Tag memory and wireless credentials are
private and must not be included in public source or release files.
