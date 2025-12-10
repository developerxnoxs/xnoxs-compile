#!/usr/bin/env python3
"""
PyCompiler - Python to Native C Extension Compiler

Compiles Python code to C extensions (.so/.pyd) using Cython.
The compiled code can be imported by Python but cannot be decompiled
by tools like uncompyle6 or decompyle3.
"""

import os
import sys
import shutil
import argparse
import tempfile
import subprocess
from pathlib import Path


def create_setup_py(module_name: str, source_file: str, build_dir: str) -> str:
    """Generate setup.py for building C extension."""
    setup_content = f'''
from setuptools import setup
from Cython.Build import cythonize
from setuptools.extension import Extension

extensions = [
    Extension(
        "{module_name}",
        ["{source_file}"],
        extra_compile_args=["-O3", "-fPIC"],
    )
]

setup(
    name="{module_name}",
    ext_modules=cythonize(
        extensions,
        compiler_directives={{
            "language_level": "3",
            "boundscheck": False,
            "wraparound": False,
        }},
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
    verbose: bool = False
) -> bool:
    """
    Compile a Python file to a native C extension.
    
    Args:
        source_path: Path to the Python source file
        output_dir: Directory for output (default: same as source)
        keep_c: Keep generated C file
        verbose: Show detailed output
    
    Returns:
        True if compilation succeeded, False otherwise
    """
    source_path = Path(source_path).resolve()
    
    if not source_path.exists():
        print(f"Error: Source file not found: {source_path}")
        return False
    
    if not source_path.suffix == ".py":
        print(f"Error: Source file must be a .py file: {source_path}")
        return False
    
    module_name = source_path.stem
    
    if output_dir is None:
        output_dir = source_path.parent
    else:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
    
    with tempfile.TemporaryDirectory() as build_dir:
        temp_source = os.path.join(build_dir, f"{module_name}.pyx")
        shutil.copy(source_path, temp_source)
        
        create_setup_py(module_name, f"{module_name}.pyx", build_dir)
        
        if verbose:
            print(f"Compiling {source_path.name} to native extension...")
            print(f"Build directory: {build_dir}")
        
        cmd = [
            sys.executable, "setup.py",
            "build_ext", "--inplace"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=build_dir,
                capture_output=not verbose,
                text=True
            )
            
            if result.returncode != 0:
                print(f"Error: Compilation failed")
                if not verbose and result.stderr:
                    print(result.stderr)
                return False
            
            for file in os.listdir(build_dir):
                if file.endswith((".so", ".pyd")):
                    src = os.path.join(build_dir, file)
                    dst = os.path.join(output_dir, file)
                    shutil.copy2(src, dst)
                    print(f"Success: Created {dst}")
                    
                    if keep_c:
                        c_file = os.path.join(build_dir, f"{module_name}.c")
                        if os.path.exists(c_file):
                            c_dst = os.path.join(output_dir, f"{module_name}.c")
                            shutil.copy2(c_file, c_dst)
                            print(f"Kept C file: {c_dst}")
                    
                    return True
            
            print("Error: No compiled extension found")
            return False
            
        except Exception as e:
            print(f"Error: {e}")
            return False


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
        print(f"Verification: Module '{module_name}' can be imported successfully")
        return True
        
    except ImportError as e:
        print(f"Verification failed: Cannot import module - {e}")
        return False
    finally:
        sys.path = original_path


def main():
    parser = argparse.ArgumentParser(
        description="Compile Python files to native C extensions (.so/.pyd)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s script.py                    # Compile script.py
  %(prog)s script.py -o ./compiled      # Output to ./compiled directory
  %(prog)s script.py --verify           # Compile and verify import
  %(prog)s script.py -v --keep-c        # Verbose mode, keep C file

The compiled .so/.pyd file can be imported in Python like a normal module,
but cannot be decompiled by tools like uncompyle6 or decompyle3.
        """
    )
    
    parser.add_argument(
        "source",
        help="Python source file to compile"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output directory (default: same as source)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed compilation output"
    )
    parser.add_argument(
        "--keep-c",
        action="store_true",
        help="Keep generated C source file"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify compiled module can be imported"
    )
    
    args = parser.parse_args()
    
    success = compile_python_to_native(
        args.source,
        args.output,
        args.keep_c,
        args.verbose
    )
    
    if success and args.verify:
        output_dir = args.output or str(Path(args.source).parent)
        module_name = Path(args.source).stem
        
        for ext in [".cpython-*.so", ".so", ".pyd"]:
            import glob
            pattern = os.path.join(output_dir, f"{module_name}*{ext}")
            matches = glob.glob(pattern)
            if matches:
                verify_module(matches[0])
                break
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
