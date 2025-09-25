#!/usr/bin/python3
#PYTHON_ARGCOMPLETE_OK
# 
# psoft/main.py
#
# (psoft - the project softlinker)

import argcomplete, argparse
import os
import sys
import shutil
from pathlib import Path

PSOFT_FILE = ".psoft"

# --- Logging Helpers ---
def log_info(message, quiet=False):
    """Prints an info message unless in quiet mode."""
    if not quiet:
        print(message)

def log_error(message):
    """Prints an error message to stderr."""
    print(f"psoft: error: {message}", file=sys.stderr)

# --- Core Logic Helpers ---
def find_psoft_root(start_path):
    """
    Searches up the directory tree from start_path to find the .psoft file.

    Returns: A tuple (psoft_root_dir, origin_dir_path) or (None, None) if not found.
    Raises: SystemExit if multiple .psoft files files are found in the hierarchy.
    """
    current_path = Path(start_path).resolve()
    found_psofts = []

    # Walk up to the root directory
    while current_path != current_path.parent:
        psoft_path = current_path / PSOFT_FILE
        if psoft_path.is_file():
            found_psofts.append(psoft_path)
        current_path = current_path.parent

    # Check the root directory itself
    if (current_path / PSOFT_FILE).is_file():
        found_psofts.append(current_path / PSOFT_FILE)

    if len(found_psofts) > 1:
        log_error(
            """\
            Multiple .psoft files found in the directory hierarchy. This is an \
            unsupported configuration. \
            """
        )
        for p in found_psofts:
            log_error(f"  - Found at: {p}")
        sys.exit(1)

    if not found_psofts:
        return None, None

    psoft_file = found_psofts[0]
    psoft_root = psoft_file.parent
    with open(psoft_file, 'r') as f:
        origin_dir = f.read().strip()

    return psoft_root, Path(origin_dir)

def get_corresponding_origin_path(psoft_root, origin_root, dest_path):
    """Calculates the path in the origin that corresponds to a path in the destination."""
    dest_path = Path(dest_path).resolve()
    relative_path = dest_path.relative_to(psoft_root)
    return origin_root / relative_path


# --- Subcommand Handlers ---
def handle_clone(args):
    origin_dir = Path(args.origin_dir).resolve()
    dest_dir = Path(args.dest_dir).resolve()
    log_info(f"Cloning '{origin_dir}' into '{dest_dir}'...", args.quiet)

    if not origin_dir.is_dir():
        log_error(f"Origin directory '{origin_dir}' does not exist or is not a directory.")
        sys.exit(1)

    if dest_dir.exists():
        if (dest_dir / PSOFT_FILE).exists():
            log_error(f"Destination directory '{dest_dir}' already contains a '{PSOFT_FILE}' file.")
            sys.exit(1)
        if any(dest_dir.iterdir()):
            log_error(f"Destination directory '{dest_dir}' exists and is not empty. Aborting to prevent overwriting.")
            sys.exit(1)
    
    dest_dir.mkdir(parents=True, exist_ok=True)

    # Create the .psoft file
    psoft_path = dest_dir / PSOFT_FILE
    with open(psoft_path, 'w') as f:
        f.write(str(origin_dir))
    log_info(f"Created '{psoft_path}' tracking origin.", args.quiet)

    # Walk the origin and create symlinks
    for root, _, files in os.walk(origin_dir):
        root_path = Path(root)
        relative_path = root_path.relative_to(origin_dir)
        dest_subdir = dest_dir / relative_path
        dest_subdir.mkdir(exist_ok=True)
        
        for file in files:
            origin_file = root_path / file
            dest_link = dest_subdir / file
            os.symlink(origin_file, dest_link)
            log_info(f"  Linked '{dest_link}' -> '{origin_file}'", args.quiet)

    log_info("Clone complete.", args.quiet)

