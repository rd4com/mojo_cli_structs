"""Builds the hand logo: an arm, a hand, a bag, the tree of commands in it.

    python3 build_logo.py

It writes `generated_logo.svg` beside this file: the picture the README shows.

Every size and colour is a name below: change one, run again.
Each part of the picture is one function, in the order it is painted.
"""

from pathlib import Path

HERE = Path(__file__).parent
BUILT = HERE / "generated_logo.svg"

# The tile.
SIZE = 128
CORNER = 28
MIDDLE = 64  # the arm, the hand and the bag are centred on this x

# The colours, each with one use.
NIGHT = "#182033"  # the tile, and the lines drawn on a light part
SAND = "#e6cfa0"  # the bag
GOLD = "#c9a96b"  # the handle, the bracelet
STONE = "#aab6cc"  # the arm
STONE_LIGHT = "#bcc7da"  # the hand
ORANGE = "#ff7a33"  # what runs: the commands, and the rosette

# The bag: a body wider at its base.
BAG_TOP = 72
BAG_BASE = 106
BAG_HALF_TOP = 28
BAG_HALF_BASE = 34
BAG_ROUND = 8  # the outline's width, which rounds the corners

# The handle: one arch above the bag.
HANDLE_HALF = 24
HANDLE_PULL = 36  # the y the arch is pulled toward: smaller is taller
HANDLE_WIDTH = 6

# The arm, coming down from the top of the tile.
ARM_HALF = 9
ARM_END = 38

# The bracelet, and its rosette.
BRACELET_HALF = 12
BRACELET_TOP = 19
BRACELET_HEIGHT = 8
BRACELET_ROUND = 2.5
ROSETTE = 2.4

# The hand, closed on the handle.
HAND_HALF = 14
HAND_TOP = 33
HAND_HEIGHT = 20
HAND_ROUND = 8
FINGER_STEP = 7  # from one line between fingers to the next
FINGER_TOP = 43
FINGER_END = 52.5
FINGER_WIDTH = 1.8

# The tree in the bag: one command, then a scope with two commands.
TREE_LEFT = 42
TREE_TOP = 74
TREE_ROWS = [79, 90, 101]  # the y of each command
TREE_INDENT = 17  # from a scope's line to the line of the scope inside
TREE_BRANCH = 11  # the length of the line toward a command
TREE_GAP = 6  # from the end of that line to the command
TREE_WIDTH = 3.5

# A command: a triangle pointing right.
COMMAND_LENGTH = 8
COMMAND_HALF = 3.5
COMMAND_ROUND = 3


def n(value: float) -> str:
    """A number as SVG text: 64 and not 64.0, 52.5 kept."""
    return str(int(value)) if value == int(value) else str(value)


def tile() -> list[str]:
    return [
        "  <!-- the tile: a night sky -->",
        f'  <rect width="{SIZE}" height="{SIZE}" rx="{CORNER}" fill="{NIGHT}"/>',
    ]


def handle() -> list[str]:
    left, right = MIDDLE - HANDLE_HALF, MIDDLE + HANDLE_HALF
    return [
        "  <!-- the handle: one arch, from corner to corner -->",
        f'  <path d="M{n(left)} {BAG_TOP} C{n(left)} {HANDLE_PULL}, {n(right)} {HANDLE_PULL}, {n(right)} {BAG_TOP}"',
        f'        fill="none" stroke="{GOLD}" stroke-width="{HANDLE_WIDTH}" stroke-linecap="round"/>',
    ]


def arm() -> list[str]:
    return [
        "  <!-- the arm, coming down, in stone -->",
        f'  <rect x="{n(MIDDLE - ARM_HALF)}" y="0" width="{n(2 * ARM_HALF)}" height="{ARM_END}" fill="{STONE}"/>',
    ]


