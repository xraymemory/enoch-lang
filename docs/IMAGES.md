# Native raster images

`std/platform/image` provides pure Enoch encoders and decoders for PNG, GIF, BMP, baseline JPEG and PPM. The codecs consume and return byte strings. The native library needs no image service, external executable or linked codec. File selection and transport remain with the caller.

```enoch
Ђ "std/platform/image"

►() § ●==0||●==1{
 bg←imageSolid(8,4,rgb(20,60,120))
 tile←imageSolid(3,2,RGBA(240,180,30,128))
 painted←imageDraw(bg,tile,2,1,■)
 smaller←imageThumbnail(painted,4,4)
 encoded←imageEncode(smaller,"png")
 △ ¬encoded.ok{★(encoded.error);→ 1}
 decoded←imageDecode(encoded.data)
 △ ¬decoded.ok||decoded.pixels!=smaller.pixels{→ 1}
 ★(ς(decoded.width)+"x"+ς(decoded.height))
}
```

The example prints `4x2`. `imageDecode(raw)` detects a format by its signature. `imageEncode(img,format)` accepts `png`, `gif`, `bmp`, `bmp24`, `jpeg`, `jpg` and `ppm`. The default JPEG quality is 90. Encoders return an `Outcome`. Decoders return an `Image` with `ok`, `error`, `width`, `height` and `pixels`. Failures carry no partial raster.

## Pixels and transformations

Each successful image stores exactly `4*width*height` bytes in red, green, blue, alpha order with the top-left pixel first, no row padding and straight alpha. Each channel is 0–255. The opacity of `rgb(r,g,b)` is 255. `rgbaTransparent()` is transparent black.

| Operation | Behavior |
|---|---|
| `imageFromRGBA(w,h,pixels)`, `imageFromRGB` and `imageFromGray` | Check the input dimensions and byte count. RGB and gray input acquire full opacity. |
| `imageSolid(w,h,c)`, `imageAt(img,x,y)`, `imageSet(img,x,y,c)` | Fill, read or replace a pixel. Reads outside the raster return transparent black. Invalid writes fail. |
| `imageChannel(img,k)`, `imageFromChannels(w,h,r,g,b,a)` | Split or combine byte planes. Indices 0–3 select RGBA. Index 4 returns luma. |
| `imageRGBBytes(img)` | Pack RGB bytes and discard alpha. |
| `imageCrop(img,x,y,w,h)` | Require a rectangle contained in the source. |
| `imageResize(img,w,h,linear)` | Center-sampled nearest neighbor or two-pass bilinear interpolation with alpha weighting. |
| `imageThumbnail(img,maxWidth,maxHeight)` | Preserve the aspect ratio up to integer rounding and never enlarge the input. |
| `imageRotate(img,turns)`, `imageFlip(img,horizontal)` | Clockwise quarter turns, including negative counts, or horizontal/vertical reflection. |
| `imageDraw(bg,fg,x,y,blend)` | Clip the layer to the destination and either copy pixels or perform source-over compositing. |
| `imageFillRect(img,x,y,w,h,c)` | Replace the intersection with a solid color. |
| `imageGray(img)`, `imageInvert(img)` | Convert RGB channels while retaining alpha. |
| `imageConvolve(img,ImageKernel(weights,divisor,bias))` | Apply a 3×3 integer kernel to RGB with replicated edges and unchanged center alpha. Divide toward zero, add the bias and clamp. |
| `rgbaOver(bg,fg)`, `rgbaPremultiply(c)`, `rgbaStraight(c)` | Integer source-over and alpha conversions with rounding. |

Transformations return new immutable values. They operate on the stored channel values. There is no color-profile conversion, gamma linearization, metadata preservation or automatic EXIF orientation.

## Codec profiles

### PNG