def handle_touch(args):
    dest_file = Path(args.file).resolve()
    psoft_root, origin_root = find_psoft_root(dest_file.parent)
    
    if not psoft_root:
        log_error(f"No '{PSOFT_FILE}' file found in the parent directories of '{dest_file}'.")
        sys.exit(1)
    
    origin_file = get_corresponding_origin_path(psoft_root, origin_root, dest_file)

    if dest_file.exists() or dest_file.is_symlink():
        log_error(f"File or symlink already exists at destination '{dest_file}'.")
        sys.exit(1)
    if origin_file.exists():
        log_error(f"File already exists in origin at '{origin_file}'. Use 'clone' or check your files.")
        sys.exit(1)

    origin_file.parent.mkdir(parents=True, exist_ok=True)
    origin_file.touch()
    log_info(f"Created empty file at '{origin_file}'", args.quiet)
    
    os.symlink(origin_file, dest_file)
    log_info(f"Linked '{dest_file}' -> '{origin_file}'", args.quiet)


# Add this new function
def handle_mkdir(args):
    dest_dir = Path(args.directory).resolve()
    log_info(f"Creating directory '{dest_dir}'...", args.quiet)

    psoft_root, origin_root = find_psoft_root(dest_dir.parent)
    if not psoft_root:
        log_error(f"No '{PSOFT_FILE}' file found in the parent directories of '{dest_dir}'.")
        sys.exit(1)
    
    origin_dir = get_corresponding_origin_path(psoft_root, origin_root, dest_dir)

    if dest_dir.exists():
        log_error(f"Path already exists at destination '{dest_dir}'.")
        sys.exit(1)
    if origin_dir.exists():
        log_error(f"Path already exists in origin at '{origin_dir}'.")
        sys.exit(1)
        
    # Create directories
    dest_dir.mkdir(parents=True)
    log_info(f"  Created destination directory: '{dest_dir}'", args.quiet)
    origin_dir.mkdir(parents=True)
    log_info(f"  Created origin directory:    '{origin_dir}'", args.quiet)
    log_info("Directory creation complete.", args.quiet)


 # Replace the old handle_store with this one
def handle_store(args):
    dest_path = Path(args.file).resolve()
    
    psoft_root, origin_root = find_psoft_root(dest_path.parent)
    if not psoft_root:
        log_error(f"No '{PSOFT_FILE}' file found in the parent directories of '{dest_path}'.")
        sys.exit(1)

    # --- Recursive Directory Logic ---
    if args.recursive:
        if not dest_path.is_dir():
            log_error(f"Path '{dest_path}' is not a directory. Cannot use --recursive on a file.")
            sys.exit(1)
        
        log_info(f"Recursively storing directory '{dest_path}'...", args.quiet)
        for root, _, files in os.walk(dest_path):
            if not files: continue
            for file in files:
                dest_file = Path(root) / file
                if dest_file.is_symlink(): continue # Skip already linked files

                origin_file = get_corresponding_origin_path(psoft_root, origin_root, dest_file)
                if origin_file.exists():
                    log_error(f"Conflict: origin file '{origin_file}' already exists. Aborting.")
                    sys.exit(1)
                
                origin_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dest_file), str(origin_file))
                os.symlink(origin_file, dest_file)
                log_info(f"  Stored and linked '{dest_file}'", args.quiet)
        log_info("Recursive store complete.", args.quiet)
        return

    # --- Single File Logic (existing logic) ---
    if dest_path.is_dir():
        log_error(f"Path '{dest_path}' is a directory. Use the --recursive flag to store directories.")
        sys.exit(1)
    if not dest_path.is_file() or dest_path.is_symlink():
        log_error(f"Path '{dest_path}' is not a regular file.")
        sys.exit(1)

    origin_file = get_corresponding_origin_path(psoft_root, origin_root, dest_path)
    if origin_file.exists():
        log_error(f"A file already exists in the origin at '{origin_file}'. Aborting.")
        sys.exit(1)

    origin_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(dest_path), str(origin_file))
    log_info(f"Moved file to '{origin_file}'", args.quiet)
    
    os.symlink(origin_file, dest_path)
    log_info(f"Relinked '{dest_path}' -> '{origin_file}'", args.quiet)   


