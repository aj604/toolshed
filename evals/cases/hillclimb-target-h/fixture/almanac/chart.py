"""One day's tide as an SVG curve."""

WIDTH, HEIGHT = 720, 160
TOP_M = 12


def at(minute, metres):
    return minute / 1440 * WIDTH, HEIGHT - metres / TOP_M * HEIGHT


def svg(readings):
    marks = []
    for minute, metres in readings:
        x, y = at(minute, metres)
        marks.append(f'<circle class="reading" cx="{x}" cy="{y}" r="1.5" fill="#0b4f6c" stroke="none" />')
    return f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img">\n' + "\n".join(marks) + "\n</svg>"