The [PNG implementation](../std/platform/imagepng.en) uses native [zlib and DEFLATE](../std/platform/compresswrap.en). It supports the standard grayscale, RGB, indexed, grayscale-alpha and RGBA combinations from the [PNG specification](https://www.w3.org/TR/png-3/), including packed 1-, 2- and 4-bit samples, 8-bit and 16-bit components, all five filters, palette alpha, transparent keys, split contiguous IDAT chunks and Adam7 interlacing.

The decoder validates chunk names, sizes and CRCs, critical ordering, zlib integrity, expected decompressed size, row filter values and palette indices. A 16-bit color key is compared before quantizing the sample to its high byte. Unknown critical chunks and APNG extensions fail. Other ancillary metadata is skipped after structural and CRC checks.

`pngEncode(img)` writes non-interlaced RGBA8. `pngEncodeAs(img,method,interlaced)` can request a specific filter from 0 through 4 or `-1` to minimize the absolute signed residuals on each row. `pngDecode(raw)` restores RGBA8.

### BMP

`bmpEncode(img)` writes a 32-bit sRGB V4 bitmap with explicit RGBA masks. `bmpEncode24(img)` writes bottom-up padded BGR rows with a BITMAPINFOHEADER and discards alpha. `bmpDecode(raw)` accepts 12-, 40-, 52-, 56-, 108- and 124-byte DIB headers within its supported profiles.

The decoder handles 1-, 4- and 8-bit palettes, RGB555, packed 16- and 32-bit contiguous nonoverlapping bitfields, 24-bit BGR, opaque 32-bit BGRX and top-down or bottom-up uncompressed rows. Bottom-up [RLE4 and RLE8](https://learn.microsoft.com/en-us/windows/win32/gdi/bitmap-compression) include encoded runs, absolute blocks, row ends and deltas. Skipped pixels use palette index zero. The declared file size must equal the supplied byte count. Embedded JPEG/PNG data and color-profile processing are unsupported. See the [bitmap header reference](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/ns-wingdi-bitmapinfoheader).

### GIF

`gifDecode(raw)` reads the first displayed frame after validating the whole animation. `gifDecodeAll(raw)` returns a `GifAnimation` with logical dimensions, loop count and composited frames. Each `GifFrame` includes its full displayed image, source rectangle, centisecond delay and disposal mode. The decoder supports global and local tables, [GIF87a and GIF89a](https://www.w3.org/Graphics/GIF/spec-gif89a.txt), native 2–8-bit [LZW](../std/platform/compresslzw.en), interlacing, transparency, repeat extensions and disposal modes 0 through 3. Plain-text rendering blocks fail.

`gifEncode(img)` writes a still. `gifEncodeFrames(images,delays,loops,interlaced)` uses full-canvas frames, independent local palettes and restore-to-background disposal. Delays are centiseconds. A loop value of `-1` omits the extension, `0` requests indefinite replay and positive values are stored as the extension count. The encoder treats alpha values below 128 as transparent and all others as opaque. Up to 256 resulting colors are exact. Larger palettes use a deterministic 6×6×6 color cube with a separate transparent entry. Fully transparent pixels decode as transparent black.

### JPEG

`jpegEncode(img,quality)` writes a single baseline 8-bit interleaved 4:4:4 YCbCr scan. `jpegEncodeAs(img,quality,true)` writes grayscale. Quality is 1 through 100. The encoder discards alpha, applies a separable fixed-point DCT, a frequency-dependent quantizer and canonical Huffman codes described in its DHT. Quality 100 uses unit quantization steps and remains lossy.

`jpegDecode(raw)` supports the [ITU-T T.81 baseline Huffman process](https://www.w3.org/Graphics/JPEG/itu-t81.pdf) with one complete sequential scan, one or three components, 8-bit quantizers, byte stuffing and restart intervals. It handles grayscale, direct RGB and YCbCr including common 4:4:4, 4:2:2 and 4:2:0 sampling. Lower-resolution components are expanded by nearest sample replication. Output can differ from a decoder using chroma interpolation or another inverse-DCT rounding method. Progressive, arithmetic-coded, lossless, CMYK/YCCK and separated multi-scan JPEG are unsupported. A stream must end at EOI.

### PPM and header inspection

`ppmEncode(img)` writes binary P6 RGB8, dropping alpha. `ppmDecode(raw)` accepts the [native PPM reader's](../std/py/imageppm.en) P3 and P6 profiles. Binary P6 with maxval 255 uses the raster bounds below. Other PPM paths accept up to 65,536 channel samples. The [header readers](../std/py/image.en) also inspect WebP and progressive JPEG metadata. A header match alone does not imply a supported pixel decode.

## Bounds and evidence

- Width and height are each 1 through 8,192. The total area may not exceed 8,294,400 pixels. Encoded input and output are bounded at 32 MiB.
- PNG permits at most 4,096 chunks. Its inflated scan data, including filter bytes and all passes, must fit 32 MiB before raster allocation.
- GIF permits up to 256 frames with at most 8,294,400 displayed pixels **in total**. The GIF block limit is 65,536 with at most 262,144 data sub-blocks per chain.
- BMP RLE accepts at most 262,144 commands. JPEG accepts at most 4,096 marker segments before a scan and at most ten 8×8 sample blocks per MCU.
- These are payload and structural limits. Simultaneously live source, output and temporary buffers can occupy more memory.

```sh
bin/enochc verify std/platform/image.en
bin/enochc build tests/platform-image-raster.en --keep-all -o build/image-raster
build/image-raster
bin/enochc build tests/platform-image-jpeg.en --keep-all -o build/image-jpeg
build/image-jpeg
```

The umbrella closure verified 345 functions, 3,509 obligations, 316 consistency checks and 32 closed tests. The [raster regression](../tests/platform-image-raster.en) exercises transforms, palette and bitfield BMP, RLE, PNG filters, Adam7, GIF compositing and malformed inputs. The [JPEG regression](../tests/platform-image-jpeg.en) covers 24 edge-size grayscale/color scans, seven quality settings, a separate hand-built restart fixture and malformed entropy.

The optional [interoperability test](../tests/platform-image-interop.en) takes an explicit absolute path to a separately installed FFmpeg executable. It passes only generated synthetic test pixels through pipes. No external decoder is needed for the library or either ordinary regression.

```sh
bin/enochc build tests/platform-image-interop.en --keep-all -o build/image-interop
build/image-interop /absolute/path/to/ffmpeg
```

Independent decoding checks exact RGBA agreement for the selected lossless fixtures and at most five channel levels of error for the selected quality-100 JPEG samples. In the other direction, independent 4:2:0, 4:2:2 and 4:4:4 JPEG streams are checked against the decoder's sampling grids with an allowance of four component levels. The observed tolerances apply to those fixtures. They are not global bounds on compression error or a complete format-conformance proof.
