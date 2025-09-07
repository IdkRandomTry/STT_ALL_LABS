from pydriller import Repository

repo_url = "repos/crawl4ai"
n = 100

total_commits = 0

# Counters for matches and no matches
codediff_matches = 0
codediff_differs = 0
noncodediff_matches = 0
noncodediff_differs = 0

def count_lines(mods):
    py_added = 0
    py_deleted = 0
    non_py_added = 0
    non_py_deleted = 0
    for mod in mods:
        if mod.filename.endswith('.py'):
            py_added += mod.added_lines
            py_deleted += mod.deleted_lines
        else:
            non_py_added += mod.added_lines
            non_py_deleted += mod.deleted_lines
    return py_added, py_deleted, non_py_added, non_py_deleted

# Collect data for histogram diff
histogram_data = {}
i = 0
for commit in Repository(
        repo_url,
        only_no_merge=True,
        skip_whitespaces=True,
        histogram_diff=True
    ).traverse_commits():
    total_commits += 1
    histogram_data[commit.hash] = count_lines(commit.modified_files)
    i += 1
    if i >= n:
        break

# Collect data for Myers diff (default diff algorithm)
myers_data = {}
i = 0
for commit in Repository(
        repo_url,
        only_no_merge=True,
        skip_whitespaces=True,
        histogram_diff=False
    ).traverse_commits():
    myers_data[commit.hash] = count_lines(commit.modified_files)
    i += 1
    if i >= n:
        break

# Compare and count matches and no matches
for commit_hash in histogram_data:
    hist_py_added, hist_py_deleted, hist_non_py_added, hist_non_py_deleted = histogram_data[commit_hash]
    myers_py_added, myers_py_deleted, myers_non_py_added, myers_non_py_deleted = myers_data.get(commit_hash, (0, 0, 0, 0))
    
    # Code artifacts (py)
    if (hist_py_added!=0):
        if (hist_py_added == myers_py_added) and (hist_py_deleted == myers_py_deleted):
            codediff_matches += 1
        else:
            codediff_differs += 1
    
    # Non code artifacts (non-py)
    if (hist_non_py_added!=0):
        if (hist_non_py_added == myers_non_py_added) and (hist_non_py_deleted == myers_non_py_deleted):
            noncodediff_matches += 1
        else:
            noncodediff_differs += 1

print(f"Matches for Code Artifacts : {codediff_matches}")
print(f"Differs for Code Artifacts : {codediff_differs}")
print(f"Matches for Non Code Artifacts : {noncodediff_matches}")
print(f"Differs for Non Code Artifacts : {noncodediff_differs}")
