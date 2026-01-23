#!/usr/bin/env bash
# ABOUTME: Release automation script for image-outliner
# ABOUTME: Updates version, creates git tag, and updates Homebrew formula

set -euo pipefail
IFS=$'\n\t'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Files containing version
PYPROJECT="$PROJECT_ROOT/pyproject.toml"
INIT_PY="$PROJECT_ROOT/outline/__init__.py"

get_current_version() {
    grep -E '^version = ' "$PYPROJECT" | sed 's/version = "\(.*\)"/\1/'
}

increment_version() {
    local version="$1"
    local major minor patch
    IFS='.' read -r major minor patch <<< "$version"

    # Increment minor version, reset patch
    minor=$((minor + 1))
    patch=0

    echo "${major}.${minor}.${patch}"
}

update_version_files() {
    local new_version="$1"

    # Use Python for reliable cross-platform file updates
    python3 << PYTHON
import re
from pathlib import Path

version = "${new_version}"

# Update pyproject.toml
pyproject = Path("${PYPROJECT}")
content = pyproject.read_text()
content = re.sub(r'^version = ".*"', f'version = "{version}"', content, flags=re.MULTILINE)
pyproject.write_text(content)

# Update outline/__init__.py
init_py = Path("${INIT_PY}")
content = init_py.read_text()
content = re.sub(r'__version__ = ".*"', f'__version__ = "{version}"', content)
init_py.write_text(content)

print(f"Updated version to {version}")
PYTHON
}

main() {
    cd "$PROJECT_ROOT"

    # Get current version
    local current_version
    current_version=$(get_current_version)
    echo "Current version: $current_version"

    # Determine new version
    local new_version
    if [[ -n "${1:-}" ]]; then
        new_version="$1"
    else
        new_version=$(increment_version "$current_version")
    fi
    echo "New version: $new_version"

    # Validate version format
    if ! [[ "$new_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        echo "Error: Invalid version format. Use x.y.z" >&2
        exit 1
    fi

    # Ensure working directory is clean
    if ! git diff --quiet || ! git diff --cached --quiet; then
        echo "Error: Working directory has uncommitted changes" >&2
        exit 1
    fi

    # Run tests first
    echo "Running tests..."
    make test

    # Update version files
    echo "Updating version files..."
    update_version_files "$new_version"

    # Commit version bump
    git add "$PYPROJECT" "$INIT_PY"
    git commit -m "Release v${new_version}"

    # Create and push tag
    git tag -a "v${new_version}" -m "Release v${new_version}"
    echo "Created tag v${new_version}"

    # Push commits and tags
    echo "Pushing to origin..."
    git push origin master
    git push origin "v${new_version}"

    echo ""
    echo "Release v${new_version} complete!"
    echo ""
    echo "Next steps:"
    echo "  1. Update Homebrew formula in tigger04/homebrew-tap"
    echo "  2. Update formula URL to point to v${new_version} tag"
    echo "  3. Update SHA256 checksum"
}

main "$@"
