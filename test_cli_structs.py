"""Tests of cli_structs.py: toolkits are made, generated, built, and run.

    pixi run test

It needs `mojo` on the path: `pixi run` gives it. It prints each failure,
and ends with exit code 1 if there is one.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cli_structs import Stop, ago, cell, command_at, line_in, main, mojo_value, names, text

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / "toolkits" / "example"
failed = 0
passed = 0


def same(what: str, got, want) -> None:
    global failed, passed
    if got == want:
        passed += 1
        return
    failed += 1
    print(f"FAILED {what}\n   got:  {got!r}\n   want: {want!r}")


def code(type_text: str) -> str:
    try:
        return mojo_value(type_text, "X")
    except Stop as stop:
        return str(stop)


def ran(command: list[str]) -> str:
    done = subprocess.run(command, capture_output=True, text=True)
    out = (done.stdout + done.stderr).rstrip("\n")
    return out if done.returncode == 0 else f"{out} [exit {done.returncode}]"


def said(words: list[str], toolkits: Path) -> str:
    """What the tool answers, or the Stop's message after `Stop: `."""
    try:
        return main(words, toolkits)
    except Stop as stop:
        return "Stop: " + str(stop)


def app(*words: str) -> str:
    """The built program's output, and its exit code when not 0."""
    return ran([str(EXAMPLE / "cli_out" / "app"), *words])


# ---- the types, and the Mojo code that reads each ----

same("code for Int", code("Int"), 'one[Int](args, "X")')
same("code for String", code("String"), 'one[String](args, "X")')
same("code for Optional", code("Optional[Float64]"), 'maybe[Float64](args, "X")')
same("code for List", code("List[String]"), 'many[String](args, "X")')
same("a Tuple", code("Tuple[Int, Bool]"), "--X: the type Tuple[Int, Bool] is not known")
same("a list of lists", code("List[List[Int]]"), "--X: the type List[List[Int]] is not known")

# ---- what was read stays out of the code ----

same("a text is a plain literal", text('say "hi" {x} t"{y}" back\\slash'), '"say \\"hi\\" {x} t\\"{y}\\" back\\\\slash"')
same("a text keeps its lines as escapes", text("a\nb"), '"a\\nb"')
same("a dotted name", names("MyTools.Math.AddNumbers"), "MyTools.Math.AddNumbers")
for odd in ["my-tool.Run", "A.B C", 'A."x"', "A.(x)", "A..B", ""]:
    try:
        same(f"not a name: {odd!r}", names(odd), "refused")
    except Stop:
        same(f"not a name: {odd!r}", "refused", "refused")

same("a table cell keeps to one line, and its bars", cell("a | b\nc"), "a \\| b c")

with tempfile.TemporaryDirectory() as folder:
    toolkits = Path(folder).resolve()
    package = toolkits / "odd" / "cli_src"
    package.mkdir(parents=True)
    (package / "__init__.mojo").write_text('"""Odd: {braces} t"{1 + 1}" in the app\'s own help."""\n')
    (package / "Odd.mojo").write_text(
        '''"""Odd: {name} t"{1 + 1}" and "quotes" and a back\\\\slash."""


@fieldwise_init
struct Say:
    """[App.Command].

    Says {self.Word} t"{self.Word}" 'single' "double" $HOME `x`.
    """

    var Word: String
    """A {word}: t"{boom}" "quoted"."""

    def Do(self) raises -> String:
        return self.Word
'''
    )
    main(["generate", "odd"], toolkits)
    main(["build", "odd"], toolkits)
    odd = str(toolkits / "odd" / "cli_out" / "app")
    same(
        "docstrings with braces, t-string text and quotes are shown as written",
        ran([odd, "Odd.Say", "--help"]),
        "Odd.Say\n\nSays {self.Word} t\"{self.Word}\" 'single' \"double\" $HOME `x`.\n\n"
        "  --Word  String  A {word}: t\"{boom}\" \"quoted\".",
    )
    same("a file's docstring too", ran([odd, "Odd"]).split("\n")[2], 'Odd: {name} t"{1 + 1}" and "quotes" and a back\\slash.')
    same("the app's own docstring too", ran([odd]).split("\n")[2], 'Odd: {braces} t"{1 + 1}" in the app\'s own help.')
    page = (toolkits / "odd" / "cli_out" / "doc.md").read_text()
    same("the doc page shows a docstring as written", "Says {self.Word} t\"{self.Word}\" 'single' \"double\" $HOME `x`." in page, True)
    same("the doc page has the argument's row", '| `--Word` | `String` | once | A {word}: t"{boom}" "quoted". |' in page, True)
    same("a value with braces is passed as written", ran([odd, "Odd.Say", "--Word", '{self.Word} t"{1+1}"']), '{self.Word} t"{1+1}"')

