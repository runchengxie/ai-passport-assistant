"""Bounded RGB565 frame encoding and placement inside the existing assets partition."""
OFFSET = 0x200000
PARTITION_SIZE = 0x4a0000


def encode_values(pixels, width):
    output = bytearray()
    i = 0
    while i < len(pixels):
        count = 1
        while i + count < len(pixels) and count < 128 and pixels[i + count] == pixels[i]:
            count += 1
        if count >= 3:
            output.append(0x80 | (count - 1))
            output.extend(int(pixels[i]).to_bytes(width, 'little'))
            i += count
        else:
            begin = i
            i += count
            while i < len(pixels) and i - begin < 128:
                if i + 2 < len(pixels) and pixels[i] == pixels[i + 1] == pixels[i + 2]:
                    break
                i += 1
            output.append(i - begin - 1)
            for pixel in pixels[begin:i]:
                output.extend(int(pixel).to_bytes(width, 'little'))
    return bytes(output)


def encode_pixels(pixels):
    return encode_values(pixels, 2)


def encode_alpha_frame(rgba):
    if not rgba or len(rgba) % 4:
        raise ValueError('Unaligned RGBA frame')
    colors = [(((rgba[i] >> 3) << 11) | ((rgba[i+1] >> 2) << 5) | (rgba[i+2] >> 3)) if rgba[i+3] else 0 for i in range(0,len(rgba),4)]
    color_data = encode_pixels(colors)
    return len(color_data).to_bytes(4,'little') + color_data + encode_values(rgba[3::4],1)


def combine_assets(base, pack, *, compact=False):
    if compact:
        import struct
        if len(base) < 12:
            raise ValueError('Missing base assets header')
        files, _, stored_length = struct.unpack_from('<III', base)
        if stored_length != len(base) - 12 or not files or files > stored_length // 44:
            raise ValueError('Invalid base assets length or file table')
        if len(pack) < 32 or pack[:8] != b'WHALE02\0' or int.from_bytes(pack[16:20], 'little') != len(pack):
            raise ValueError('Invalid companion pack header or length')
        offset = (len(base) + 16 + 4095) & ~4095
        if offset > PARTITION_SIZE or len(pack) > PARTITION_SIZE - offset:
            raise ValueError('Compact companion assets exceed the partition')
        locator = struct.pack('<8sII', b'WLOC01\0\0', offset, len(pack))
        return base + locator + bytes([0xff]) * (offset - len(base) - len(locator)) + pack
    if len(base) > OFFSET or len(pack) > PARTITION_SIZE - OFFSET:
        raise ValueError('Companion assets overlap base assets or exceed the partition')
    return base + bytes([0xff]) * (OFFSET - len(base)) + pack
