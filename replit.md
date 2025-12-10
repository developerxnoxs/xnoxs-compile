# PyCompiler - Python to Native C Extension Compiler

## Overview
PyCompiler is an advanced tool that compiles Python code to native C extensions (.so on Linux/Mac, .pyd on Windows) using Cython. The compiled code:
- Can be imported and executed by Python just like regular modules
- Cannot be decompiled by tools like uncompyle6 or decompyle3
- Runs faster than interpreted Python code
- Supports multiple optimization levels and obfuscation options

## Project Structure
```
├── pycompiler.py   # Main compiler tool
├── example.py      # Example Python file for testing
├── src/            # Additional test files
│   ├── utils.py
│   └── math_ops.py
├── output/         # Compiled extensions output directory
├── pycompiler.yaml # Configuration file (optional)
└── replit.md       # This file
```

## Features

### Core Features
- **Single & Batch Compilation** - Compile one file or many at once
- **Recursive Directory** - Compile entire folders with subdirectories
- **Optimization Levels** - 4 levels from debug to maximum performance
- **Obfuscation** - Strip docstrings, comments, and disable debug info
- **Parallel Compilation** - Use multiple CPU cores
- **Clean Mode** - Remove build artifacts easily
- **Verification** - Test that compiled modules can be imported

### New Features (December 2025)
- **Config File Support** - YAML, JSON, or TOML configuration files
- **Watch Mode** - Auto-recompile on file changes
- **Incremental Compilation** - Only recompile changed files (checksum-based)
- **Progress Bar** - Visual progress for batch compilation
- **JSON Output** - Machine-readable output for CI/CD integration
- **Logging System** - Configurable log levels and log files
- **Dry-Run Mode** - Preview what would be compiled
- **Pre/Post Hooks** - Run custom commands before/after compilation
- **Type Hints (.pyi)** - Generate stub files for IDE support
- **Performance Reporting** - Compile time and size statistics
- **Enhanced Obfuscation** - Multiple obfuscation levels with embedsig control
- **Wheel Package** - Create distributable Python packages

## Usage

### Basic Compilation
```bash
python pycompiler.py script.py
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
```

### Batch Compilation
```bash
# Compile multiple files
python pycompiler.py file1.py file2.py file3.py -o ./dist

# Compile all Python files in a directory
python pycompiler.py ./src -o ./dist

# Recursive compilation (include subdirectories)
python pycompiler.py ./src -r -o ./dist

# Exclude specific paths
python pycompiler.py ./src -r --exclude ./src/tests -o ./dist
```

### Optimization Levels
```bash
# Debug mode (no optimization)
python pycompiler.py script.py -O0

# Basic optimization
python pycompiler.py script.py -O1

# Standard optimization (default)
python pycompiler.py script.py -O2

# Maximum optimization
python pycompiler.py script.py -O3
```

### Obfuscation Options
```bash
# No obfuscation (default)
python pycompiler.py script.py --obfuscate none

# Strip docstrings and comments
python pycompiler.py script.py --obfuscate light

# Light + disable line numbers
python pycompiler.py script.py --obfuscate medium

# Maximum obfuscation
python pycompiler.py script.py --obfuscate heavy
```

### Parallel Compilation
```bash
# Use 4 parallel workers
python pycompiler.py ./src -r -o ./dist -j4
```

### Clean Mode
```bash
# Clean build artifacts in current directory
python pycompiler.py --clean

# Clean specific directory
python pycompiler.py --clean ./output

# Clean recursively
python pycompiler.py --clean ./project -r
```

### Configuration File
```bash
# Create a sample config file
python pycompiler.py --init

# Use config file
python pycompiler.py --config pycompiler.yaml
```

Sample `pycompiler.yaml`:
```yaml
sources:
  - ./src
output: ./dist
recursive: true
optimize: 2
obfuscate: none
parallel: 4
incremental: true
generate_stubs: false
exclude:
  - ./src/tests
hooks:
  pre_compile: ""
  post_compile: ""
logging:
  level: INFO
  file: ""
```

### Watch Mode (Auto-Compile)
```bash
# Watch directory for changes
python pycompiler.py --watch ./src -o ./dist

# Watch with optimization
python pycompiler.py --watch ./src -o ./dist -O3 --obfuscate light
```

