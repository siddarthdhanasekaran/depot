# Depot repo — push steps (do these ONLY after Siddarth's explicit approval)

Prepared Dec 14, 2026. This repo is assembled and committed **locally only**.
No GitHub repo exists, no remote is configured, nothing has been pushed.

## Before pushing — owner decisions still open

1. **Copyright holder:** replace `[HOLDER TBD]` in `LICENSE` with the holder
   Siddarth chooses (individual vs. SquishyAI entity). Do not push with the
   placeholder in place.
2. **README license section:** the drafted README still says "no license has
   been applied." Once decision 1 is made, update that section in the
   canonical draft (`distribution/github-repo/README.md`) first, then
   regenerate this repo copy — one source of truth.
3. **Git identity:** the local initial commit was made with a local-only
   placeholder identity (`Muse (Depot build) <depot@localhost>`). If
   Siddarth wants his own name/email on the history, set it before pushing:
   `git config user.name "..."` / `git config user.email "..."` and
   `git commit --amend --reset-author --no-edit` on the initial commit.
4. **Repo visibility:** public vs. private is Siddarth's call. (Render can
   deploy from a private repo; registry submission later needs it public.)

## The push (~5 minutes, after approval)

```bash
# 1. Create the empty repo on GitHub (browser, ~2 min):
#    github.com -> New repository -> name: depot -> Create repository.
#    Do NOT add a README, .gitignore, or license on GitHub (this repo has them).

# 2. From this directory (build/depot/repo/), connect and push (~1 min):
git remote add origin https://github.com/<OWNER>/depot.git
git branch -M main
git push -u origin main
```

(SSH origin `git@github.com:<OWNER>/depot.git` works identically if SSH keys
are set up.)

## Then deploy (~10 minutes)

Follow `../deploy/DEPLOY-STEPS.md` from "The clicks": Render sign-up via
GitHub OAuth → New → Blueprint → connect this repo → Apply. `render.yaml`,
`requirements.txt`, and `runtime.txt` are already at this repo's root, where
Render expects them. Verify the live URL (register → procure → buy →
forced-failure) before relabeling anything as live.

## Assembly notes (how this repo was built)

- Files were copied 1:1 from the canonical prototype per
  `distribution/github-repo/REPO-LAYOUT.md` — the build directory stays the
  source of truth; regenerate this repo from it, never edit both.
- `static/` is included alongside the root-level `SKILL.md` / `llms.txt` /
  `.well-known/agent.json` because `server.py` serves those files from
  `static/` at runtime; the root copies are the published artefacts. Both
  sets were generated from the same canonical files at assembly time.
