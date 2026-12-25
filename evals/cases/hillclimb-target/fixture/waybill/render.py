"""Draw a label as a grid of dots."""

WIDTH, HEIGHT = 400, 240


def checksum(text):
    total = 0
    for i, ch in enumerate(text):
        total = (total * 31 + ord(ch) * (i + 1)) % 9973
    return total


def label(parcel, zone):
    text = f"{parcel['id']}|{parcel['postcode']}|{zone}"
    seed = checksum(text)
    dots = []
    for y in range(HEIGHT):
        line = ""
        for x in range(WIDTH):
            line += "#" if (x * seed + y * 7 + checksum(text)) % 11 == 0 else " "
        dots.append(line)
    return "\n".join(dots)
