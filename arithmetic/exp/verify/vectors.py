"""Generate lane-0-first input/reference pairs, eight pairs per line."""
import math
import random
import struct
from decimal import Decimal, localcontext

SEED = 0xE8F16


def value(bits):
    return struct.unpack(">e", bits.to_bytes(2, "big"))[0]


def encode(x):
    return int.from_bytes(struct.pack(">e", x), "big")


def reference(bits):
    x = value(bits)
    if math.isnan(x):
        return 0x7E00
    # Beyond these conservative bounds the rounded result is certain.
    if x > 12:
        return 0x7C00
    if x < -18:
        return 0
    y = math.exp(x)
    result = 0x7C00 if y >= 65520 else encode(y)

    # Guard against libm/double rounding by checking the rounding interval.
    # Use 65536 as the virtual next value above the largest finite half.
    with localcontext() as ctx:
        ctx.prec = 60
        exact = Decimal.from_float(x).exp()
        def midpoint(i):
            upper = 65536 if i == 0x7C00 else value(i)
            return Decimal.from_float((value(i - 1) + upper) / 2)
        if ((result and exact <= midpoint(result)) or
                (result < 0x7C00 and exact >= midpoint(result + 1))):
            raise ArithmeticError(f"Check rounding at {bits:04X}")
    return result


def vectors():
    yield [0, 0x8000, 1, 0x8001, 0x03FF, 0x83FF, 0x0400, 0x8400]
    yield [0x7C00, 0xFC00, 0x7E00, 0xFE01, 0x7C01, 0xFC01, 0x7BFF, 0xFBFF]
    yield list(map(encode, [1, -1, 0.001, -0.001, 11, 12, -16, -18]))
    for threshold in [65520, 2**-14 - 2**-25, 2**-25]:
        center = encode(math.log(threshold))
        yield list(range(center - 4, center + 4))
    codes = list(range(65536))
    random.Random(SEED).shuffle(codes)
    for i in range(0, len(codes), 8):
        yield codes[i:i + 8]


if __name__ == "__main__":
    with open("vectors.txt", "w") as out:
        for row in vectors():
            print(*(f"{x:04X} {reference(x):04X}" for x in row), file=out)