### Incremental Compilation
```bash
# Only compile changed files
python pycompiler.py ./src -r -o ./dist --incremental
```

### Dry-Run Mode
```bash
# Preview what would be compiled
python pycompiler.py ./src -r --dry-run
```

### JSON Output (for CI/CD)
```bash
# Output as JSON
python pycompiler.py ./src -r --json

# Save report to file
python pycompiler.py ./src -r --json-file report.json
```

### Type Hints Preservation
```bash
# Generate .pyi stub files
python pycompiler.py script.py --stubs -o ./dist
```

### Pre/Post Compilation Hooks
```bash
# Run commands before and after compilation
python pycompiler.py script.py --pre-hook "echo Starting" --post-hook "echo Done"
```

### Wheel Package Creation
```bash
# Create wheel package
python pycompiler.py ./src -r --wheel -o ./dist --package-name mypackage --package-version 1.0.0
```

### Logging
```bash
# Set log level
python pycompiler.py script.py --log-level DEBUG

# Log to file
python pycompiler.py script.py --log-file compile.log
```

### Full Example
```bash
# Maximum protection: O3 optimization + heavy obfuscation + incremental
python pycompiler.py ./src -r -o ./dist -O3 --obfuscate extreme -j4 --incremental --stubs --verify
```

## Command Line Options

| Option | Description |
|--------|-------------|
| `sources` | Python source file(s) or directory |
| `-o, --output` | Output directory (default: same as source) |
| `-v, --verbose` | Show detailed output |
| `-r, --recursive` | Recursively compile directories |
| `-O, --optimize` | Optimization level (0-3, default: 2) |
| `--obfuscate` | Obfuscation level (none/light/medium/heavy) |
| `-j, --jobs` | Parallel compilation workers |
| `--keep-c` | Keep generated C source file |
| `--verify` | Verify compiled modules can be imported |
| `--exclude` | Exclude paths from compilation |
| `--clean` | Clean build artifacts |
| `--config` | Path to configuration file |
| `--init` | Create sample configuration file |
| `--watch` | Watch mode (auto-compile on changes) |
| `--incremental` | Only compile changed files |
| `--dry-run` | Preview without compiling |
| `--json` | Output as JSON |
| `--json-file` | Save JSON report to file |
| `--stubs` | Generate .pyi stub files |
| `--wheel` | Create wheel package |
| `--package-name` | Package name for wheel |
| `--package-version` | Package version for wheel |
| `--pre-hook` | Command before compilation |
| `--post-hook` | Command after compilation |
| `--log-level` | Logging level (DEBUG/INFO/WARNING/ERROR) |
| `--log-file` | Log file path |
| `--no-progress` | Disable progress bar |

## Optimization Levels Explained

| Level | Description | Use Case |
|-------|-------------|----------|
| O0 | Debug mode | Debugging, development |
| O1 | Basic | Testing |
| O2 | Standard | Normal usage (default) |
| O3 | Maximum | Production, performance critical |

## Obfuscation Levels Explained

| Level | What it does |
|-------|--------------|
| none | Nothing |
| light | Strips docstrings and comments |
| medium | Light + disables line number info |
| heavy | Medium + disables embedsig (signature embedding) |

## Using Compiled Modules

After compilation, import the module directly:

```python
import sys
sys.path.insert(0, './output')
import example

print(example.greet("World"))
print(example.calculate_factorial(10))
```

## Dependencies
- Python 3.11+
- Cython
- setuptools
- GCC/Clang (C compiler)
- PyYAML (optional, for YAML config)
- watchdog (optional, for watch mode)
- tqdm (optional, for progress bar)

## Recent Changes
- December 2025: Major update with 12+ new features
  - Config file support (YAML/JSON/TOML)
  - Watch mode for auto-compilation
  - Incremental compilation
  - Progress bar with tqdm
  - JSON output for CI/CD
  - Logging system
  - Dry-run mode
  - Pre/post compilation hooks
  - Type hints preservation (.pyi)
  - Performance reporting
  - Enhanced obfuscation (extreme level)
  - Wheel package generation

## User Preferences
- Default optimization level: 2
- Default obfuscation: none
