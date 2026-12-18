#!/usr/bin/env bash
# Apply branch protection + repo security settings with the GitHub CLI.
# Requires: gh authenticated with admin rights on the repo. Review before running!
#   usage: scripts/protect-branch.sh [owner/repo] [branch]
set -euo pipefail
REPO="${1:-brad-just/uhpWebApp}"
BRANCH="${2:-master}"

# Required status checks must match the job names in .github/workflows/ci.yml
# (and CodeQL's "analyze"). Reviews are set to 0 so a solo maintainer can still merge
# their own PRs; raise required_approving_review_count when there are collaborators.
gh api -X PUT "repos/$REPO/branches/$BRANCH/protection" --input - <<JSON
{
  "required_status_checks": {
    "strict": true,
    "contexts": ["lint", "test (3.11)", "test (3.12)", "test (3.13)", "audit", "docker", "analyze"]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "required_approving_review_count": 0,
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false
  },
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "required_conversation_resolution": true
}
JSON

# Security features: secret scanning, push protection, Dependabot alerts/updates.
gh api -X PATCH "repos/$REPO" --input - <<JSON
{
  "security_and_analysis": {
    "secret_scanning": {"status": "enabled"},
    "secret_scanning_push_protection": {"status": "enabled"}
  },
  "delete_branch_on_merge": true,
  "allow_squash_merge": true,
  "allow_merge_commit": false,
  "allow_rebase_merge": false
}
JSON
gh api -X PUT "repos/$REPO/vulnerability-alerts"
gh api -X PUT "repos/$REPO/automated-security-fixes"
echo "Protection applied to $REPO@$BRANCH"
