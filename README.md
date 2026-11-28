# 🛠️ cli_structs
🧰 A personal CLI toolkit builder.



Subfolders and Mojo structs become  
a command line program, with its tree of commands,  
and a doc page of every command.

- `📁 Folders` and files are scopes
- `▶️ structs` are commands
- `🏷️ fields` are arguments
- `❓ docstrings` are the help:
  - `__init__.mojo` in subfolders
  - file level for scopes
  - struct level for the command
  - field level for args

✅ Nothing to import, no `main` to write.  
✍️ The program and its doc page.

[See a full and simple example toolkit](./toolkits/example/)

Signs used here:  
🛠️ this tool · 🧰 toolkit · 📁 folder · ▶️ command ·  
🏷️ argument · ❓ help · 🔥 Mojo · 🐍 Python ·  
✍️ written · 🏗️ built · ✅ holds · ❌ stops ·  
⚠️ care

```python
"""Math utilities."""                 # ❓ file-level

@fieldwise_init
struct AddNumbers:                    # ▶️ a command
    """[App.Command].

    Adds two numbers.
    """                               # ❓ its help

    var A: Int                        # 🏷️ an argument
    """The first number."""           # ❓ its help
    var B: Int                        # 🏷️
    """The second number."""          # ❓

    def Do(self) raises -> String:    # what the command does
        return String(self.A + self.B)


# To add more commands in this file-level scope,
# just add more structs.
```

```
$ ./app MyTools.Math.AddNumbers --A 1 --B 2
3
```

❓ The help has layers, down to a command:

```
$ ./app
example

The example app: commands to try cli_structs with.

  +  Items    Items: one command with every kind of argument.
  +  MyTools  MyTools: small tools, grouped in a package.

More: <name> --help
```

```
$ ./app MyTools
MyTools

MyTools: small tools, grouped in a package.

  +  Math  Math utilities.
  +  Text  Text: commands on words, a package inside a package.

More: MyTools.<name> --help
```

```
$ ./app MyTools.Math
MyTools.Math

Math utilities.

     AddNumbers  Adds two numbers.
     Double      Gives twice the number.
     Zero        Gives zero: a command with no argument.
     CountTo     Counts up to a number: a line now, the next a second later.

More: MyTools.Math.<name> --help
```

```
$ ./app MyTools.Math.AddNumbers --help
MyTools.Math.AddNumbers

Adds two numbers.

  --A  Int  The first number.
  --B  Int  The second number.
```

Status: Early development and small.  
Tested with 🔥 Mojo 1.2.0.

## Needs

