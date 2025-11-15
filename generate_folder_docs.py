#!/usr/bin/env python3
"""
Folder Documentation Generator
Creates index.md, doc.md, and sub.md for each folder
"""

import os
import re
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict

REPO_ROOT = Path("/home/user/HFT_QR_RL")
DOCS_ROOT = REPO_ROOT / "docs"

class FolderDocGenerator:
    def __init__(self):
        self.repo_root = REPO_ROOT
        self.docs_root = DOCS_ROOT
        self.folder_count = 0

    def get_all_folders(self):
        """Get all folders in the repository"""
        folders = set()
        for root, dirs, files in os.walk(self.repo_root):
            # Skip .git, __pycache__, .idea, docs
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', '.idea']]

            rel_path = Path(root).relative_to(self.repo_root)
            if rel_path != Path('.') and rel_path != Path('docs'):
                folders.add(rel_path)

        return sorted(folders)

    def get_folder_contents(self, folder_rel_path):
        """Get direct children of a folder"""
        folder_path = self.repo_root / folder_rel_path

        files = []
        subfolders = []

        try:
            for item in sorted(os.listdir(folder_path)):
                if item in ['.git', '__pycache__', '.idea', 'docs', '.DS_Store']:
                    continue

                item_path = folder_path / item
                if item_path.is_file():
                    files.append(item)
                elif item_path.is_dir():
                    subfolders.append(item)
        except PermissionError:
            pass

        return files, subfolders

    def create_index_md(self, folder_rel_path, files, subfolders):
        """Create index.md for a folder"""
        doc_folder = self.docs_root / folder_rel_path
        doc_folder.mkdir(parents=True, exist_ok=True)

        index_path = doc_folder / "index.md"

        content = f"""# Index: {folder_rel_path}

## Overview

This directory contains {len(files)} file(s) and {len(subfolders)} subfolder(s).

"""

        if subfolders:
            content += "## Subdirectories\n\n"
            for subfolder in subfolders:
                subfolder_path = folder_rel_path / subfolder
                content += f"- [{subfolder}/]({subfolder}/index.md)\n"
            content += "\n"

        if files:
            content += "## Files\n\n"
            for file in files:
                safe_filename = re.sub(r'[^\w\-.]', '_', file)
                content += f"- [{file}]({safe_filename}_docs.md)\n"
            content += "\n"

        content += f"""
---
*Generated on {datetime.now().isoformat()}*
"""

        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return index_path

    def create_doc_md(self, folder_rel_path, files, subfolders):
        """Create doc.md for a folder (narrative context)"""
        doc_folder = self.docs_root / folder_rel_path
        doc_folder.mkdir(parents=True, exist_ok=True)

        doc_path = doc_folder / "doc.md"

        # Analyze folder purpose
        folder_name = Path(folder_rel_path).name

        purpose = self.infer_folder_purpose(folder_name, files)

        content = f"""# Documentation: {folder_rel_path}

## Folder Purpose

{purpose}

## Contents Summary

This directory contains:
- **Files**: {len(files)}
- **Subdirectories**: {len(subfolders)}

"""

        # Categorize files by type
        file_types = defaultdict(list)
        for file in files:
            ext = Path(file).suffix or 'no-extension'
            file_types[ext].append(file)

        if file_types:
            content += "## File Types\n\n"
            for ext, file_list in sorted(file_types.items()):
                content += f"### {ext} files ({len(file_list)})\n\n"
                for file in file_list[:10]:  # Limit to 10 per type
                    content += f"- `{file}`\n"
                if len(file_list) > 10:
                    content += f"- ... and {len(file_list) - 10} more\n"
                content += "\n"

        content += f"""
---
*Generated on {datetime.now().isoformat()}*
"""

        with open(doc_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return doc_path

    def infer_folder_purpose(self, folder_name, files):
        """Infer the purpose of a folder"""
        folder_lower = folder_name.lower()

        if folder_lower in ['tests', 'test']:
            return "This directory contains test files and test-related code."
        elif folder_lower in ['docs', 'documentation']:
            return "This directory contains documentation files."
        elif folder_lower in ['data', 'dataset', 'datasets']:
            return "This directory contains data files and datasets."
        elif folder_lower in ['models', 'model']:
            return "This directory contains model implementations and related code."
        elif folder_lower in ['scripts']:
            return "This directory contains utility scripts and automation tools."
        elif folder_lower in ['notebooks']:
            return "This directory contains Jupyter notebooks for analysis and experimentation."
        elif folder_lower in ['references', 'refs']:
            return "This directory contains reference materials and documentation."
        elif folder_lower in ['src', 'source']:
            return "This directory contains source code files."
        elif folder_lower.endswith('_info'):
            return "This directory contains package metadata and information."
        else:
            # Infer from files
            py_files = sum(1 for f in files if f.endswith('.py'))
            ipynb_files = sum(1 for f in files if f.endswith('.ipynb'))
            json_files = sum(1 for f in files if f.endswith('.json'))

            if py_files > 0:
                return f"This directory contains Python code with {py_files} Python file(s)."
            elif ipynb_files > 0:
                return f"This directory contains Jupyter notebooks with {ipynb_files} notebook(s)."
            elif json_files > 0:
                return f"This directory contains configuration and data files with {json_files} JSON file(s)."
            else:
                return "This directory contains project files."

    def create_sub_md(self, folder_rel_path):
        """Create sub.md merging keywords from all descendant files"""
        doc_folder = self.docs_root / folder_rel_path
        doc_folder.mkdir(parents=True, exist_ok=True)

        sub_path = doc_folder / "sub.md"

        # Find all keyword files in this folder and descendants
        keywords_map = defaultdict(list)

        for kw_file in (self.docs_root / folder_rel_path).rglob("*_kw.md"):
            try:
                with open(kw_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Extract keywords (simplified)
                kw_matches = re.findall(r'### (\w+)', content)
                for kw in kw_matches[:50]:  # Limit per file
                    keywords_map[kw].append(str(kw_file.relative_to(self.docs_root)))
            except:
                pass

        content = f"""# Merged Keywords: {folder_rel_path}

## All Keywords from This Directory and Subdirectories

Total unique keywords: {len(keywords_map)}

"""

        # Sort keywords alphabetically
        for kw in sorted(keywords_map.keys())[:500]:  # Limit to 500 keywords
            content += f"### {kw}\n\n"
            content += f"Found in: {len(keywords_map[kw])} file(s)\n\n"

        if len(keywords_map) > 500:
            content += f"\n... and {len(keywords_map) - 500} more keywords\n"

        content += f"""
---
*Generated on {datetime.now().isoformat()}*
"""

        with open(sub_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return sub_path

    def run(self):
        """Generate documentation for all folders"""
        print("Generating folder documentation...")

        folders = self.get_all_folders()

        for folder in folders:
            if folder == Path('docs'):
                continue

            print(f"Processing folder: {folder}")

            files, subfolders = self.get_folder_contents(folder)

            # Create the three required files
            self.create_index_md(folder, files, subfolders)
            self.create_doc_md(folder, files, subfolders)
            self.create_sub_md(folder)

            self.folder_count += 1

        print(f"\n✓ Generated documentation for {self.folder_count} folders")


if __name__ == "__main__":
    generator = FolderDocGenerator()
    generator.run()
