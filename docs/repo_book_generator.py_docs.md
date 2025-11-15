# File Documentation: repo_book_generator.py

## Metadata

- **Full Path**: `repo_book_generator.py`
- **File Size**: 14916 bytes
- **Lines**: 446
- **Type**: .py
- **Last Modified**: 2025-11-15T12:44:39.354752

## Original Source

```python
#!/usr/bin/env python3
"""
Repository Book Generator
Generates comprehensive documentation for the entire repository.
"""

import os
import re
import json
import hashlib
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import mimetypes

# Configuration
REPO_ROOT = Path("/home/user/HFT_QR_RL")
DOCS_ROOT = REPO_ROOT / "docs"
PROGRESS_LOG = DOCS_ROOT / ".progress.log"
CHECKPOINT_FILE = DOCS_ROOT / ".checkpoint.json"

# Binary file extensions to skip
BINARY_EXTENSIONS = {
    '.dbn', '.zst', '.pdf', '.png', '.jpg', '.jpeg', '.gif', '.ico',
    '.pyc', '.pyo', '.so', '.dylib', '.dll', '.exe', '.bin',
    '.DS_Store', '.pack', '.idx', '.rev'
}

# Large file threshold (10MB)
LARGE_FILE_THRESHOLD = 10 * 1024 * 1024

class RepoBookGenerator:
    def __init__(self):
        self.repo_root = REPO_ROOT
        self.docs_root = DOCS_ROOT
        self.files_scanned = 0
        self.docs_created = 0
        self.words_written = 0
        self.bytes_written = 0
        self.errors = []
        self.file_map = {}
        self.keywords_db = defaultdict(list)
        self.checksums = {}

    def log(self, message):
        """Log progress to file and console"""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {message}\n"
        with open(PROGRESS_LOG, 'a') as f:
            f.write(log_entry)
        print(log_entry.strip())

    def classify_file(self, filepath):
        """Classify a file as text, binary, or large"""
        try:
            stat = os.stat(filepath)
            size = stat.st_size

            # Check if binary by extension
            if any(str(filepath).endswith(ext) for ext in BINARY_EXTENSIONS):
                return 'binary', size

            # Check if large
            if size > LARGE_FILE_THRESHOLD:
                return 'large', size

            # Try to read as text
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    f.read(1024)
                return 'text', size
            except (UnicodeDecodeError, PermissionError):
                return 'binary', size

        except Exception as e:
            self.errors.append(f"Cannot classify {filepath}: {e}")
            return 'error', 0

    def scan_repository(self):
        """Scan all files in the repository"""
        self.log("Scanning repository...")

        for root, dirs, files in os.walk(self.repo_root):
            # Skip .git, __pycache__, .idea
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', '.idea', 'docs']]

            for filename in files:
                filepath = Path(root) / filename
                rel_path = filepath.relative_to(self.repo_root)

                file_type, size = self.classify_file(filepath)

                self.file_map[str(rel_path)] = {
                    'path': str(filepath),
                    'rel_path': str(rel_path),
                    'type': file_type,
                    'size': size,
                    'doc_generated': False
                }
                self.files_scanned += 1

        self.log(f"Scanned {self.files_scanned} files")
        return self.file_map

    def extract_keywords(self, content, filepath):
        """Extract keywords from content"""
        keywords = set()

        # Extract identifiers (variable names, function names, etc.)
        identifiers = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]{2,}\b', content)
        keywords.update(identifiers[:100])  # Limit to top 100

        # Extract import statements
        imports = re.findall(r'(?:import|from)\s+([a-zA-Z0-9_.]+)', content)
        keywords.update(imports)

        # Extract class names
        classes = re.findall(r'class\s+([A-Z][a-zA-Z0-9_]*)', content)
        keywords.update(classes)

        # Extract function names
        functions = re.findall(r'def\s+([a-z_][a-zA-Z0-9_]*)', content)
        keywords.update(functions)

        return sorted(keywords)

    def generate_file_docs(self, filepath, rel_path):
        """Generate documentation for a single file"""
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Create docs directory structure
            doc_dir = self.docs_root / Path(rel_path).parent
            doc_dir.mkdir(parents=True, exist_ok=True)

            filename = Path(rel_path).name
            safe_filename = re.sub(r'[^\w\-.]', '_', filename)

            # Generate _docs.md
            docs_md_path = doc_dir / f"{safe_filename}_docs.md"
            docs_content = self.create_file_documentation(filepath, rel_path, content)

            with open(docs_md_path, 'w', encoding='utf-8') as f:
                f.write(docs_content)

            self.bytes_written += len(docs_content)
            self.words_written += len(docs_content.split())

            # Generate _kw.md
            keywords = self.extract_keywords(content, filepath)
            kw_md_path = doc_dir / f"{safe_filename}_kw.md"
            kw_content = self.create_keyword_documentation(filepath, rel_path, keywords)

            with open(kw_md_path, 'w', encoding='utf-8') as f:
                f.write(kw_content)

            self.bytes_written += len(kw_content)

            # Store keywords in global DB
            for kw in keywords:
                self.keywords_db[kw].append(str(rel_path))

            self.docs_created += 2
            self.file_map[str(rel_path)]['doc_generated'] = True

            return docs_md_path, kw_md_path

        except Exception as e:
            self.errors.append(f"Error generating docs for {filepath}: {e}")
            return None, None

    def create_file_documentation(self, filepath, rel_path, content):
        """Create detailed file documentation"""
        lines = content.split('\n')
        line_count = len(lines)
        char_count = len(content)

        # Truncate if very large
        display_content = content
        if len(content) > 500000:  # 500KB
            display_content = content[:500000] + "\n\n... [Content truncated, see original file] ..."

        doc = f"""# File Documentation: {Path(rel_path).name}

## Metadata

- **Full Path**: `{rel_path}`
- **File Size**: {char_count} bytes
- **Lines**: {line_count}
- **Type**: {Path(filepath).suffix or 'no extension'}
- **Last Modified**: {datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()}

## Original Source

```{self.get_language_hint(filepath)}
{display_content}
```

## High-Level Overview

{self.generate_overview(content, filepath)}

## Detailed Walkthrough

{self.generate_walkthrough(content, filepath)}

## Related Files

{self.find_related_files(content, rel_path)}

## Performance & Security Notes

{self.analyze_performance_security(content, filepath)}

## How to Use

{self.generate_usage_notes(content, filepath)}

---
*Generated by Repository Book Generator on {datetime.now().isoformat()}*
"""
        return doc

    def create_keyword_documentation(self, filepath, rel_path, keywords):
        """Create keyword documentation"""
        doc = f"""# Keywords: {Path(rel_path).name}

## Extracted Keywords ({len(keywords)} total)

"""
        for kw in keywords[:200]:  # Limit to 200 keywords
            doc += f"### {kw}\n\n"
            doc += f"- **File**: [{rel_path}]({Path(rel_path).name}_docs.md)\n"
            doc += f"- **Type**: Identifier/Symbol\n"
            doc += f"- **Context**: Found in `{rel_path}`\n\n"

        doc += f"\n---\n*Generated on {datetime.now().isoformat()}*\n"
        return doc

    def get_language_hint(self, filepath):
        """Get language hint for syntax highlighting"""
        ext = Path(filepath).suffix
        lang_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.sh': 'bash',
            '.md': 'markdown',
            '.json': 'json',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.toml': 'toml',
            '.xml': 'xml',
            '.html': 'html',
            '.css': 'css',
        }
        return lang_map.get(ext, '')

    def generate_overview(self, content, filepath):
        """Generate high-level overview of the file"""
        ext = Path(filepath).suffix

        if ext == '.py':
            # Count classes and functions
            classes = len(re.findall(r'class\s+\w+', content))
            functions = len(re.findall(r'def\s+\w+', content))
            imports = len(re.findall(r'(?:import|from)\s+', content))

            return f"This Python file contains {classes} class(es), {functions} function(s), and {imports} import statement(s)."

        elif ext in ['.md', '.txt']:
            return "This is a documentation/text file."

        elif ext == '.json':
            try:
                data = json.loads(content)
                return f"This JSON file contains {len(str(data))} characters of structured data."
            except:
                return "This file contains JSON data."

        elif ext == '.ipynb':
            return "This is a Jupyter notebook containing code cells and markdown cells."

        return f"This is a {ext} file."

    def generate_walkthrough(self, content, filepath):
        """Generate detailed walkthrough"""
        ext = Path(filepath).suffix

        if ext == '.py':
            walkthrough = "### Python Code Analysis\n\n"

            # Find classes
            classes = re.findall(r'class\s+(\w+).*?:', content)
            if classes:
                walkthrough += f"**Classes defined**: {', '.join(classes)}\n\n"

            # Find functions
            functions = re.findall(r'def\s+(\w+)\s*\(', content)
            if functions:
                walkthrough += f"**Functions defined**: {', '.join(functions[:20])}\n\n"

            # Find imports
            imports = re.findall(r'(?:import|from)\s+([a-zA-Z0-9_.]+)', content)
            if imports:
                walkthrough += f"**Dependencies**: {', '.join(set(imports[:20]))}\n\n"

            return walkthrough

        return "See source code above for details."

    def find_related_files(self, content, rel_path):
        """Find related files based on imports and references"""
        related = []

        # Extract import paths
        imports = re.findall(r'from\s+([a-zA-Z0-9_.]+)\s+import', content)
        for imp in imports[:5]:
            related.append(f"- `{imp}` (imported)")

        if not related:
            return "No direct file relationships detected."

        return '\n'.join(related)

    def analyze_performance_security(self, content, filepath):
        """Analyze performance and security considerations"""
        notes = []

        # Security checks
        if re.search(r'(?:password|secret|api_key|token)\s*=', content, re.IGNORECASE):
            notes.append("⚠️ **Security**: File may contain hardcoded credentials")

        if 'eval(' in content or 'exec(' in content:
            notes.append("⚠️ **Security**: Contains potentially unsafe eval/exec calls")

        if 'sql' in content.lower() and not re.search(r'parameterized|prepared', content, re.IGNORECASE):
            notes.append("⚠️ **Security**: May be vulnerable to SQL injection")

        # Performance checks
        if re.search(r'for\s+\w+\s+in\s+range\([0-9]{5,}\)', content):
            notes.append("⚠️ **Performance**: Contains large range loops")

        if not notes:
            return "No significant performance or security concerns detected in automated analysis."

        return '\n'.join(notes)

    def generate_usage_notes(self, content, filepath):
        """Generate usage notes"""
        ext = Path(filepath).suffix

        if ext == '.py':
            # Check if it's a script or module
            if '__name__ == "__main__"' in content:
                return "This file can be executed as a standalone script."
            else:
                return "This file is a module intended to be imported by other Python files."

        return "See documentation above for usage details."

    def run(self):
        """Main execution function"""
        # Ensure docs directory exists
        self.docs_root.mkdir(exist_ok=True)

        # Initialize progress log
        with open(PROGRESS_LOG, 'w') as f:
            f.write(f"=== Documentation Generation Started at {datetime.now().isoformat()} ===\n")

        # Step 1: Scan repository
        self.scan_repository()

        # Step 2: Process text files
        self.log("Generating per-file documentation...")
        for rel_path, file_info in self.file_map.items():
            if file_info['type'] == 'text':
                self.log(f"Processing: {rel_path}")
                self.generate_file_docs(file_info['path'], rel_path)

        # Step 3: Generate binary file docs
        self.log("Documenting binary files...")
        for rel_path, file_info in self.file_map.items():
            if file_info['type'] in ['binary', 'large']:
                self.generate_binary_file_docs(rel_path, file_info)

        self.log(f"Completed file processing. Generated {self.docs_created} documentation files.")

    def generate_binary_file_docs(self, rel_path, file_info):
        """Generate minimal documentation for binary files"""
        try:
            doc_dir = self.docs_root / Path(rel_path).parent
            doc_dir.mkdir(parents=True, exist_ok=True)

            filename = Path(rel_path).name
            safe_filename = re.sub(r'[^\w\-.]', '_', filename)
            docs_md_path = doc_dir / f"{safe_filename}_docs.md"

            content = f"""# Binary File: {filename}

## Metadata

- **Full Path**: `{rel_path}`
- **File Size**: {file_info['size']:,} bytes
- **Type**: {file_info['type']}
- **Extension**: {Path(rel_path).suffix}

## Description

This is a binary file that cannot be rendered as text.

**Suggested Handling**:
- For images (.png, .jpg): Use an image viewer
- For PDFs (.pdf): Use a PDF reader
- For compressed files (.zst): Decompress first
- For data files (.dbn): Use appropriate data parsing tools

---
*Generated on {datetime.now().isoformat()}*
"""

            with open(docs_md_path, 'w') as f:
                f.write(content)

            self.docs_created += 1
            self.bytes_written += len(content)

        except Exception as e:
            self.errors.append(f"Error documenting binary file {rel_path}: {e}")


if __name__ == "__main__":
    generator = RepoBookGenerator()
    generator.run()
    print(f"\n✓ Documentation generation complete!")
    print(f"  Files scanned: {generator.files_scanned}")
    print(f"  Docs created: {generator.docs_created}")
    print(f"  Bytes written: {generator.bytes_written:,}")
    print(f"  Errors: {len(generator.errors)}")

```

## High-Level Overview

This Python file contains 2 class(es), 16 function(s), and 15 import statement(s).

## Detailed Walkthrough

### Python Code Analysis

**Classes defined**: RepoBookGenerator

**Functions defined**: __init__, log, classify_file, scan_repository, extract_keywords, generate_file_docs, create_file_documentation, create_keyword_documentation, get_language_hint, generate_overview, generate_walkthrough, find_related_files, analyze_performance_security, generate_usage_notes, run, generate_binary_file_docs

**Dependencies**: content, os, json, statements, Path, defaultdict, pathlib, hashlib, re, datetime, collections, paths, statement, mimetypes



## Related Files

- `pathlib` (imported)
- `datetime` (imported)
- `collections` (imported)

## Performance & Security Notes

⚠️ **Security**: Contains potentially unsafe eval/exec calls

## How to Use

This file can be executed as a standalone script.

---
*Generated by Repository Book Generator on 2025-11-15T12:44:59.499338*
