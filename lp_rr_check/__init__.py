def survey(entries: list) -> list:
    """Return directory names to descend, rejecting all symlinks."""
    directories = []
    for name, is_dir, is_symlink in entries:
        if is_symlink:
            raise ValueError('symlink')
        if is_dir and name != '.git':
            directories.append(name)
    return directories