def bracelet() -> list[str]:
    centre = BRACELET_TOP + BRACELET_HEIGHT / 2
    return [
        "  <!-- the bracelet, and its rosette -->",
        f'  <rect x="{n(MIDDLE - BRACELET_HALF)}" y="{BRACELET_TOP}" width="{n(2 * BRACELET_HALF)}"'
        f' height="{BRACELET_HEIGHT}" rx="{BRACELET_ROUND}" fill="{GOLD}"/>',
        f'  <circle cx="{MIDDLE}" cy="{n(centre)}" r="{ROSETTE}" fill="{ORANGE}"/>',
    ]


def hand() -> list[str]:
    lines = [
        "  <!-- the hand, closed on the handle -->",
        f'  <rect x="{n(MIDDLE - HAND_HALF)}" y="{HAND_TOP}" width="{n(2 * HAND_HALF)}"'
        f' height="{HAND_HEIGHT}" rx="{HAND_ROUND}" fill="{STONE_LIGHT}"/>',
        f'  <g stroke="{NIGHT}" stroke-width="{FINGER_WIDTH}" stroke-linecap="round">',
    ]
    for step in [-1, 0, 1]:
        lines.append(f'    <path d="M{n(MIDDLE + step * FINGER_STEP)} {FINGER_TOP} V{FINGER_END}"/>')
    lines.append("  </g>")
    return lines


def bag() -> list[str]:
    corners = [
        (MIDDLE - BAG_HALF_TOP, BAG_TOP),
        (MIDDLE + BAG_HALF_TOP, BAG_TOP),
        (MIDDLE + BAG_HALF_BASE, BAG_BASE),
        (MIDDLE - BAG_HALF_BASE, BAG_BASE),
    ]
    outline = "M" + " L".join(f"{n(x)} {n(y)}" for x, y in corners) + " Z"
    return [
        "  <!-- the body: wider at its base -->",
        f'  <path d="{outline}"',
        f'        fill="{SAND}" stroke="{SAND}" stroke-width="{BAG_ROUND}" stroke-linejoin="round"/>',
    ]


def tree() -> list[str]:
    first, second, third = TREE_ROWS
    inside = TREE_LEFT + TREE_INDENT  # the line of the scope inside
    return [
        "  <!-- the tree: one scope, and a scope inside it -->",
        f'  <g fill="none" stroke="{NIGHT}" stroke-width="{TREE_WIDTH}" stroke-linecap="round" stroke-linejoin="round">',
        f'    <path d="M{TREE_LEFT} {TREE_TOP} V{second} H{inside + TREE_BRANCH}"/>',
        f'    <path d="M{TREE_LEFT} {first} H{TREE_LEFT + TREE_BRANCH}"/>',
        f'    <path d="M{inside} {second} V{third} H{inside + TREE_BRANCH}"/>',
        "  </g>",
    ]


def command(x: float, y: float) -> str:
    """One command, its flat side at x, centred on y."""
    return (
        f'    <path d="M{n(x)} {n(y - COMMAND_HALF)}'
        f" L{n(x + COMMAND_LENGTH)} {n(y)}"
        f' L{n(x)} {n(y + COMMAND_HALF)} Z"/>'
    )


def commands() -> list[str]:
    first, second, third = TREE_ROWS
    outer = TREE_LEFT + TREE_BRANCH + TREE_GAP  # where a command of the first scope starts
    inner = outer + TREE_INDENT  # and one of the scope inside
    return [
        "  <!-- three commands, each at the end of a branch -->",
        f'  <g fill="{ORANGE}" stroke="{ORANGE}" stroke-width="{COMMAND_ROUND}" stroke-linejoin="round">',
        command(outer, first),
        command(inner, second),
        command(inner, third),
        "  </g>",
    ]


def logo() -> str:
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" role="img" aria-label="cli_structs">',
        "  <title>cli_structs</title>",
        "  <!-- A hand carries the bag:",
        "       an arm coming down, a bracelet, fingers closed on the handle.",
        "       Inside the bag, the tree of commands. -->",
    ]
    # Painted in this order: a later part covers an earlier one.
    for part in [tile, handle, arm, bracelet, hand, bag, tree, commands]:
        lines.append("")
        lines.extend(part())
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = logo()
    BUILT.write_text(text)
    print(f"written: {BUILT.name}")
