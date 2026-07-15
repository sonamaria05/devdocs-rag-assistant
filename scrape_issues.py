"""
scrape_issues.py
Pulls real closed GitHub issues (title + body + top comment) from the
psf/requests repository and saves each one as a text file in data/issues/

This is what makes the project "messy real-world data" instead of just
clean documentation - GitHub issues are informal, varied, and full of
real developer questions and answers.

Run this with:
    python scrape_issues.py
"""

import os
from github import Github
from dotenv import load_dotenv

# Load the GITHUB_TOKEN from your .env file
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

REPO_NAME = "psf/requests"
NUM_ISSUES = 60          # how many closed issues to pull
OUTPUT_DIR = "data/issues"


def main():
    if not GITHUB_TOKEN:
        print("ERROR: No GITHUB_TOKEN found in .env file. Check Step 6 setup.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Authenticate with GitHub using your personal access token
    gh = Github(GITHUB_TOKEN)
    repo = gh.get_repo(REPO_NAME)

    print(f"Fetching closed issues from {REPO_NAME}...")

    # Get closed issues, most recently updated first
    issues = repo.get_issues(state="closed", sort="updated", direction="desc")

    count = 0
    for issue in issues:
        if count >= NUM_ISSUES:
            break

        # Skip pull requests - GitHub's API mixes PRs into the issues list,
        # but we only want actual bug reports / questions
        if issue.pull_request is not None:
            continue

        title = issue.title or ""
        body = issue.body or ""

        # Grab the first comment on the issue, if one exists - often this
        # contains the answer or a maintainer's response
        top_comment = ""
        comments = issue.get_comments()
        if comments.totalCount > 0:
            top_comment = comments[0].body or ""

        # Build the text file content
        content = (
            f"SOURCE_URL: {issue.html_url}\n"
            f"ISSUE_NUMBER: {issue.number}\n\n"
            f"TITLE: {title}\n\n"
            f"BODY:\n{body}\n\n"
            f"TOP_COMMENT:\n{top_comment}"
        )

        filename = f"issue_{issue.number}.txt"
        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        count += 1
        print(f"  Saved issue #{issue.number} -> {filepath}")

    print(f"\nDone. Saved {count} issues to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()