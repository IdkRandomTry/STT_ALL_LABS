from pydriller import Repository

repo_url = "repos/crawl4ai"
n = 5000

# Counters for differing commits
diff_count = 0
total_commits = 0

i=0
# Collect data for histogram diff
histogram_data = {}
for commit in Repository(
        repo_url,
        only_no_merge=True,
        skip_whitespaces=True,
        histogram_diff=True
    ).traverse_commits():
    total_commits += 1
    histogram_data[commit.hash] = (sum(mod.added_lines for mod in commit.modified_files),
                                   sum(mod.deleted_lines for mod in commit.modified_files))
    i+=1
    if i + 1 >= n:
        break

i=0
# Collect data for Myers diff (default diff algorithm)
myers_data = {}
for commit in Repository(
        repo_url,
        only_no_merge=True,
        skip_whitespaces=True,
        histogram_diff=False
    ).traverse_commits():
    myers_data[commit.hash] = (sum(mod.added_lines for mod in commit.modified_files),
                               sum(mod.deleted_lines for mod in commit.modified_files))
    i+=1
    if i + 1 >= n:
        break

# Compare results
for commit_hash in histogram_data:
    hist_added, hist_deleted = histogram_data[commit_hash]
    myers_added, myers_deleted = myers_data.get(commit_hash, (0, 0))
    if hist_added != myers_added or hist_deleted != myers_deleted:
        diff_count += 1
    
print(f"Total commits compared: {total_commits}")
print(f"Number of commits with differing added/deleted lines between histogram and Myers diff: {diff_count}")