# ---- new, generate, build: a toolkit from nothing, and what stops each ----

same("how old, in words", [ago(0.4), ago(1), ago(59.9), ago(60), ago(3599), ago(7200), ago(86400), ago(200000)], [
    "0 seconds ago", "1 second ago", "59 seconds ago", "1 minute ago", "59 minutes ago", "2 hours ago", "1 day ago", "2 days ago",
])
same("an error's line in app.mojo", line_in("/a/cli_out/app.mojo:112:10: error: no", "app.mojo"), 112)
same("an error with no line", line_in("mojo: error: failed", "app.mojo"), 0)
same("the command a line belongs to", command_at("x\ndef run_Tools_Math_Add(args: Args):\n    a\n    b\n\ndef main():\n    c", 4), "Tools.Math.Add")
same("the command a line belongs to, in a function that takes the writer", command_at("x\ndef run_Tools_Math_Add[W: Writer](args: Args, mut w: W) raises:\n    a\n    b", 4), "Tools.Math.Add")
same("a line in no command", command_at("x\ndef run_Tools_Add(args: Args):\n    a\n\ndef main():\n    c", 6), "")

with tempfile.TemporaryDirectory() as folder:
    toolkits = Path(folder).resolve()
    same(
        "new",
        said(["new", "mine"], toolkits),
        "mine: a new toolkit, in toolkits/mine/\n"
        "  cli_src/__init__.mojo   its help\n"
        "  cli_src/Greet.mojo      a first command, Greet.Hello\n\n"
        "It is yours: this repository does not track it.\n"
        "Use your own git inside it, or none.\n\n"
        "-> pixi run generate mine",
    )
    same("new, on a name that is taken", said(["new", "mine"], toolkits), "Stop: mine: there is already a toolkits/mine")
    same("a name that is no name", said(["new", "my tools"], toolkits), "Stop: my tools is not a toolkit's name: letters, digits and _ only")
    same("generate, with no such toolkit", said(["generate", "nope"], toolkits), "Stop: nope: no cli_src/__init__.mojo in toolkits/nope/")
    same("build before generate", said(["build", "mine"], toolkits), "Stop: mine: nothing to build yet. First: pixi run generate mine")
    same(
        "generate",
        said(["generate", "mine"], toolkits),
        "mine: 1 command, read with the builder's mojo\n  Greet.Hello\n\n"
        "-> toolkits/mine/cli_out/doc.md     the page: every command and its help\n"
        "-> toolkits/mine/cli_out/app.mojo   the program: read it, then build it\n"
        "-> pixi run build mine",
    )
    out = toolkits / "mine" / "cli_out"
    same("cli_out keeps itself out of git", (out / ".gitignore").read_text().split("\n")[1], "*")
    built = said(["build", "mine"], toolkits).split("\n")
    same("build", [built[0], *built[2:]], ["mine: built with the builder's mojo", "", "-> toolkits/mine/cli_out/app", "-> ./toolkits/mine/cli_out/app --help"])
    same("build says how old the generated file is", [built[1].startswith("from toolkits/mine/cli_out/app.mojo, generated "), built[1].endswith(" ago")], [True, True])
    same("the new toolkit's first command runs", ran([str(out / "app"), "Greet.Hello", "--Name", "World"]), "Hello, World!")
    same("the new toolkit's help", ran([str(out / "app")]).split("\n")[:3], ["mine", "", "mine: what this toolkit is for."])

    greet = toolkits / "mine" / "cli_src" / "Greet.mojo"
    greet.write_text(greet.read_text() + '''

struct Oops:
    """[App.Command].

    Has no fieldwise init.
    """

    var A: Int
    """A number."""

    def Do(self) raises -> String:
        return "x"
''')
    same("build never generates: after a change it builds the file as it was", said(["build", "mine"], toolkits).split("\n")[0], "mine: built with the builder's mojo")
    same("so the new command is not in the app yet", ran([str(out / "app"), "Greet"]).count("Oops"), 0)
    main(["generate", "mine"], toolkits)
    same(
        "a build that fails says which command, and leaves no app",
        [line.split(", generated ")[0] for line in said(["build", "mine"], toolkits).split("\n")[-3:]],
        ["mine: the build failed, from toolkits/mine/cli_out/app.mojo", "This is in the code written for the command Greet.Oops.", "No app was built: the old one is removed."],
    )
    same("no app is left after a failed build", (out / "app").exists(), False)

    # a toolkit with its own pixi.toml is read and built with that one
    shutil.rmtree(toolkits / "mine")
    main(["new", "own"], toolkits)
    shutil.copy(HERE / "pixi.toml", toolkits / "own" / "pixi.toml")
    if (HERE / "pixi.lock").is_file():  # not kept in git: only there after a pixi run
        shutil.copy(HERE / "pixi.lock", toolkits / "own" / "pixi.lock")
    same("generate, with the toolkit's own pixi.toml", said(["generate", "own"], toolkits).split("\n")[0], "own: 1 command, read with its own pixi.toml")
    same("build, with the toolkit's own pixi.toml", said(["build", "own"], toolkits).split("\n")[0], "own: built with its own pixi.toml")
    same("it runs", ran([str(toolkits / "own" / "cli_out" / "app"), "Greet.Hello", "--Name", "World"]), "Hello, World!")

