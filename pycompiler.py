#!/usr/bin/env python3
"""
PyCompiler - Python to Native C Extension Compiler

Compiles Python code to C extensions (.so/.pyd) using Cython.
The compiled code can be imported by Python but cannot be decompiled
by tools like uncompyle6 or decompyle3.

Features:
- Single file and batch compilation
- Directory recursive compilation
- Multiple optimization levels
- Obfuscation options for extra protection
- Clean mode for removing build artifacts
"""

import os
import sys
import glob
import shutil
import argparse
import tempfile
import subprocess
from pathlib import Path
from typing import List, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed


OPTIMIZATION_LEVELS = {
    0: {
        "description": "No optimization (debug)",
        "compile_args": ["-O0", "-g", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": True,
            "wraparound": True,
            "cdivision": False,
        }
    },
    1: {
        "description": "Basic optimization",
        "compile_args": ["-O1", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": True,
            "wraparound": True,
        }
    },
    2: {
        "description": "Standard optimization (default)",
        "compile_args": ["-O2", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": False,
            "wraparound": True,
        }
    },
    3: {
        "description": "Maximum optimization",
        "compile_args": ["-O3", "-fPIC"],
        "cython_directives": {
            "language_level": "3",
            "boundscheck": False,
            "wraparound": True,
            "cdivision": True,
        }
    }
}

OBFUSCATION_PRESETS = {
    "none": {
        "description": "No obfuscation",
        "strip_docstrings": False,
        "strip_comments": False,
    },
    "light": {
        "description": "Remove docstrings and comments",
        "strip_docstrings": True,
        "strip_comments": True,
    },
    "medium": {
        "description": "Light + line info disabled",
        "strip_docstrings": True,
        "strip_comments": True,
        "emit_linenums": False,
    },
    "heavy": {
        "description": "Maximum obfuscation + embedsig disabled",
        "strip_docstrings": True,
        "strip_comments": True,
        "emit_linenums": False,
        "embedsig": False,
    }
}


def strip_docstrings_and_comments(source_code: str) -> str:
    """Remove docstrings and comments from Python source code."""
    import tokenize
    import io
    
    result = []
    last_lineno = -1
    last_col = 0
    
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source_code).readline)
        
        for tok in tokens:
            token_type = tok.type
            token_string = tok.string
            start_line, start_col = tok.start
            end_line, end_col = tok.end
            
            if token_type == tokenize.COMMENT:
                continue
            
            if token_type == tokenize.STRING:
                if last_lineno < start_line:
                    if not result or result[-1].endswith('\n') or result[-1].endswith(':'):
                        continue
            
            if start_line > last_lineno:
                last_col = 0
                if last_lineno != -1:
                    result.append('\n' * (start_line - last_lineno))
            
            if start_col > last_col:
                result.append(' ' * (start_col - last_col))
            
            result.append(token_string)
            last_lineno = end_line
            last_col = end_col
        
        return ''.join(result)
    except:
        return source_code


def create_setup_py(
    module_name: str, 
    source_file: str, 
    build_dir: str,
    opt_level: int = 2,
    obfuscation: str = "none"
) -> str:
    """Generate setup.py for building C extension."""
    opt = OPTIMIZATION_LEVELS.get(opt_level, OPTIMIZATION_LEVELS[2])
    obf = OBFUSCATION_PRESETS.get(obfuscation, OBFUSCATION_PRESETS["none"])
    
    compile_args = opt["compile_args"]
    directives = opt["cython_directives"].copy()
    
    if obf.get("emit_linenums") is False:
        directives["emit_code_comments"] = False
        directives["linetrace"] = False
    
    if obf.get("embedsig") is False:
        directives["embedsignature"] = False
    
    compile_args_str = str(compile_args)
    directives_str = str(directives)
    
    setup_content = f'''
from setuptools import setup
from Cython.Build import cythonize
from setuptools.extension import Extension

extensions = [
    Extension(
        "{module_name}",
        ["{source_file}"],
        extra_compile_args={compile_args_str},
    )
]

setup(
    name="{module_name}",
    ext_modules=cythonize(
        extensions,
        compiler_directives={directives_str},
        annotate=False,
    ),
    zip_safe=False,
)
'''
    setup_path = os.path.join(build_dir, "setup.py")
    with open(setup_path, "w") as f:
        f.write(setup_content)
    return setup_path


