"""Bounded RGB565 frame encoding and placement inside the existing assets partition."""
OFFSET = 0x200000
PARTITION_SIZE = 0x4a0000


def encode_pixels(pixels):
    output = bytearray()
    i = 0
    while i < len(pixels):
        count = 1
        while i + count < len(pixels) and count < 128 and pixels[i + count] == pixels[i]:
            count += 1
        if count >= 3:
            output.append(0x80 | (count - 1))
            output.extend(int(pixels[i]).to_bytes(2, 'little'))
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
                output.extend(int(pixel).to_bytes(2, 'little'))
    return bytes(output)


def combine_assets(base, pack):
    if len(base) > OFFSET or len(pack) > PARTITION_SIZE - OFFSET:
        raise ValueError('Companion assets overlap base assets or exceed the partition')
    return base + bytes([0xff]) * (OFFSET - len(base)) + pack