[pixi](https://pixi.sh), and a clone of this repository.

This repo contains everything to start creating a toolkit.  
Its `pixi.toml` brings 🔥 Mojo 1.2 and 🐍 Python 3.14.  
(Only one folder, one file, one struct away!)

## Use

Clone this repository.  
🧰 A toolkit is a folder in `toolkits/`:

```
toolkits/
  example/                🧰 the one tracked here
  my_tools/               🧰 a personal one
    cli_src/              ✍️ written by hand: a package
      __init__.mojo       ❓ its docstring: the toolkit's help
      Greet.mojo          ❓ its docstring, ▶️ its commands
      Utils/              📁 a sub folder: a package too
        __init__.mojo     ❓ its docstring: the help of Utils
        Math.mojo         ❓ its docstring, ▶️ its commands
    cli_out/              🛠️ what is written: delete it any time
      doc.md              ✍️ every command and its help
      app.mojo            ✍️ the program, to read
      app                 🏗️ built
```

Three commands, in this order:

```
pixi run new my_tools         🧰 a new toolkit, with one command
pixi run generate my_tools    ✍️ cli_out/doc.md, cli_out/app.mojo
pixi run build my_tools       🏗️ cli_out/app
```

```
./toolkits/my_tools/cli_out/app Greet.Hello --Name World
```

✍️ `generate` reads `cli_src/` and writes:
- the single-page doc markdown.
- the program as plain Mojo.

Have a look at the generated `app.mojo`,  
then `build` to build it.

✅ `app` contains all the commands and their docs.  
    (The single-page markdown is just a bonus)

After a change in `cli_src/`:
1. `generate`
2. `build`

(⚠️ Two distinct commands)

### 🧰 A toolkit belongs to its owner

- ✅ Only `toolkits/example/` is tracked here.  
    (All the others are ignored by this repo's git)
- ✅ A toolkit can have its own git, or none.  
    (This tool doesn't require it, it's up to the user)
- ✅ `cli_out/` keeps itself out of any git.

### 🧰 Another Mojo for one toolkit

⚠️ Lightly tested:  
One check, with the same Mojo 1.2 as the builder's, on macOS.  
(Other Mojo versions and more packages were not tried)

A toolkit could bring its own `pixi.toml`,  
in the toolkit's folder,  
beside `cli_src/`:

```
toolkits/
  my_tools/               🧰
    pixi.toml             🔥 here: this toolkit's own
    cli_src/
    cli_out/
```

With that file there,  
`generate` and `build` use its Mojo for `my_tools`.  

Without any, they use this repository's.

Both say which one they used:
```
my_tools: built with its own pixi.toml
example:  built with the builder's mojo
```

## A command

- `@fieldwise_init`  
  (on the struct)
- `[App.Command].`  
  (a docstring that starts with it)  
  (The rest is the command's help)
- `var` fields  
  (the command arguments)  
  (docstring under a field is its help)
- `Do`, one of two lines.  
  (❌ A `raise` prints its message, exit code 1)

```python
# Only print on return:
def Do(self) raises -> String:
# Print as you go:
def Do[W: Writer](self, mut w: W) raises:
```

One `Do` per struct, written exactly so.

| | `-> String` | `Writer` |
|---|---|---|
| shown | once, when `Do` returns | at each `w.write(...)` |
| line end | ✅ added, as `print` does | ⚠️ none added |

```python
return "Hello"            # shown: Hello, then a line end

w.write("Hello")          # shown: Hello, and nothing more
w.write("Hello", "\n")    # the line end is yours to write
```

📁 A command is named by its place in `cli_src/`:  
`AddNumbers` in `cli_src/MyTools/Math.mojo` is `MyTools.Math.AddNumbers`.

## Arguments

Always `--Name value`,  in any order.  
The shell cuts the words: one value, one word.

The command line is the struct's init:  
`AddNumbers(A=1, B=2)` is written `--A 1 --B 2`.

| field type | written |
|---|---|
| `Int`, `Float64`, `Bool` | `--A 7`, `--R 1.5`, `--Flag True` |
| `String` | `--Name Bag`, `--Name 'a big Bag'` |
| `Optional[X]` | once, or left out |
| `List[X]` | once per value: `--N 1 --N 2` |

`X` is `Int`, `Float64`, `Bool` or `String`.  

❌ A wrong value stops before `Do`,  
and names the argument:

```
--B: two is not an Int
--A: wanted once, given 0 times
--C: unknown argument
```

## Help

```
./app                                   the app
./app MyTools.Math                      a file, or a package
./app MyTools.Math.AddNumbers --help    a command
```

## Doc page

✍️ `generate` also writes `cli_out/doc.md`,  
from the same docstrings as the toolkit's help.

Example of one command in it:

````markdown
#### MyTools.Math.AddNumbers

Adds two numbers.

```
./app MyTools.Math.AddNumbers --A <Int> --B <Int>
```

| argument | type | given | help |
|---|---|---|---|
| `--A` | `Int` | once | The first number. |
| `--B` | `Int` | once | The second number. |
````

## How it works

`cli_structs.py` is the whole tool.  
For `generate`:

1. 📁 It reads `cli_src/` with `mojo doc`.
2. ▶️ It keeps structs marked `[App.Command].`
3. ✍️ It writes `doc.md`, and `app.mojo`:  
   the help as texts, one function per command, and a `main`.

One generated command in `app.mojo`:

```python
# Import struct from toolkit
from cli_src.MyTools.Math import AddNumbers as MyTools_Math_AddNumbers

# Wrapper on the same struct:
def run_MyTools_Math_AddNumbers[W: Writer](args: Args, mut w: W) raises:
    var known: List[String] = ["A", "B"]
    args.only(known)
    w.write(MyTools_Math_AddNumbers(
        A=one[Int](args, "A"),
        B=one[Int](args, "B"),
    ).Do(), "\n")
```
✅ The struct is built by its own `__init__`.

## Example

🧰 `toolkits/example/` is a toolkit with six commands.

```
pixi run generate example
pixi run build example
./toolkits/example/cli_out/app
```

To see "print as you go", a line each second:

```
./toolkits/example/cli_out/app MyTools.Math.CountTo --Number 3
```

✅ The tests make, generate, build and run toolkits,  
the example included:

```
pixi run test
```

## Limits

- ⚠️ field types: those in the table.  
  (No `Tuple`, no `Array`, no list of lists)
- ⚠️ a build error from 🔥 Mojo points into `app.mojo`.  
  (`build` adds which command it is in)
- ⚠️ the help is fixed when `app.mojo` is written

## Licence

MIT, see `LICENSE`.  

This cli_structs uses mojo,  
see the license for mojo,  
on the Modular git repo:  
https://github.com/modular/modular/tree/main/Licenses

This tool uses mojo 1.2,  
the license is:  
Apache License v2.0 with LLVM Exceptions.  
(https://github.com/modular/modular/blob/main/Licenses/APACHE_LICENSE)

## Roadmap

It's just folders and mojo structs,  
with fields and docstring.

Everything is derived from the command:  
`mojo doc`  
which returns json.

I want it to be and stay in phase with mojo,  
all the way!  
(an opinion, that seem to be coherent)

Why would the tool need to change,  
since def, struct, and docstring,  
are all it needs to work with !?  

### Cycle
- Feedbacks
- Fix bugs
- Adapt

Once enough feedbacks comes:  
- ⬜️ Say that the tool will never change.  

## What is success
That peoples find it useful:  
from experts to newcomers.  

## Out of scope
- Theming  

## In-scope 
- ✅ Streaming results  
  (print as you go: the `Writer` line of `Do`)  
  (tested by writing into a `String`)

## Code budget
1000 loc of mojo  
1000 loc of python  
(tests and examples do not count)

&nbsp;

---

&nbsp;

<div align=right>


<img src="./generated_logo.svg" width=256 height=256/>

 `./build_logo.py`  
 (SVG builder script)

⬆️ An bag of tools,  
summer style,  
bracelet,  
tree.  
 </div>