"""cli_structs: a personal CLI toolkit builder.

    python cli_structs.py new my_tools
    python cli_structs.py generate my_tools
    python cli_structs.py build my_tools

A toolkit is a folder in toolkits/, beside this file:

    toolkits/my_tools/
      cli_src/            what you write: a package, with an __init__.mojo
      cli_out/            what is written from it: delete it any time
        app.mojo          the program, to read
        doc.md            every command, its arguments and its help
        app               the program, built

The commands are the structs in cli_src whose docstring starts with
the marker, with a `Do` method. `Do` is one of two lines:

    def Do(self) raises -> String:                it returns its text
    def Do[W: Writer](self, mut w: W) raises:     it writes its text

A returned text is printed with a line end, as `print` does.
A written text is shown as it is: nothing is added.

new       makes the toolkit, with one command that works.
generate  reads cli_src with `mojo doc`, writes app.mojo and doc.md.
build     builds app from app.mojo, and says how old that file is.

generate and build are two distinct commands: build never generates.
After a change in cli_src: generate, then build.

Mojo is the one on the path, or the toolkit's own:
a toolkit with a pixi.toml is read and built with that one.
"""

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

MARKER = "[App.Command]."
SCALARS = ["Int", "Float64", "Bool", "String"]
SOURCE = "cli_src"
OUT = "cli_out"
PROGRAM = "app.mojo"
PAGE = "doc.md"
BUILT = "app"
TOOLKITS = Path(__file__).resolve().parent / "toolkits"

# The fixed part of every app.mojo: the command line, as typed values.
READING = '''
struct Args:
    """`--Name value`, any number of times: each name with its values, in order."""

    var given: Dict[String, List[String]]

    def __init__(out self, words: List[String], skip: Int) raises:
        self.given = Dict[String, List[String]]()
        var i = skip
        while i < len(words):
            if not words[i].startswith("--"):
                raise Error("expected --Name, found " + words[i])
            if i + 1 == len(words):
                raise Error(words[i] + ": no value")
            var name = String(words[i][byte=2:])
            var values = self.given.get(name, List[String]())
            values.append(words[i + 1])
            self.given[name] = values^
            i += 2

    def only(self, known: List[String]) raises:
        for name in self.given.keys():
            if name not in known:
                raise Error("--" + name + ": unknown argument")

    def values(self, name: String) -> List[String]:
        return self.given.get(name, List[String]())


def scalar[E: Copyable & Deinitable](text: String, name: String) raises -> E:
    """One value of type E from its text: Int, Float64, String or Bool."""
    comptime if E == Int:
        try:
            var value = Int(text)
            return rebind[E](value).copy()
        except:
            raise Error("--" + name + ": " + text + " is not an Int")
    elif E == Float64:
        try:
            var value = Float64(text)
            return rebind[E](value).copy()
        except:
            raise Error("--" + name + ": " + text + " is not a Float64")
    elif E == String:
        return rebind[E](text).copy()
    else:
        comptime assert E == Bool, "Int, Float64, String or Bool"
        if text == "True":
            var value = True
            return rebind[E](value).copy()
        if text == "False":
            var value = False
            return rebind[E](value).copy()
        raise Error("--" + name + ": " + text + " is not True or False")


def one[E: Copyable & Deinitable](args: Args, name: String) raises -> E:
    """A field of type E: given once."""
    var values = args.values(name)
    if len(values) != 1:
        raise Error("--" + name + ": wanted once, given " + String(len(values)) + " times")
    return scalar[E](values[0], name)


def maybe[E: Copyable & Deinitable](args: Args, name: String) raises -> Optional[E]:
    """A field of type Optional[E]: given once, or not at all."""
    var values = args.values(name)
    if len(values) == 0:
        return None
    if len(values) > 1:
        raise Error("--" + name + ": wanted once at most, given " + String(len(values)) + " times")
    return Optional[E](scalar[E](values[0], name))


def many[E: Copyable & Deinitable](args: Args, name: String) raises -> List[E]:
    """A field of type List[E]: given any number of times."""
    var items = List[E]()
    for text in args.values(name):
        items.append(scalar[E](text, name))
    return items^
'''


