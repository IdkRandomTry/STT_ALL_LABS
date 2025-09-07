import csv
from pydriller import Repository


def mine_repository(repo_path, csv_path, n=50):
    csv_header = [
        "repository_name", "old_file_path", "new_file_path", "commit_SHA",
        "parent_commit_SHA", "commit_message", "diff_myers", "diff_hist", "Discrepancy"
    ]

    # Collect commits for Myers diff
    commits_list = []
    count = 0
    for commit in Repository(repo_path, only_no_merge=True, order='reverse', histogram_diff=False).traverse_commits():
        count += 1
        if not commit.in_main_branch:
            continue
        commits_list.append(commit)
        if count >= n:
            break

    # Collect Myers diffs info
    rows = []
    for commit in commits_list:
        for mod in commit.modified_files:
            old_path = mod.old_path if mod.old_path else ''
            new_path = mod.new_path if mod.new_path else ''
            parent_sha = commit.parents[0] if commit.parents else ''
            # Myers diff as raw diff text
            diff_myers = (mod.added_lines,mod.deleted_lines)

            # Placeholder for histogram diff, to be updated later
            rows.append([
                repo_path, old_path, new_path, commit.hash,
                parent_sha, commit.msg, diff_myers, '', ''
            ])

    # Collect histogram diffs info (same commits)
    hist_commits_list = []
    count = 0
    for commit in Repository(repo_path, only_no_merge=True, order='reverse', histogram_diff=True).traverse_commits():
        count += 1
        if not commit.in_main_branch:
            continue
        hist_commits_list.append(commit)
        if count >= n:
            break

    # Collect histogram diffs into a map for easy lookup
    hist_diffs_map = {}
    for commit in hist_commits_list:
        for mod in commit.modified_files:
            key = (commit.hash, mod.old_path if mod.old_path else '', mod.new_path if mod.new_path else '')
            hist_diffs_map[key] = (mod.added_lines, mod.deleted_lines)

    # Now update rows with histogram diff and discrepancy flag
    for row in rows:
        key = (row[3], row[1], row[2])  # commit_sha, old_path, new_path
        hist_diff = hist_diffs_map.get(key, '')
        row[7] = hist_diff
        # Compare Myers and histogram diffs to mark discrepancy
        row[8] = 'No' if row[6] == hist_diff else 'Yes'

    rows = rows[::-1] # Reverse to maintain original order
    # Step 5: Write to CSV
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(csv_header)
        writer.writerows(rows)

import matplotlib.pyplot as plt
import numpy as np

def analyze_diff_csv(csv_path):
    mismatch = {
        'source_code': 0,
        'test_code': 0,
        'readme': 0,
        'license': 0,
    }
    matches = {
        'source_code': 0,
        'test_code': 0,
        'readme': 0,
        'license': 0,
    }

    total_rows = 0

    def is_test_file(fp):
        fp_lower = fp.lower()
        return ('test' in fp_lower or 'tests/' in fp_lower or '/tests' in fp_lower)

    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_rows += 1
            file_path = row['new_file_path'] if row['new_file_path'] else row['old_file_path']
            fp_lower = file_path.lower()
            discrepancy = row['Discrepancy'] == 'Yes'

            is_code = fp_lower.endswith('.py')
            is_readme = fp_lower.endswith('readme') or fp_lower.endswith('readme.md') or fp_lower.endswith('readme.txt')
            is_license = fp_lower.startswith('license') or 'license' in fp_lower

            if discrepancy:
                if is_code:
                    if is_test_file(file_path):
                        mismatch['test_code'] += 1
                    else:
                        mismatch['source_code'] += 1
                elif is_readme:
                    mismatch['readme'] += 1
                elif is_license:
                    mismatch['license'] += 1
            else:
                if is_code:
                    if is_test_file(file_path):
                        matches['test_code'] += 1
                    else:
                        matches['source_code'] += 1
                elif is_readme:
                    matches['readme'] += 1
                elif is_license:
                    matches['license'] += 1

    # Print counts
    print(f"Total rows analyzed: {total_rows}")
    print(f"Mismatches for Source Code files: {mismatch['source_code']}")
    print(f"Mismatches for Test Code files: {mismatch['test_code']}")
    print(f"Mismatches for README files: {mismatch['readme']}")
    print(f"Mismatches for LICENSE files: {mismatch['license']}")
    print(f"Matches for Source Code files: {matches['source_code']}")
    print(f"Matches for Test Code files: {matches['test_code']}")
    print(f"Matches for README files: {matches['readme']}")
    print(f"Matches for LICENSE files: {matches['license']}")


    # Plot mismatches by category
    # Categories
    categories = ['Source Code', 'Test Code', 'README', 'LICENSE']

    # Counts from dictionaries
    match_counts = [
        matches['source_code'],
        matches['test_code'],
        matches['readme'],
        matches['license']
    ]
    mismatch_counts = [
        mismatch['source_code'],
        mismatch['test_code'],
        mismatch['readme'],
        mismatch['license']
    ]

    x = np.arange(len(categories))
    width = 0.35

    plt.figure(figsize=(10, 6))
    plt.bar(x - width/2, match_counts, width, label='Matches', color='mediumseagreen')
    plt.bar(x + width/2, mismatch_counts, width, label='Mismatches', color='coral')

    plt.xlabel('File Type')
    plt.ylabel('Count')
    plt.title('Matches and Mismatches by File Type')
    plt.xticks(x, categories, rotation=15)
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'{csv_output}_plot.png')
    plt.close()


repo = ['discord.py', 'scrapy', 'python-patterns']

for repo in repo:
    repo_path_arg = f'repos/{repo}'
    csv_output = f'{repo}_commit_diffs.csv'
    mine_repository(repo_path_arg, csv_output, n=5000)
    print(f"Analysis for {repo}:")
    analyze_diff_csv(csv_output)
    print("------------------------------")