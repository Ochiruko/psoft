# psoft - The project symlinker

`psoft` is a command-line utility that enables users to manage project build files
separately from binaries by symlinking to the source files. This is primarily useful
when sharing storage between multiple systems with incompatible binaries and build
files, like Linux and MacOS. I developed this operation to enable me to share work
between MacOS and Asahi Linux.


## How it works

The idea is to keep all of your source files in an **origin** directory and populate
a **destination** directory with symlinks that mirror the origin's structure.

`psoft` manages this relationship using the `.psoft` dotfile, which it places in the
root of the destination directory. This file simply contains the path to the origin,
allowing `psoft` commands to work from anywhere inside the destination tree.

**Warning**: Nesting `psoft`-managed directories is not supported and will cause an error.

## Installation

1. Clone this repository:
```bash
git clone [https://github.com/ochiruko/psoft.git](https://github.com/ochiruko/psoft.git)
cd psoft
```

2. Install using pip. The `.` refers to the current directory.
```bash
pip install .
```

This will install the `psoft` command and its man page (`man psoft`) on your system.

## Usage

### `psoft clone <origin-dir> <dest-dir>`

Initializes a new project. This is the first command you'll typically run.

**For example**:

```bash
# Create a portable source directory
pwd
# OUTPUT: /Users/bongk/Documents

mkdir portable/hello-world
echo 'main = print "Hello world!"' > portable/hello-world/HelloWorld.hs

# initialize the project
psoft clone portable/hello-world nonportable/hello-world
ghc nonportable/hello-world/HelloWorld.hs
nonportable/hello-world/a.out
# OUTPUT: Hello World!
```

After running this, you will have a symlink from portable/hello-world/HelloWorld.hs
pointing to nonportable/hello-world/HelloWorld.hs, as well as a
nonportable/hello-world/.psoft file containing
"/Users/bongk/Documents/portable/hello-world/".

### `psoft touch <path/to/file>`

Creates a new, empty file in the origin and links to it.

```bash
pwd
# OUTPUT: /Users/bongk/Documents/nonportable

psoft touch hello-world/.gitignore
echo "*.out" > .gitignore
cat ~/Documents/portable/hello-world/.gitignore
# OUTPUT: *.out
```

### `psoft store <path/to/file>`

Moves an existing file into the origin and replaces it with a symlink.

```bash
pwd
# OUTPUT: /Users/bongk/Documents/nonportable/hello-world

cabal init
# ... manual configuration
# ...
# ...

psoft store hello-world.cabal
```

### `psoft rm <path/to/file>`

Removes a symlink *and* its corresponding file in the origin.

```bash
pwd
# OUTPUT: /Users/bongk/Documents/nonportable/hello-world

psoft rm LICENSE.txt
```

### `psoft rmdir <path/to/dir>`
Removes an empty directory from both the destination and origin.

