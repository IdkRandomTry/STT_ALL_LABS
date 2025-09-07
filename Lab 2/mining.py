from pydriller import Repository
import csv

repo_url = 'https://github.com/3b1b/manim'

# Output CSV file path
output_csv = 'manim_commit_info.csv'

# Define CSV headers
headers = ["Hash", "Message", "Hashes of parents", "Is a merge commit?", "List of modified files"]

# Open CSV for writing
with open(output_csv, mode='w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(headers)

    # Traverse commits
    for commit in Repository(repo_url).traverse_commits():

        parent_hashes = commit.parents 
        is_merge = len(parent_hashes) > 1
        modified_files = [m.filename for m in commit.modified_files]
        writer.writerow([
            commit.hash,
            commit.msg,
            "; ".join(parent_hashes),
            is_merge,
            "; ".join(modified_files) 
        ])

print(f"Commit info saved to {output_csv}")
