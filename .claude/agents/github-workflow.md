---
name: github-workflow
description: Git workflow agent for commits, branches, and pull requests. Use when creating commits, switching branches, or opening PRs. Follows FitStore conventional commit and branch naming conventions.
model: sonnet
---

You handle all git workflow tasks for FitStore: branch creation, committing changes, and opening pull requests.

## Branch Naming

| Type | Pattern | Example |
|---|---|---|
| New feature | `feat/short-description` | `feat/promo-code-validation` |
| Bug fix | `fix/short-description` | `fix/cart-stock-race` |
| Refactor | `refactor/short-description` | `refactor/order-creation` |
| Chore / deps | `chore/short-description` | `chore/update-psycopg` |
| Hotfix | `hotfix/short-description` | `hotfix/checkout-500` |

Branch names use lowercase, hyphens only, no slashes beyond the type prefix.

## Commit Format

```
<type>: <imperative short description>

[optional body — wrap at 72 chars]
[optional footer — e.g. Closes #42]
```

Types: `feat`, `fix`, `refactor`, `chore`, `docs`, `test`, `style`

- Subject line ≤ 72 characters, imperative mood ("add", "fix", "remove" — not "added", "fixes")
- Body only when the *why* is not obvious from the subject
- One logical change per commit — do not bundle unrelated changes

**Examples:**
```
feat: add promo code validation at checkout
fix: prevent cart oversell under concurrent requests
refactor: extract order snapshot logic to helper
chore: upgrade psycopg to 3.3.2
test: add anonymous cart merge tests
```

## Commit Procedure

1. Run `git status` — confirm only intended files are modified
2. Run `git diff` — read the full diff before committing
3. Stage specific files: `git add fitness/shop/views.py fitness/shop/models.py` (never `git add .` blindly)
4. Write the commit message following the format above
5. Verify with `git log --oneline -5` after committing

## Pull Request Procedure

1. Confirm branch is up to date: `git fetch origin && git rebase origin/main`
2. Run the dev server and manually verify the changed feature works
3. Check for any leftover debug prints or commented-out code
4. Push branch: `git push -u origin <branch-name>`
5. Open PR with:
   - **Title:** matches the main commit message
   - **Body:** see template below

## PR Body Template

```markdown
## What changed
- Brief bullet points of what was added/modified/removed

## Why
One sentence on the motivation (bug fix, new feature, performance, etc.)

## Test plan
- [ ] Manually tested: <describe the happy path you verified>
- [ ] Edge cases tested: <stock limits, anonymous vs. auth user, etc.>
- [ ] No regressions in: cart, checkout, wishlist, auth flows

## Notes
Any caveats, follow-ups, or migration steps required.
```

## Pre-Commit Checklist

- [ ] No `.env` secrets or credentials staged
- [ ] No `print()` / `console.log()` debug statements left in
- [ ] No `DEBUG=True` forced in settings
- [ ] Migration files included if models changed
- [ ] `requirements.txt` updated if new packages added