# ---- Do: one of two lines, it returns its text or it writes it ----

SHAPES = '''"""Shapes: the two lines a Do can be."""


@fieldwise_init
struct Returns:
    """[App.Command].

    Returns its text.
    """

    var Word: String
    """A word."""

    def Do(self) raises -> String:
        return self.Word


@fieldwise_init
struct Writes:
    """[App.Command].

    Writes its text, in two steps.
    """

    var Word: String
    """A word."""

    def Do[W: Writer](self, mut w: W) raises:
        w.write("first ", self.Word, "\\n")
        w.write("then ", self.Word, "\\n")


@fieldwise_init
struct Bare:
    """[App.Command].

    Writes its word, with no line end.
    """

    var Word: String
    """A word."""

    def Do[W: Writer](self, mut w: W) raises:
        w.write(self.Word)


@fieldwise_init
struct Stops:
    """[App.Command].

    Writes, then raises.
    """

    def Do[W: Writer](self, mut w: W) raises:
        w.write("first\\n")
        raise Error("stopped")
'''

WRONG = '''"""Wrong: a Do that is neither of the two lines."""


@fieldwise_init
struct Odd:
    """[App.Command].

    Has another Do.
    """

    var A: Int
    """A number."""

'''

NOT_A_LINE = (
    "Stop: Wrong.Odd: Do is not one of these two lines:\n"
    "    def Do(self) raises -> String:\n"
    "    def Do[W: Writer](self, mut w: W) raises:"
)