def compile_python_to_native(
    source_path: str,
    output_dir: str = None,
    keep_c: bool = False,
    verbose: bool = False,
    opt_level: int = 2,
    obfuscation: str = "none"
) -> Tuple[bool, str]:
    """
    Compile a Python file to a native C extension.
    
    Returns:
        Tuple of (success, message)
    """
    source_path = Path(source_path).resolve()
    
    if not source_path.exists():
        return False, f"Source file not found: {source_path}"
    
    if source_path.suffix != ".py":
        return False, f"Source file must be a .py file: {source_path}"
    
    module_name = source_path.stem
    
    if output_dir is None:
        output_dir = source_path.parent
    else:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
    
    with tempfile.TemporaryDirectory() as build_dir:
        temp_source = os.path.join(build_dir, f"{module_name}.pyx")
        
        obf = OBFUSCATION_PRESETS.get(obfuscation, OBFUSCATION_PRESETS["none"])
        if obf.get("strip_docstrings") or obf.get("strip_comments"):
            with open(source_path, 'r') as f:
                source_code = f.read()
            processed_code = strip_docstrings_and_comments(source_code)
            with open(temp_source, 'w') as f:
                f.write(processed_code)
        else:
            shutil.copy(source_path, temp_source)
        
        create_setup_py(module_name, f"{module_name}.pyx", build_dir, opt_level, obfuscation)
        
        if verbose:
            print(f"  Compiling {source_path.name}...")
            print(f"  Optimization: Level {opt_level} ({OPTIMIZATION_LEVELS[opt_level]['description']})")
            print(f"  Obfuscation: {obfuscation} ({OBFUSCATION_PRESETS[obfuscation]['description']})")
        
        cmd = [
            sys.executable, "setup.py",
            "build_ext", "--inplace"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=build_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                error_msg = result.stderr if result.stderr else "Unknown error"
                return False, f"Compilation failed: {error_msg[:200]}"
            
            for file in os.listdir(build_dir):
                if file.endswith((".so", ".pyd")):
                    src = os.path.join(build_dir, file)
                    dst = os.path.join(output_dir, file)
                    shutil.copy2(src, dst)
                    
                    if keep_c:
                        c_file = os.path.join(build_dir, f"{module_name}.c")
                        if os.path.exists(c_file):
                            c_dst = os.path.join(output_dir, f"{module_name}.c")
                            shutil.copy2(c_file, c_dst)
                    
                    return True, dst
            
            return False, "No compiled extension found"
            
        except Exception as e:
            return False, str(e)


def find_python_files(path: str, recursive: bool = False, exclude: List[str] = None) -> List[Path]:
    """Find Python files in a path."""
    path = Path(path).resolve()
    exclude = exclude or []
    exclude_patterns = [Path(e).resolve() for e in exclude]
    
    if path.is_file():
        if path.suffix == ".py":
            return [path]
        return []
    
    if recursive:
        pattern = "**/*.py"
    else:
        pattern = "*.py"
    
    files = []
    for f in path.glob(pattern):
        if f.name.startswith("__"):
            continue
        skip = False
        for excl in exclude_patterns:
            try:
                f.relative_to(excl)
                skip = True
                break
            except ValueError:
                pass
        if not skip:
            files.append(f)
    
    return sorted(files)


def compile_batch(
    sources: List[str],
    output_dir: str = None,
    keep_c: bool = False,
    verbose: bool = False,
    opt_level: int = 2,
    obfuscation: str = "none",
    recursive: bool = False,
    exclude: List[str] = None,
    parallel: int = 1
) -> Tuple[int, int, List[str]]:
    """
    Compile multiple Python files.
    
    Returns:
        Tuple of (success_count, fail_count, list_of_compiled_paths)
    """
    all_files = []
    for source in sources:
        all_files.extend(find_python_files(source, recursive, exclude))
    
    if not all_files:
        print("No Python files found to compile.")
        return 0, 0, []
    
    print(f"Found {len(all_files)} Python file(s) to compile")
    if verbose:
        for f in all_files:
            print(f"  - {f}")
    print()
    
    success_count = 0
    fail_count = 0
    compiled_paths = []
    
    def compile_one(file_path: Path) -> Tuple[Path, bool, str]:
        if output_dir:
            out = output_dir
        else:
            out = str(file_path.parent)
        
        success, message = compile_python_to_native(
            str(file_path), out, keep_c, verbose, opt_level, obfuscation
        )
        return file_path, success, message
    
    if parallel > 1:
        with ThreadPoolExecutor(max_workers=parallel) as executor:
            futures = {executor.submit(compile_one, f): f for f in all_files}
            for future in as_completed(futures):
                file_path, success, message = future.result()
                if success:
                    success_count += 1
                    compiled_paths.append(message)
                    print(f"[OK] {file_path.name} -> {Path(message).name}")
                else:
                    fail_count += 1
                    print(f"[FAIL] {file_path.name}: {message}")
    else:
        for file_path in all_files:
            file_path, success, message = compile_one(file_path)
            if success:
                success_count += 1
                compiled_paths.append(message)
                print(f"[OK] {file_path.name} -> {Path(message).name}")
            else:
                fail_count += 1
                print(f"[FAIL] {file_path.name}: {message}")
    
    return success_count, fail_count, compiled_paths


def verify_module(module_path: str) -> bool:
    """Verify that a compiled module can be imported."""
    module_path = Path(module_path).resolve()
    module_dir = str(module_path.parent)
    module_name = module_path.stem.split(".")[0]
    
    original_path = sys.path.copy()
    
    try:
        if module_dir not in sys.path:
            sys.path.insert(0, module_dir)
        
        if module_name in sys.modules:
            del sys.modules[module_name]
        
        __import__(module_name)
        print(f"Verification: Module '{module_name}' imported successfully")
        return True
        
    except ImportError as e:
        print(f"Verification failed: Cannot import module - {e}")
        return False
    finally:
        sys.path = original_path


def clean_artifacts(path: str, recursive: bool = False, verbose: bool = False) -> int:
    """Clean build artifacts and compiled files."""
    path = Path(path).resolve()
    
    if not path.exists():
        print(f"Path not found: {path}")
        return 0
    
    patterns = [
        "*.so",
        "*.pyd",
        "*.pyc",
        "*.pyo",
        "*.c",
        "__pycache__",
        "*.egg-info",
        "build",
        "dist",
        ".eggs",
    ]
    
    removed_count = 0
    
    if path.is_dir():
        for pattern in patterns:
            if recursive:
                matches = list(path.glob(f"**/{pattern}"))
            else:
                matches = list(path.glob(pattern))
            
            for match in matches:
                if verbose:
                    print(f"Removing: {match}")
                if match.is_dir():
                    shutil.rmtree(match)
                else:
                    match.unlink()
                removed_count += 1
    
    return removed_count


def main():
    parser = argparse.ArgumentParser(
        description="Compile Python files to native C extensions (.so/.pyd)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s script.py                      # Compile single file
  %(prog)s script.py -o ./compiled        # Output to directory
  %(prog)s *.py -o ./compiled             # Compile multiple files
  %(prog)s ./src -r -o ./dist             # Recursive directory compile
  %(prog)s script.py -O3 --obfuscate heavy  # Max optimization + obfuscation
  %(prog)s --clean ./output               # Clean build artifacts
  %(prog)s script.py -j4                  # Parallel compilation (4 workers)

Optimization Levels:
  -O0  Debug mode (no optimization)
  -O1  Basic optimization
  -O2  Standard optimization (default)
  -O3  Maximum optimization (fastest)

Obfuscation Presets:
  none    No obfuscation (default)
  light   Strip docstrings and comments
  medium  Light + disable line numbers
  heavy   Maximum obfuscation

The compiled .so/.pyd files can be imported in Python like normal modules,
but cannot be decompiled by tools like uncompyle6 or decompyle3.
        """
    )
    
    parser.add_argument(
        "sources",
        nargs="*",
        help="Python source file(s) or directory to compile"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output directory (default: same as source)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed output"
    )
    parser.add_argument(
        "--keep-c",
        action="store_true",
        help="Keep generated C source file"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify compiled modules can be imported"
    )
    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Recursively compile directories"
    )
    parser.add_argument(
        "-O", "--optimize",
        type=int,
        choices=[0, 1, 2, 3],
        default=2,
        metavar="LEVEL",
        help="Optimization level (0-3, default: 2)"
    )
    parser.add_argument(
        "--obfuscate",
        choices=["none", "light", "medium", "heavy"],
        default="none",
        help="Obfuscation level (default: none)"
    )
    parser.add_argument(
        "-j", "--jobs",
        type=int,
        default=1,
        help="Number of parallel compilation jobs (default: 1)"
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude paths from compilation (can be used multiple times)"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean build artifacts instead of compiling"
    )
    
    args = parser.parse_args()
    
    if args.clean:
        if not args.sources:
            args.sources = ["."]
        
        print("Cleaning build artifacts...")
        total_removed = 0
        for source in args.sources:
            count = clean_artifacts(source, args.recursive, args.verbose)
            total_removed += count
        
        print(f"Removed {total_removed} artifact(s)")
        sys.exit(0)
    
    if not args.sources:
        parser.print_help()
        sys.exit(1)
    
    print(f"PyCompiler - Python to Native Extension Compiler")
    print(f"Optimization: Level {args.optimize} ({OPTIMIZATION_LEVELS[args.optimize]['description']})")
    print(f"Obfuscation: {args.obfuscate} ({OBFUSCATION_PRESETS[args.obfuscate]['description']})")
    print()
    
    success, fail, compiled_paths = compile_batch(
        args.sources,
        args.output,
        args.keep_c,
        args.verbose,
        args.optimize,
        args.obfuscate,
        args.recursive,
        args.exclude,
        args.jobs
    )
    
    print()
    print(f"Compilation complete: {success} succeeded, {fail} failed")
    
    if args.verify and compiled_paths:
        print()
        print("Verifying compiled modules...")
        for module_path in compiled_paths:
            verify_module(module_path)
    
    sys.exit(0 if fail == 0 else 1)


if __name__ == "__main__":
    main()