def handle_rm(args):
    dest_file = Path(args.file).resolve()
    
    if not dest_file.is_symlink():
        log_error(f"Path '{dest_file}' is not a symlink. 'rm' only works on symlinks.")
        sys.exit(1)

    psoft_root, _ = find_psoft_root(dest_file.parent)
    if not psoft_root:
        log_error(f"No '{PSOFT_FILE}' file found. Cannot determine corresponding origin file.")
        sys.exit(1)
        
    origin_file = Path(os.readlink(dest_file)).resolve()
    
    dest_file.unlink() # Removes the symlink
    log_info(f"Removed symlink '{dest_file}'", args.quiet)
    
    if origin_file.exists():
        origin_file.unlink()
        log_info(f"Removed origin file '{origin_file}'", args.quiet)
    else:
        log_error(f"Warning: Origin file '{origin_file}' was already deleted.")
        
def handle_rmdir(args):
    dest_dir = Path(args.directory).resolve()
    
    if not dest_dir.is_dir() or dest_dir.is_symlink():
        log_error(f"Path '{dest_dir}' is not a directory.")
        sys.exit(1)
    
    if any(dest_dir.iterdir()):
        log_error(f"Directory '{dest_dir}' is not empty. 'rmdir' only works on empty directories.")
        sys.exit(1)
        
    psoft_root, origin_root = find_psoft_root(dest_dir)
    if not psoft_root:
        log_error(f"No '{PSOFT_FILE}' file found. Cannot determine corresponding origin directory.")
        sys.exit(1)
        
    origin_dir = get_corresponding_origin_path(psoft_root, origin_root, dest_dir)
    
    if not origin_dir.is_dir():
         log_error(f"Corresponding origin path '{origin_dir}' is not a directory. State is inconsistent.")
         sys.exit(1)
    
    if any(origin_dir.iterdir()):
        log_error(f"Corresponding origin directory '{origin_dir}' is not empty.")
        sys.exit(1)

    dest_dir.rmdir()
    log_info(f"Removed destination directory '{dest_dir}'", args.quiet)
    origin_dir.rmdir()
    log_info(f"Removed origin directory '{origin_dir}'", args.quiet)

def main():
    parser = argparse.ArgumentParser(
        prog="psoft",
        description="A simple symlink manager. Manages a 'destination' directory of symlinks pointing to an 'origin' directory.",
        epilog="Use 'psoft <command> --help' for more information on a specific command."
    )
    parser.add_argument('-q', '--quiet', action='store_true', help="Suppress informational output.")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Sub-command help")

    # Clone command
    parser_clone = subparsers.add_parser('clone', help='Create a new project from an origin directory.')
    parser_clone.add_argument('origin_dir', help='The directory containing the real files.')
    parser_clone.add_argument('dest_dir', help='The directory where symlinks will be created.')
    parser_clone.set_defaults(func=handle_clone)

    # Touch command
    parser_touch = subparsers.add_parser('touch', help='Create a new empty file in the origin and link to it.')
    parser_touch.add_argument('file', help='The path to the destination file to be created and linked.')
    parser_touch.set_defaults(func=handle_touch)

    
# Store command
    parser_store = subparsers.add_parser('store', help='Move an existing file or directory from destination to origin and replace with link(s).')
    parser_store.add_argument('file', help='The path to the destination file or directory to be stored.')
    # ADD THIS LINE:
    parser_store.add_argument('-r', '--recursive', action='store_true', help='Recursively store a directory and its contents.')
    parser_store.set_defaults(func=handle_store)
    
    # Rm command (remains the same)
    parser_rm = subparsers.add_parser('rm', help='Remove a symlink and its corresponding file in the origin.')
    parser_rm.add_argument('file', help='The symlink to remove.')
    parser_rm.set_defaults(func=handle_rm)
    
    # Rmdir command (remains the same)
    parser_rmdir = subparsers.add_parser('rmdir', help='Remove an empty directory from destination and origin.')
    parser_rmdir.add_argument('directory', help='The empty destination directory to remove.')
    parser_rmdir.set_defaults(func=handle_rmdir)

    # ADD THIS ENTIRE BLOCK:
    # Mkdir command
    parser_mkdir = subparsers.add_parser('mkdir', help='Create a directory in both the origin and destination.')
    parser_mkdir.add_argument('directory', help='The destination directory to create.')
    parser_mkdir.set_defaults(func=handle_mkdir)
    
   
    argcomplete.autocomplete(parser)
    args = parser.parse_args()
    args.func(args)

if __name__ == '__main__':
    main()