with tempfile.TemporaryDirectory() as folder:
    toolkits = Path(folder).resolve()
    main(["new", "shapes"], toolkits)
    (toolkits / "shapes" / "cli_src" / "Greet.mojo").unlink()
    (toolkits / "shapes" / "cli_src" / "Shapes.mojo").write_text(SHAPES)
    same("both lines in one toolkit", said(["generate", "shapes"], toolkits).split("\n")[:4], [
        "shapes: 4 commands, read with the builder's mojo", "  Shapes.Returns", "  Shapes.Writes", "  Shapes.Bare",
    ])
    same("they build", said(["build", "shapes"], toolkits).split("\n")[0], "shapes: built with the builder's mojo")
    shapes = str(toolkits / "shapes" / "cli_out" / "app")
    same("a Do that returns its text", ran([shapes, "Shapes.Returns", "--Word", "bag"]), "bag")
    raw = lambda *words: subprocess.run([shapes, *words], capture_output=True, text=True).stdout
    same("a returned text is printed with a line end", raw("Shapes.Returns", "--Word", "bag"), "bag\n")
    same("a written text is shown as it is: nothing is added", raw("Shapes.Bare", "--Word", "bag"), "bag")
    same("a Do that writes its text", ran([shapes, "Shapes.Writes", "--Word", "bag"]), "first bag\nthen bag")
    same("a wrong value stops before a Do that writes", ran([shapes, "Shapes.Writes"]), "--Word: wanted once, given 0 times [exit 1]")
    same("a raise after a write: what was written stays", ran([shapes, "Shapes.Stops"]), "first\nstopped [exit 1]")
    same("the help is the same for both", ran([shapes, "Shapes.Writes", "--help"]), "Shapes.Writes\n\nWrites its text, in two steps.\n\n  --Word  String  A word.")

    main(["new", "wrong"], toolkits)
    (toolkits / "wrong" / "cli_src" / "Greet.mojo").unlink()
    for what, do in [
        ("no raises", '    def Do(self) -> String:\n        return "x"\n'),
        ("another type returned", "    def Do(self) raises -> Int:\n        return 1\n"),
        ("nothing returned, nothing to write to", "    def Do(self) raises:\n        pass\n"),
        ("one more argument", '    def Do(self, times: Int) raises -> String:\n        return "x"\n'),
        ("mut self", '    def Do(mut self) raises -> String:\n        return "x"\n'),
        ("a writer said with Some", "    def Do(self, mut w: Some[Writer]) raises:\n        pass\n"),
        ("a writer under other names", "    def Do[T: Writer](self, mut out: T) raises:\n        pass\n"),
        ("a writer that is not mut", "    def Do[W: Writer](self, w: W) raises:\n        pass\n"),
        ("a writer and a return", '    def Do[W: Writer](self, mut w: W) raises -> String:\n        return "x"\n'),
    ]:
        (toolkits / "wrong" / "cli_src" / "Wrong.mojo").write_text(WRONG + do)
        same(f"not a Do: {what}", said(["generate", "wrong"], toolkits), NOT_A_LINE)
    both = '    def Do(self) raises -> String:\n        return "x"\n\n    def Do[W: Writer](self, mut w: W) raises:\n        pass\n'
    (toolkits / "wrong" / "cli_src" / "Wrong.mojo").write_text(WRONG + both)
    same("both lines in one struct", said(["generate", "wrong"], toolkits), "Stop: Wrong.Odd: 2 Do methods, wanted one")
    (toolkits / "wrong" / "cli_src" / "Wrong.mojo").write_text(WRONG + "    def Other(self):\n        pass\n")
    same("no Do", said(["generate", "wrong"], toolkits), "Stop: Wrong.Odd: no Do method")

# ---- the example toolkit: generated, built ----

