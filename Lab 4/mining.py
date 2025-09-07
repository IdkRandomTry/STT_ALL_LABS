import csv
from pydriller import Repository

# Repositories to analyze
repos = {
    "requests": "https://github.com/psf/requests.git",
    "discord.py": "https://github.com/Rapptz/discord.py.git",
    "scrapy": "https://github.com/scrapy/scrapy.git"
}

headers = [
    "repo_name",
    "old_file_path",
    "new_file_path",
    "commit_sha",
    "parent_commit_sha",
    "commit_message",
    "diff_myers", # (lines_added, lines_deleted)
    "diff_hist" # (lines_added, lines_deleted)
]

for repo_name, repo_url in repos.items():
    output_file = f"{repo_name}_diffs.csv"
    print(f"Processing {repo_name} → {output_file}")

    # First pass: Myers diffs
    diffs_myers = {}
    for commit in Repository(
        repo_url,
        only_no_merge=True,
        skip_whitespaces=True
    ).traverse_commits():
        for mod in commit.modified_files:
            key = (commit.hash, mod.new_path or mod.old_path)
            added, deleted = mod.diff_parsed
            diffs_myers[key] = (len(added), len(deleted))
            print(f"  Processed commit {commit.hash} file {mod.new_path or mod.old_path}")

    disagreement_count = 0  # Count of differing diff results

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        # Second pass: Histogram diffs and write output
        for commit in Repository(
            repo_url,
            only_no_merge=True,
            skip_whitespaces=True,
            histogram_diff=True
        ).traverse_commits():
            parent_sha = commit.parents[0] if commit.parents else None
            for mod in commit.modified_files:
                key = (commit.hash, mod.new_path or mod.old_path)
                diff_myers = diffs_myers.get(key, (0, 0))
                added, deleted = mod.diff_parsed
                diff_hist = (len(added), len(deleted))
                # Check for disagreement
                if diff_myers != diff_hist:
                    disagreement_count += 1
                writer.writerow([
                    repo_name,
                    mod.old_path,
                    mod.new_path,
                    commit.hash,
                    parent_sha,
                    commit.msg.replace("\n", " "),
                    diff_myers,
                    diff_hist
                ])

    print(f"✅ Finished {repo_name}, saved {output_file}")
    print(f"  Disagreements between Myers and Histogram: {disagreement_count}")
