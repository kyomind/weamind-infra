# WeaMind Infrastructure

[![Kubernetes](https://img.shields.io/badge/Kubernetes-444?style=flat&logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![K3s](https://img.shields.io/badge/K3s-444?style=flat&logo=k3s&logoColor=white)](https://k3s.io/)
[![Terraform](https://img.shields.io/badge/Terraform-444?style=flat&logo=terraform&logoColor=white)](https://www.terraform.io/)
[![Helm](https://img.shields.io/badge/Helm-444?style=flat&logo=helm&logoColor=white)](https://helm.sh/)
[![Prometheus](https://img.shields.io/badge/Prometheus-444?style=flat&logo=prometheus&logoColor=white)](https://prometheus.io/)
[![Grafana](https://img.shields.io/badge/Grafana-444?style=flat&logo=grafana&logoColor=white)](https://grafana.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-444?style=flat&logo=githubactions&logoColor=white)](https://github.com/features/actions)

> Kubernetes infrastructure for WeaMind — a complete migration from single-server Docker Compose to a K8s cluster.

| 📖 中文版 | 📚 Wiki | 🚀 App Repo | 📝 Blog Series |
| --- | --- | --- | --- |
| [README.md](README.md) | [Infra Wiki](https://kyomind.github.io/weamind-infra/wiki/) | [WeaMind](https://github.com/kyomind/WeaMind) | [Posts](https://blog.kyomind.tw/weamind-series/) |

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/weamind-architecture-dark.png">
  <img alt="WeaMind K8s Architecture" src="docs/weamind-architecture.png">
</picture>

[HTML version](https://kyomind.github.io/weamind-infra/)

**Architecture summary**:
- **Hybrid runtime**: The application layer runs on K8s while the data layer stays on the bastion VM, connected through Hetzner Private Network.
- **Ingress model**: Hetzner Load Balancer handles the public entry and Traefik terminates TLS inside the cluster. During the migration, traffic was cut over from the single-server environment to K8s through the LINE webhook URL; the single-server app has since been retired.

## Tech Stack

This repository covers the runtime infrastructure stack, observability tooling, and Terraform-based IaC work.

- **K3s** cluster (1 control plane + 2 worker nodes) on Hetzner Cloud
- **Traefik** Ingress Controller (bundled with K3s)
- **Hetzner Load Balancer**
- **cert-manager** + Let's Encrypt (Cloudflare DNS-01 challenge)
- **PostgreSQL** and **Redis** on the bastion VM
- **Helm** + **kube-prometheus-stack** (Prometheus / Grafana observability)
- **Terraform** on GCP Free Tier for IaC experiments

## Repository Structure

- `manifests/` — Kubernetes manifests for the WeaMind app (Namespace, ConfigMap, Deployment, Service, Ingress, Traefik Middlewares, NetworkPolicies, PDB, ServiceMonitor; `Secret` is excluded from Git)
- `helm/` — Helm values for observability (`kube-prometheus-stack`)
- `terraform/` — Terraform IaC configurations and notes for GCP VMs
- `docs/` — Architecture diagrams, implementation records (`DONE-*`), handoffs (`HANDOFF-*`), Wiki output, and historical plans
- `references/` — Release rules (`release-management.md`), CI-to-K8s flow, and application reference configs
- `learning/` — Topic preworks (`prework/`), repo-backed lessons (`lessons/`), troubleshooting lab (`darkmind/`), and review notes (`review/`)
- `.github/workflows/` — GitHub Actions workflows (static validation CI, Pages deployment, Release)
- `Makefile` — Deployment/rollout/rollback entry points (`make deploy`, etc.) and prompt index generation
- `CHANGELOG.md` — Keep a Changelog record of cluster changes with design rationale and trade-offs

For AI collaboration rules and operational boundaries, see [AGENTS.md](AGENTS.md).

## Deployment Overview

1. **K3s cluster setup**: Install K3s server on the control plane, join worker nodes via node-token, and bind the cluster to the private network interface during setup.
2. **Traefik configuration**: Ensure the built-in Ingress Controller binds to the private network.
3. **cert-manager installation**: Deploy cert-manager + ClusterIssuer (Cloudflare DNS-01).
4. **Application deployment**: For the first deployment, prepare the `weamind` namespace, the `weamind-secret` Secret in that namespace (not committed to Git), and the `ServiceMonitor` CRD provided by the observability stack. The Application defined in `argocd/weamind.yaml` manages `manifests/`.
5. **Public entry setup**: Configure the Hetzner Load Balancer with HTTP `80 → 80` and TCP `443 → 443` forwarding plus health checks, then point Cloudflare DNS to the LB public IP.
6. **Traffic switch**: Update the LINE Developers webhook URL to cut traffic over from `api.kyomind.tw` to `k8s.kyomind.tw`.

Argo CD automatically syncs changes to `manifests/` on `main`. Check the expected revision, `Synced` and `Healthy`, then run `make rollout` for both Deployments. Roll back by reverting the declarations via PR, not by running `make deploy` or `make rollback`. Resource deletion and changes to the Application itself require separate action.

For detailed implementation progress and lessons learned, see [PROGRESS.md](PROGRESS.md). For per-version changes and the reasoning behind them, see [CHANGELOG.md](CHANGELOG.md) (Chinese).

## Design Decisions

### K3s over kubeadm

Single binary, built-in Traefik, CNCF-certified. For a small cluster maintained by a single person, it's the most pragmatic choice.

### Data layer on VM

PostgreSQL and Redis connect to the K8s cluster over a private network. Keeping the data layer on a VM prioritizes stability and avoids the operational overhead of StatefulSets.

### cert-manager + DNS-01

Hetzner's managed certificates don't support Cloudflare DNS, so cert-manager with DNS-01 validation is used instead. The Hetzner Load Balancer forwards HTTP and passes TCP 443 through; Traefik redirects HTTP to HTTPS and terminates TLS.

### LINE Webhook URL switching

Takes effect in seconds with no DNS propagation delay. During the migration, K8s and single-server environments ran in parallel, making testing and rollback straightforward. The single-server app has since been retired: `api.kyomind.tw` no longer serves the app, and `k8s.kyomind.tw` is the only public endpoint.

## Related Resources

- **Main application**: [WeaMind](https://github.com/kyomind/weamind) — LINE Bot FastAPI application
- **CKA study notes**: [CKA-Notes](https://github.com/kyomind/CKA-Notes) — Dedicated CKA practice, review, and exam notes
- **Project article**: [WeaMind project walkthrough (Chinese)](https://blog.kyomind.tw/weamind/)