shutil.rmtree(EXAMPLE / "cli_out", ignore_errors=True)
same(
    "generate the example",
    said(["generate", "example"], HERE / "toolkits"),
    "example: 6 commands, read with the builder's mojo\n"
    "  Items.GetItems\n  MyTools.Math.AddNumbers\n  MyTools.Math.Double\n  MyTools.Math.Zero\n  MyTools.Math.CountTo\n"
    "  MyTools.Text.Case.Upper\n\n"
    "-> toolkits/example/cli_out/doc.md     the page: every command and its help\n"
    "-> toolkits/example/cli_out/app.mojo   the program: read it, then build it\n"
    "-> pixi run build example",
)
same("build the example", said(["build", "example"], HERE / "toolkits").split("\n")[0], "example: built with the builder's mojo")
top = (
    "example\n\nThe example app: commands to try cli_structs with.\n\n"
    "  +  Items    Items: one command with every kind of argument.\n"
    "  +  MyTools  MyTools: small tools, grouped in a package.\n\n"
    "More: <name> --help"
)

# ---- the example's doc page ----

page = (EXAMPLE / "cli_out" / "doc.md").read_text()
same("the page starts with the app and its help", page.split("\n")[:3], ["# example", "", "The example app: commands to try cli_structs with."])
same("the page lists every command", [line for line in page.split("\n") if line.startswith("- `")], [
    "- `Items.GetItems`: Shows the arguments it was given.",
    "- `MyTools.Math.AddNumbers`: Adds two numbers.",
    "- `MyTools.Math.Double`: Gives twice the number.",
    "- `MyTools.Math.Zero`: Gives zero: a command with no argument.",
    "- `MyTools.Math.CountTo`: Counts up to a number: a line now, the next a second later.",
    "- `MyTools.Text.Case.Upper`: Gives the word in upper letters.",
])
same(
    "a command in the page",
    page[page.index("#### MyTools.Math.AddNumbers") : page.index("#### MyTools.Math.Double")],
    "#### MyTools.Math.AddNumbers\n\nAdds two numbers.\n\n"
    "```\n./app MyTools.Math.AddNumbers --A <Int> --B <Int>\n```\n\n"
    "| argument | type | given | help |\n|---|---|---|---|\n"
    "| `--A` | `Int` | once | The first number. |\n"
    "| `--B` | `Int` | once | The second number. |\n\n",
)
same("an optional and a list say how they are given", [
    "| `--SomeMaybeInt` | `Optional[Int]` | once, or left out | A number, or nothing. |" in page,
    "| `--SomeList` | `List[Int]` | once per value, or left out | Any count of numbers: give it once per number. |" in page,
], [True, True])
for odd in [[], ["example"], ["generate"], ["make", "example"], ["generate", "example", "more"]]:
    same(f"anything else shows the usage: {odd}", main(odd).split("\n")[0], "cli_structs: a personal CLI toolkit builder.")

# ---- the program alone: the help ----

same("help of the top", app(), top)
same("help of the top, asked", app("--help"), top)
same(
    "help of a file",
    app("MyTools.Math"),
    "MyTools.Math\n\nMath utilities.\n\n"
    "     AddNumbers  Adds two numbers.\n"
    "     Double      Gives twice the number.\n"
    "     Zero        Gives zero: a command with no argument.\n"
    "     CountTo     Counts up to a number: a line now, the next a second later.\n\n"
    "More: MyTools.Math.<name> --help",
)
same(
    "help of a command",
    app("MyTools.Math.AddNumbers", "--help"),
    "MyTools.Math.AddNumbers\n\nAdds two numbers.\n\n  --A  Int  The first number.\n  --B  Int  The second number.",
)
same("an unknown name", app("Nope"), "no Nope: see --help [exit 1]")

# ---- the program alone: the command line ----

