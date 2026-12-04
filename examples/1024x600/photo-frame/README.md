# Photo Frame (1024×600)

The [Photo Frame](../../480x480/photo-frame/README.md) on the 1024×600 screen of the STM32H7_CORE:
the same code. The photos are LVGL images of 1024×600 in RGB565, about 1.2 MB each, in
`/sd/photos` on the SD card:

- from a phone, with **Options → Add photos**: the page on the phone lets you move, zoom and turn
  each photo in a frame of the shape of this display, and sends them to the board through its
  Copper and Code Link companion (V13LINK firmware);
- from a PC, with `python examples/480x480/photo-frame/convert_photos.py PHOTOS --output photos
  --size 1024x600`, then copied to the card.

Everything else is as in the [480×480 Photo Frame](../../480x480/photo-frame/README.md).

Checked in the simulator, not on a board.
