# PyCompiler - Python to Native C Extension Compiler

## Overview
PyCompiler is a tool that compiles Python code to native C extensions (.so on Linux/Mac, .pyd on Windows) using Cython. The compiled code:
- Can be imported and executed by Python just like regular modules
- Cannot be decompiled by tools like uncompyle6 or decompyle3
- Runs faster than interpreted Python code

## Project Structure
```
├── pycompiler.py   # Main compiler tool
├── example.py      # Example Python file for testing
├── output/         # Compiled extensions output directory
└── replit.md       # This file
```

## Usage

### Basic Compilation
```bash
python pycompiler.py source_file.py
```

### With Options
```bash
# Compile with custom output directory
python pycompiler.py script.py -o ./compiled

# Compile with verbose output
python pycompiler.py script.py -v

# Compile and verify the module can be imported
python pycompiler.py script.py --verify

# Keep the generated C source file
python pycompiler.py script.py --keep-c

# Full example
python pycompiler.py example.py -o ./output -v --verify
```

### Command Line Options
- `source`: Python source file to compile (required)
- `-o, --output`: Output directory (default: same as source)
- `-v, --verbose`: Show detailed compilation output
- `--keep-c`: Keep generated C source file
- `--verify`: Verify compiled module can be imported

## How It Works
1. Takes a Python (.py) file as input
2. Converts it to Cython (.pyx) format
3. Generates a setup.py for building
4. Compiles using Cython to generate C code
5. Compiles C code to a native shared library (.so/.pyd)
6. Optionally verifies the module can be imported

## Using Compiled Modules
After compilation, you can import the module directly:

```python
# Instead of: import example
# Use the compiled version (no .py file needed):
import example  # Python will find the .so file

# All functions and classes work normally
print(example.greet("World"))
print(example.calculate_factorial(10))
```

## Dependencies
- Python 3.11+
- Cython
- setuptools
- GCC/Clang (C compiler)

## Recent Changes
- Initial implementation (December 2025)
