import csv

# Define bug-fix keywords
bug_fix_keywords = [
    'fix', 'fixing', 'fixed', 'bug', 'bugs',
    'error', 'errors', 'fail', 'failing', 'failed',
    'issue', 'issues', 'defect', 'defects',
    'patch', 'patched', 'patching',
    'resolve', 'resolved', 'resolving',
    'correct', 'corrected', 'correcting'
]

input_csv = 'manim_commit_info.csv'          # Original CSV file
output_csv = 'manim_bug_fix_commits.csv'     # Output CSV with only bug fixes

with open(input_csv, mode='r', encoding='utf-8') as infile, \
     open(output_csv, mode='w', newline='', encoding='utf-8') as outfile:

    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=reader.fieldnames)
    writer.writeheader()

    for row in reader:
        message_lower = row['Message'].lower()
        if any(keyword in message_lower for keyword in bug_fix_keywords):
            writer.writerow(row) 

print(f"Bug-fix commits saved to {output_csv}")