class Stop(Exception):
    """A message for the user."""


# ---- Do: one of two lines, told apart by what `mojo doc` says ----

DO_RETURNS = "def Do(self) raises -> String:"
DO_WRITES = "def Do[W: Writer](self, mut w: W) raises:"

# What each line is, for `mojo doc`: (name, convention, type) of each argument,
# (name, type) of each parameter, and the type returned ("" for none).
DO_FACTS = {
    DO_RETURNS: ([("self", "imm", "Self")], [], "String"),
    DO_WRITES: ([("self", "imm", "Self"), ("w", "mut", "W")], [("W", "Writer")], ""),
}


def do_of(struct: dict, path: str) -> str:
    """The line this struct's `Do` is: DO_RETURNS or DO_WRITES. Or a Stop."""
    overloads = [o for function in struct["functions"] if function["name"] == "Do" for o in function["overloads"]]
    if len(overloads) == 0:
        raise Stop(f"{path}: no Do method")
    if len(overloads) > 1:
        raise Stop(f"{path}: {len(overloads)} Do methods, wanted one")
    do = overloads[0]
    facts = (
        [(a["name"], a["convention"], a["type"]) for a in do["args"]],
        [(p["name"], p["type"]) for p in do["parameters"]],
        do.get("returns", {}).get("type", ""),
    )
    plain = do["raises"] is True and do["isStatic"] is False and do["async"] is False
    for line, wanted in DO_FACTS.items():
        if plain and facts == wanted:
            return line
    raise Stop(f"{path}: Do is not one of these two lines:\n    {DO_RETURNS}\n    {DO_WRITES}")


# ---- the commands: what `mojo doc` says, kept small ----


def entries(decl: dict, path: str) -> list[dict]:
    """What is inside `decl` (a file or a package), each with its dotted path."""
    found = []
    for struct in decl.get("structs", []):
        if struct["summary"].startswith(MARKER):
            do = do_of(struct, f"{path}.{struct['name']}")
            about = struct["summary"].removeprefix(MARKER) + "\n" + struct["description"]
            fields = [{"name": f["name"], "type": f["type"], "help": f["summary"]} for f in struct["fields"]]
            found.append(
                {"path": f"{path}.{struct['name']}", "is_command": True, "help": about.strip(), "fields": fields, "do": do}
            )
    for inner in decl.get("modules", []) + decl.get("packages", []):
        if inner["name"] != "__init__":
            inner_path = f"{path}.{inner['name']}" if path else inner["name"]
            found.append({"path": inner_path, "is_command": False, "help": inner["summary"], "fields": []})
            found += entries(inner, inner_path)
    return found


def read_app(toolkit: Path) -> tuple[str, list[dict]]:
    """The app's own help, and what leads to a command: one `mojo doc` on cli_src."""
    decl = json.loads(mojo(toolkit, "doc", SOURCE))["decl"]
    found = entries(decl, "")
    commands = [entry["path"] for entry in found if entry["is_command"]]
    kept = [e for e in found if e["is_command"] or any(c.startswith(e["path"] + ".") for c in commands)]
    return decl["summary"], kept


# ---- the help: written here, kept as texts in app.mojo ----


