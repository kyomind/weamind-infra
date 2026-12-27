# Release Management

This repo is versioned with git tags, GitHub Releases, and `CHANGELOG.md` (written in Traditional Chinese, Keep a Changelog format). The changelog is read by people as portfolio material: every entry states why the change was made and what trade-off it carries, not only what changed.

## What a Tag Means

A tag marks a state that is already synced to the cluster and verified. It is recorded after the fact; it never triggers a deployment.

- Merge `manifests/` changes to `main` → Argo CD syncs automatically → verify the expected revision, Synced and Healthy, and the rollout → tag. Do not manually apply `manifests/`.
- `argocd/weamind.yaml` is outside the watched path. Verify changes to the Application separately against the live policy.

## Version Rules

Independent SemVer with a `v` prefix (`v1.2.3`). It is not tied to the WeaMind app version.

- major: a change to the whole deployment or operating model that Kyo judges to be truly major. Rare; see below.
- minor: introduces a new mechanism, meaning a resource kind, component, or protection the cluster did not have (for example topology spread, PDB, NetworkPolicy, adopting GitOps, adding a service)
- patch: adjusts something that already exists, meaning a value, version, or count (for example image bump, resource limits, probe timing, replica count, uvicorn workers, a K3s or Helm chart upgrade)

A quick test: if the changelog entry has to explain why the thing exists at all, it is minor; if it only says "changed from A to B", it is patch. The version states what kind of change it is, not how risky it is; risk belongs in the changelog entry.

Do not move to the next major version lightly. When unsure between minor and major, choose minor; only a change Kyo judges to be truly major bumps major.

## When to Release

After each deployment is verified, check `## [Unreleased]` against these triggers and remind Kyo when one applies:

- **A new mechanism** (a minor or major change): release the same day it is verified.
- **Only patch changes**, such as image bumps: release once at the end of the month. Skip the month when nothing changed.

There is no schedule or automation: a tag needs a verified cluster, and one release per image bump would be noise. If a month passes without a deployment, the next deployment catches it.

## Changelog Flow

- A PR that changes cluster state adds its entry under `## [Unreleased]` in `CHANGELOG.md`, in the same PR.
- At release time, rename that block to `## [X.Y.Z] - YYYY-MM-DD` and leave a new empty `## [Unreleased]` above it.
- There is no changelog script, Makefile target, or approval gate. Edit the file by hand.

## Release Steps

To release, follow `.github/prompts/release.prompt.md`. It checks that `main` matches the cluster, suggests a version, asks Kyo to choose it, then finalizes `CHANGELOG.md`, tags, pushes, and verifies the result.

`.github/workflows/release.yml` creates the GitHub Release from that version's `CHANGELOG.md` section. It fails when the section is missing or empty; do not use auto-generated release notes.

Tagging and pushing are Kyo's decision. Do not tag or publish a release unless asked.
