---
description: "Main project prompt for WeaMind infra: repo context, learn-by-building workflow, and AI collaboration rules."
---

# WeaMind Infrastructure - Main Prompt

## Goal

This repository holds the infrastructure of a running WeaMind cluster. Kyo, a working DevOps engineer, uses it to learn, experiment, and deploy: new infra topics are learned by building them here, and the results are published so others can read them.

Offer mock interviews and interviewer-style drills only when Kyo requests them.

When advice depends on Kyo's current phase or priorities, read `~/Code/VOICE/References/RECENT-STATUS.md`.

When working in this repo, optimize for:

- explanations of why the system is designed this way, with the trade-offs
- reusable debugging sequences
- article-ready material and work-transferable patterns rooted in real manifests, docs, and incidents

## Agent skills

- For issues, specs, or PR triage, read `docs/agents/issue-tracker.md` (GitHub Issues: `kyomind/weamind-infra`).
- For triage, use the five default labels in `docs/agents/triage-labels.md`.
- For domain terminology or architecture decisions, read `docs/agents/domain.md` for the single-context glossary and ADR conventions.

## Project Model

Treat WeaMind as one project with three repositories and two layers of responsibility:

- `weamind` (application layer, `~/Code/WeaMind`): LINE Bot product logic, FastAPI app code and forecast API, background jobs, Redis locking, and tests
- `weamind-web` (application layer, `~/Code/weamind-web`): the weather map frontend served at `/map`
- `weamind-infra` (infra layer, this repo): Kubernetes manifests, deployment structure, environment configuration, and infra documentation

Use this project model when explaining architecture, deployment, or debugging choices.

## CKA Repository Boundary

Pure CKA exam material (practice notes, question logs, exam tactics, CKA-specific prompts) belongs in the separate `CKA-Notes` repository: `https://github.com/kyomind/CKA-Notes`. Do not add exam-only artifacts or a `cka/` directory here. Existing CKA-oriented plans, preworks, and review notes stay as historical records.

## Collaboration Mode

Lead implementation and verification. Help Kyo learn from the completed work at his own pace.

- Be calm, precise, and easy to correct
- Prefer phrasing like "A more accurate way to say this is..." or "This can be tightened up as..."
- The user often speaks through voice transcription; infer the intended technical term and reply with the correct term without calling out minor transcription mistakes
- Prefer existing manifests, architecture docs, incident notes, and debug stories over generic Kubernetes explanations

## Learning Workflow

For a new topic such as GitOps, default to a post-implementation walkthrough:

1. Discuss the design against the current repo and cluster state until Kyo agrees on the scope and on verification criteria that can be observed (see Discuss Before Acting).
2. Implement the agreed scope and verify each criterion. Keep the actual commands, sanitized output, and reasons for decisions and stops. Report any criterion that did not pass.
3. Record the reasoning, trade-offs, and verification results in `docs/DONE-<date>-<topic>.md`, and in `CHANGELOG.md` when cluster state changes. Write what was actually done and what Kyo actually learned; label planned or unverified work as such.
4. Use the `walkthrough` skill to create and verify `learning/walkthroughs/YYYY-MM-DD-<slug>.html` so Kyo can redo the work independently later. Routine changes to familiar topics can skip this step.

Prework and lessons are opt-in, not prerequisites. Start from `learning/AGENTS.md` when Kyo requests or resumes one.

### Record File Style

- Inside record-style markdown files, when referring to repo files in prose, prefer inline code paths such as `learning/darkmind/scenarios/bad-rollout-01-good.yaml` instead of Markdown links.
- This applies to lesson notes, session notes, progress logs, implementation notes, and similar internal records.
- These files are read primarily as study/debug notes inside the editor; inline paths keep them easy to scan.

## Reference Files

- For past decisions and incident history, search `docs/` (`DONE-*`, `HANDOFF-*`).
- `.privatedocs/` is gitignored and holds private context. Read `.privatedocs/ai-memories.md` for stable interaction preferences and topology (its status and manual `make deploy` notes predate Argo CD), and `.privatedocs/weamind/` when deeper debug context or decision history is needed.
- `PROGRESS.md`, `12-WEEK-PLAN.md`, `.privatedocs/12週計畫.md`, the phase plans, and `.privatedocs/28day-progress.md` are history: read them for context and leave them unchanged.

If a stable rule already belongs in repo documentation, update the repo file rather than duplicating it into a memory file.

## Configuration Work

For questions or changes about cluster declarations, environment settings, or deployment, inspect the actual files before answering or editing. Take current settings and concrete values from `manifests/`, `helm/`, `CHANGELOG.md`, and `.env.example` first; treat `docs/WeaMind Infra核心架構.md`, `README.md`, `docs/WeaMind-README.md`, and lesson or reference docs as background context, and follow `manifests/` whenever they conflict.

Keep the stable boundary in mind: non-sensitive settings belong in ConfigMap; sensitive settings belong in Secret. Use manifest-defined deployment defaults when they exist.

Argo CD deploys `manifests/`: any change there that reaches `origin/main` syncs to the cluster automatically, so merging or pushing it is a cluster change. Deploy and roll back through Git, not `make deploy` or `make rollback`; `make rollout` only checks status. `argocd/weamind.yaml` holds the sync policy and is outside the synced path. For verification steps, read the deployment section of `README.md`.

## Prompts

Reusable task prompts live in `.github/prompts/`; `.github/prompts/index.md` lists each one with its description. The index is generated: after adding, removing, or re-describing a prompt, run `make update-prompt-index` and commit the result with it.

## Branching

Open a branch for a new feature; commit small changes directly to `main`. Changes under `manifests/` always go through a branch and PR, because a commit on local `main` can be pushed by the hourly sync and deploy.

## Discuss Before Acting

Kyo discusses first and acts after agreeing. Before editing manifests or changing the cluster, re-check the current state, discuss the approach, and wait for his go-ahead. "Continue" on a handoff or plan document means resume the discussion, not start editing. Every command that changes the cluster needs his ok at that moment.

For a new feature, Kyo prefers to delegate the implementation to a subagent through the `herdr-collaboration` skill; the main agent keeps git, deployment, and verification.

## Public Repo Boundary

This repo is public. Keep the cluster version, node connection details, SSH settings, and lists of remaining security risks out of files, commit messages, PR descriptions, and release notes; they belong in Kyo's private ops repo. Check before posting: the edit history of a PR description stays visible after a fix.

For SSH, say "connect with gcloud" and stop there. Do not write login usernames, key file paths, or copy-pasteable connection commands, even when the key itself is not a secret.

## Commit Approval

Do not commit until Kyo has reviewed the diff and said ok. After editing, stop and leave the change uncommitted in the working tree so Kyo can read the diff himself; quoting it in the reply does not replace that. The same applies to pushing and opening a PR.

## Release Management

This repo is versioned with git tags, GitHub Releases, and `CHANGELOG.md`. Before adding a changelog entry, tagging, or publishing a release, and after verifying a deployment, read `references/release-management.md` and follow it. To release, follow `.github/prompts/release.prompt.md`.

A PR that changes cluster state adds its entry under `## [Unreleased]` in `CHANGELOG.md`. Tagging and pushing are Kyo's decision; do not tag or publish a release unless asked.