def table(rows: list[list[str]]) -> list[str]:
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    return ["  " + "  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip() for row in rows]


def help_of_group(found: list[dict], path: str, title: str, about: str) -> str:
    rows = []
    for entry in found:
        parent, _, name = entry["path"].rpartition(".")
        if parent == path:
            mark = " " if entry["is_command"] else "+"
            rows.append([mark, name, entry["help"].split("\n")[0]])
    lines = [title, "", about, ""] if about else [title, ""]
    below = f"{path}.<name>" if path else "<name>"
    return "\n".join(lines + table(rows) + ["", f"More: {below} --help"])


def help_of_command(entry: dict) -> str:
    lines = [entry["path"], "", entry["help"]]
    if entry["fields"]:
        rows = [["--" + f["name"], f["type"], f["help"]] for f in entry["fields"]]
        lines += [""] + table(rows)
    return "\n".join(lines)


# ---- app.mojo ----


# Two rules keep what was read out of the code:
# - a docstring, or any text shown, only enters through `text`, as a plain
#   string literal. It is never a t-string, so `{...}` in it is just text.
# - what enters as code is a name, and `names` refuses anything else.
#   A type enters as code only when `mojo_value` knows it exactly.


def text(value: str) -> str:
    """A Python text, as a plain Mojo string literal: quotes and backslashes escaped."""
    return json.dumps(value, ensure_ascii=False)


def names(path: str) -> str:
    """`path` when every part of it is a plain name, or a Stop."""
    for part in path.split("."):
        if not part.isidentifier():
            raise Stop(f"{path}: {part} is not a name")
    return path


# The three kinds of field: what opens its type, the Mojo function
# that reads it, and how it is given on the command line.
KINDS = [
    ("", "one", "once"),
    ("Optional[", "maybe", "once, or left out"),
    ("List[", "many", "once per value, or left out"),
]


def kind_of(type_text: str, name: str) -> tuple[str, str, str]:
    """(the reading function, the scalar inside, how it is given), or a Stop."""
    for opens, reader, given in KINDS:
        inner = type_text.removeprefix(opens).removesuffix("]" if opens else "")
        if type_text.startswith(opens) and inner in SCALARS:
            return reader, inner, given
    raise Stop(f"--{name}: the type {type_text} is not known")


def mojo_value(type_text: str, name: str) -> str:
    """The Mojo code that reads the field `name` of this type from the Args."""
    reader, inner, _ = kind_of(type_text, name)
    return f"{reader}[{inner}](args, {text(name)})"


def run_function(command: dict) -> list[str]:
    """The function that builds one command from the Args, and runs it."""
    alias = names(command["path"]).replace(".", "_")
    known = ", ".join(text(field["name"]) for field in command["fields"])
    returns = command["do"] == DO_RETURNS
    lines = [
        f"def run_{alias}[W: Writer](args: Args, mut w: W) raises:",
        f"    var known: List[String] = [{known}]",
        "    args.only(known)",
        f"    w.write({alias}(" if returns else f"    {alias}(",
    ]
    for field in command["fields"]:
        try:
            lines.append(f"        {names(field['name'])}={mojo_value(field['type'], field['name'])},")
        except Stop as stop:
            raise Stop(f"{command['path']}: {stop}") from None
    return lines + ['    ).Do(), "\\n")' if returns else "    ).Do(w)"]


def generated(app_name: str, about: str, found: list[dict]) -> str:
    commands = [entry for entry in found if entry["is_command"]]
    lines = [
        f"# The program of {app_name}: every command of {SOURCE}/, and the help.",
        "# Written by `generate` from the docstrings. Don't edit: generate again instead.",
        "",
        "from std.collections import Dict",
        "from std.sys import argv, exit, stderr, stdout",
    ]
    for command in commands:
        module, _, struct = command["path"].rpartition(".")
        lines.append(f"from {SOURCE}.{module} import {struct} as {command['path'].replace('.', '_')}")
    lines += ["", "", READING.strip("\n")]
    for command in commands:
        lines += ["", ""] + run_function(command)
    lines += [
        "",
        "",
        "def main():",
        "    var words = List[String]()",
        "    var given = argv()",
        "    for i in range(1, len(given)):",
        "        words.append(String(given[i]))",
        '    var name = words[0] if len(words) > 0 else String("--help")',
        '    var wants_help = len(words) > 1 and words[1] == "--help"',
        "    var out = stdout",
        "    try:",
        '        if name.startswith("--"):',
        f"            print({text(help_of_group(found, '', app_name, about))})",
    ]
    for entry in found:
        lines.append(f"        elif name == {text(entry['path'])}:")
        if entry["is_command"]:
            lines.append("            if wants_help:")
            lines.append(f"                print({text(help_of_command(entry))})")
            lines.append("            else:")
            lines.append(f"                run_{entry['path'].replace('.', '_')}(Args(words, 1), out)")
        else:
            lines.append(f"            print({text(help_of_group(found, entry['path'], entry['path'], entry['help']))})")
    lines += [
        "        else:",
        '            raise Error("no " + name + ": see --help")',
        "    except e:",
        "        print(e, file=stderr)",
        "        exit(1)",
        "",
    ]
    return "\n".join(lines)


# ---- doc.md ----


def cell(value: str) -> str:
    """A text as one cell of a markdown table."""
    return value.replace("\n", " ").replace("|", "\\|")


def generated_doc(app_name: str, about: str, found: list[dict]) -> str:
    """Every command, its arguments and its help, as one markdown page."""
    commands = [entry for entry in found if entry["is_command"]]
    lines = [f"# {app_name}", ""]
    if about:
        lines += [about, ""]
    lines += ["Written by `generate` from the docstrings.", "", "## Commands", ""]
    for command in commands:
        first = command["help"].split("\n")[0]
        lines.append(f"- `{command['path']}`: {first}" if first else f"- `{command['path']}`")
    for entry in found:
        depth = len(entry["path"].split("."))
        lines += ["", "#" * min(depth + 1, 6) + f" {entry['path']}", ""]
        lines.append(entry["help"])
        if not entry["is_command"]:
            continue
        rows = []
        usage = f"./app {entry['path']}"
        for field in entry["fields"]:
            try:
                _, inner, given = kind_of(field["type"], field["name"])
            except Stop as stop:
                raise Stop(f"{entry['path']}: {stop}") from None
            usage += f" --{field['name']} <{inner}>"
            rows.append(f"| `--{field['name']}` | `{field['type']}` | {given} | {cell(field['help'])} |")
        lines += ["", "```", usage, "```"]
        if rows:
            lines += ["", "| argument | type | given | help |", "|---|---|---|---|"] + rows
    return "\n".join(lines) + "\n"


# ---- mojo: the one on the path, or the toolkit's own ----


def mojo_of(toolkit: Path) -> tuple[list[str], str]:
    """How to start mojo for this toolkit, and words that say which one it is."""
    if (toolkit / "pixi.toml").is_file():
        pixi = os.environ.get("PIXI_EXE") or shutil.which("pixi")
        if pixi is None:
            raise Stop(f"{toolkit.name} has its own pixi.toml, but pixi is not on the path")
        return [pixi, "run", "--manifest-path", str(toolkit / "pixi.toml"), "mojo"], "its own pixi.toml"
    if shutil.which("mojo") is None:
        raise Stop("mojo is not on the path: start this with `pixi run`")
    return ["mojo"], "the builder's mojo"


def mojo(toolkit: Path, *words: str) -> str:
    """Runs mojo in the toolkit. Stops on failure, with Mojo's words."""
    start, _ = mojo_of(toolkit)
    done = subprocess.run([*start, *words], cwd=toolkit, capture_output=True, text=True)
    if done.returncode != 0:
        raise Stop(done.stderr.rstrip())
    return done.stdout


# ---- new: a toolkit with one command that works ----

FIRST_COMMAND = '''"""Greet: a first command, to edit or to delete."""


@fieldwise_init
struct Hello:
    """[App.Command].

    Says hello to someone.
    """

    var Name: String
    """Who to greet."""

    def Do(self) raises -> String:
        return "Hello, " + self.Name + "!"
'''


def new(toolkit: Path) -> str:
    if toolkit.exists():
        raise Stop(f"{toolkit.name}: there is already a toolkits/{toolkit.name}")
    (toolkit / SOURCE).mkdir(parents=True)
    (toolkit / SOURCE / "__init__.mojo").write_text(f'"""{toolkit.name}: what this toolkit is for."""\n')
    (toolkit / SOURCE / "Greet.mojo").write_text(FIRST_COMMAND)
    return "\n".join(
        [
            f"{toolkit.name}: a new toolkit, in toolkits/{toolkit.name}/",
            f"  {SOURCE}/__init__.mojo   its help",
            f"  {SOURCE}/Greet.mojo      a first command, Greet.Hello",
            "",
            "It is yours: this repository does not track it.",
            "Use your own git inside it, or none.",
            "",
            f"-> pixi run generate {toolkit.name}",
        ]
    )


# ---- generate: cli_src is read, cli_out/app.mojo and cli_out/doc.md are written ----


def generate(toolkit: Path) -> str:
    if not (toolkit / SOURCE / "__init__.mojo").is_file():
        raise Stop(f"{toolkit.name}: no {SOURCE}/__init__.mojo in toolkits/{toolkit.name}/")
    _, which = mojo_of(toolkit)
    about, found = read_app(toolkit)
    program = generated(toolkit.name, about, found)
    page = generated_doc(toolkit.name, about, found)
    out = toolkit / OUT
    out.mkdir(exist_ok=True)
    (out / ".gitignore").write_text("# Written by cli_structs.py: nothing here is kept in git.\n*\n")
    (out / PROGRAM).write_text(program)
    (out / PAGE).write_text(page)
    commands = [entry["path"] for entry in found if entry["is_command"]]
    where = f"toolkits/{toolkit.name}/{OUT}"
    return "\n".join(
        [
            f"{toolkit.name}: {len(commands)} command{'' if len(commands) == 1 else 's'}, read with {which}",
            *[f"  {path}" for path in commands],
            "",
            f"-> {where}/{PAGE}     the page: every command and its help",
            f"-> {where}/{PROGRAM}   the program: read it, then build it",
            f"-> pixi run build {toolkit.name}",
        ]
    )


# ---- build: cli_out/app.mojo becomes cli_out/app ----


def command_at(program: str, line: int) -> str:
    """The command whose function holds this line of app.mojo, or empty."""
    found = ""
    for number, text_line in enumerate(program.split("\n"), start=1):
        if number > line:
            break
        if text_line.startswith("def "):
            found = ""
        if text_line.startswith("def run_"):
            found = text_line.removeprefix("def run_").split("[")[0].split("(")[0].replace("_", ".")
    return found


def line_in(error: str, file_name: str) -> int:
    """The first line number of `file_name` that an error text points at, or 0."""
    _, found, after = error.partition(file_name + ":")
    digits = after.split(":")[0]
    return int(digits) if found and digits.isdigit() else 0


def ago(seconds: float) -> str:
    """`12 seconds ago`, `3 minutes ago`, `2 hours ago`, `4 days ago`."""
    for size, name in [(86400, "day"), (3600, "hour"), (60, "minute"), (1, "second")]:
        count = int(seconds // size)
        if count >= 1 or name == "second":
            return f"{count} {name}{'' if count == 1 else 's'} ago"
    return ""


def build(toolkit: Path) -> str:
    out = toolkit / OUT
    program = out / PROGRAM
    if not program.is_file():
        raise Stop(f"{toolkit.name}: nothing to build yet. First: pixi run generate {toolkit.name}")
    start, which = mojo_of(toolkit)
    (out / BUILT).unlink(missing_ok=True)
    words = [*start, "build", "-I", ".", "-o", f"{OUT}/{BUILT}", f"{OUT}/{PROGRAM}"]
    done = subprocess.run(words, cwd=toolkit, capture_output=True, text=True)
    where = f"toolkits/{toolkit.name}/{OUT}"
    source = f"from {where}/{PROGRAM}, generated {ago(time.time() - program.stat().st_mtime)}"
    if done.returncode != 0:
        command = command_at(program.read_text(), line_in(done.stderr, PROGRAM))
        hint = f"This is in the code written for the command {command}.\n" if command else ""
        hint += f"No {BUILT} was built: the old one is removed."
        raise Stop(f"{done.stderr.rstrip()}\n\n{toolkit.name}: the build failed, {source}.\n{hint}")
    return "\n".join([f"{toolkit.name}: built with {which}", source, "", f"-> {where}/{BUILT}", f"-> ./{where}/{BUILT} --help"])


# ---- main ----

ACTIONS = {"new": new, "generate": generate, "build": build}


def main(words: list[str], toolkits: Path = TOOLKITS) -> str:
    if len(words) != 2 or words[0] not in ACTIONS:
        return __doc__.rstrip()
    if not words[1].isidentifier():
        raise Stop(f"{words[1]} is not a toolkit's name: letters, digits and _ only")
    return ACTIONS[words[0]](toolkits / words[1])


if __name__ == "__main__":
    try:
        print(main(sys.argv[1:]))
    except Stop as stop:
        sys.exit(str(stop))