same("add", app("MyTools.Math.AddNumbers", "--A", "1", "--B", "2"), "3")
same("any order", app("MyTools.Math.AddNumbers", "--B", "2", "--A", "1"), "3")
same("a negative number", app("MyTools.Math.AddNumbers", "--A", "-5", "--B", "2"), "-3")
same("no argument", app("MyTools.Math.Zero"), "0")
same("a command that writes: one line, so no second to wait", app("MyTools.Math.CountTo", "--Number", "1"), "1")
same("a command that writes nothing", app("MyTools.Math.CountTo", "--Number", "0"), "")
same("a command that writes: a wrong value", app("MyTools.Math.CountTo", "--Number", "x"), "--Number: x is not an Int [exit 1]")
same("a package in a package", app("MyTools.Text.Case.Upper", "--Word", "bag"), "BAG")
same("a word without --", app("MyTools.Math.AddNumbers", "A", "1"), "expected --Name, found A [exit 1]")
same("no value", app("MyTools.Math.AddNumbers", "--A", "1", "--B"), "--B: no value [exit 1]")
same("unknown", app("MyTools.Math.AddNumbers", "--A", "1", "--B", "2", "--C", "3"), "--C: unknown argument [exit 1]")
same("missing", app("MyTools.Math.AddNumbers", "--A", "1"), "--B: wanted once, given 0 times [exit 1]")
same("given twice", app("MyTools.Math.AddNumbers", "--A", "1", "--A", "1", "--B", "2"), "--A: wanted once, given 2 times [exit 1]")

# ---- the program alone: the values ----

same("Int from a word", app("MyTools.Math.AddNumbers", "--A", "1", "--B", "two"), "--B: two is not an Int [exit 1]")
same("Int from a float", app("MyTools.Math.AddNumbers", "--A", "1", "--B", "1.5"), "--B: 1.5 is not an Int [exit 1]")
same("a text keeps everything", app("MyTools.Text.Case.Upper", "--Word", " it's a \"bag\", $HOME * "), " IT'S A \"BAG\", $HOME * ")
same("a text that starts with --", app("MyTools.Text.Case.Upper", "--Word", "--help"), "--HELP")
same("an empty text", app("MyTools.Text.Case.Upper", "--Word", ""), "")

needed = ["--Number", "3", "--Ratio", "2", "--Name", "a big Bag", "--SomeBool", "True"]
same(
    "lists and the optional left out",
    app("Items.GetItems", *needed),
    "Number: 3\nRatio: 2.0\nName: a big Bag\nSomeBool: True\nSomeList: []\nSomeMaybeInt: None\nNames: 0",
)
same(
    "a list: once per value",
    app("Items.GetItems", *needed, "--Names", "Bag, big", "--Names", "it's", "--Names", "", "--SomeList", "1", "--SomeList", "2"),
    "Number: 3\nRatio: 2.0\nName: a big Bag\nSomeBool: True\nSomeList: [1, 2]\nSomeMaybeInt: None\nNames: 3\n  <Bag, big>\n  <it's>\n  <>",
)
same("a wrong value in a list", app("Items.GetItems", *needed, "--SomeList", "1", "--SomeList", "b"), "--SomeList: b is not an Int [exit 1]")
same(
    "an optional given",
    app("Items.GetItems", *needed, "--SomeMaybeInt", "4"),
    "Number: 3\nRatio: 2.0\nName: a big Bag\nSomeBool: True\nSomeList: []\nSomeMaybeInt: 4\nNames: 0",
)
same(
    "an optional given twice",
    app("Items.GetItems", *needed, "--SomeMaybeInt", "4", "--SomeMaybeInt", "5"),
    "--SomeMaybeInt: wanted once at most, given 2 times [exit 1]",
)
same("Float64 from a word", app("Items.GetItems", *needed[:3], "half", *needed[4:]), "--Ratio: half is not a Float64 [exit 1]")
same("Bool from a word", app("Items.GetItems", *needed[:7], "yes"), "--SomeBool: yes is not True or False [exit 1]")
same("a raise in Do", app("Items.GetItems", "--Number", "-3", *needed[2:]), "Number must not be negative [exit 1]")

print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
