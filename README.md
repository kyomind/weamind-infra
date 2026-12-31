# WeaMind Infrastructure

[![Kubernetes](https://img.shields.io/badge/Kubernetes-444?style=flat&logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![K3s](https://img.shields.io/badge/K3s-444?style=flat&logo=k3s&logoColor=white)](https://k3s.io/)
[![Terraform](https://img.shields.io/badge/Terraform-444?style=flat&logo=terraform&logoColor=white)](https://www.terraform.io/)
[![Helm](https://img.shields.io/badge/Helm-444?style=flat&logo=helm&logoColor=white)](https://helm.sh/)
[![Prometheus](https://img.shields.io/badge/Prometheus-444?style=flat&logo=prometheus&logoColor=white)](https://prometheus.io/)
[![Grafana](https://img.shields.io/badge/Grafana-444?style=flat&logo=grafana&logoColor=white)](https://grafana.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-444?style=flat&logo=githubactions&logoColor=white)](https://github.com/features/actions)

> WeaMind 的 Kubernetes 基礎設施 — 從單機 Docker 到 K8s 叢集的完整遷移。

| 📖 English | 📚 Wiki | 🚀 App Repo | 📝 系列文章 |
| --- | --- | --- | --- |
| [README.en.md](README.en.md) | [Infra Wiki](https://kyomind.github.io/weamind-infra/wiki/) | [WeaMind](https://github.com/kyomind/WeaMind) | [文章清單](https://blog.kyomind.tw/weamind-series/) |

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/weamind-architecture-dark.png">
  <img alt="WeaMind K8s Architecture" src="docs/weamind-architecture.png">
</picture>

[HTML 網頁版](https://kyomind.github.io/weamind-infra/)

**架構摘要**：
- **混合式執行環境**：應用層部署於 K8s，資料層保留在堡壘機，兩者透過 Hetzner Private Network 互通。
- **入口模型**：Hetzner Load Balancer 負責外部入口，Traefik 在叢集內終止 TLS；遷移期間透過 LINE webhook URL 從單機環境切換到 K8s，單機版應用現已退役。

## Tech Stack

本 repo 涵蓋執行中基礎設施、可觀測性，以及以 Terraform 為主的 IaC 實作。

- **K3s** 叢集（1 控制平面 + 2 工作節點）於 Hetzner Cloud
- **Traefik** Ingress Controller（K3s 內建）
- **Hetzner Load Balancer** 負載平衡器
- **cert-manager** + Let's Encrypt（Cloudflare DNS-01 驗證）
- **PostgreSQL** 與 **Redis** 部署於堡壘機
- **Helm** + **kube-prometheus-stack**（Prometheus / Grafana observability）
- **Terraform** 於 GCP Free Tier 的 IaC 實作

## Repository Structure

- `manifests/`：WeaMind 應用的 Kubernetes 宣告（Namespace、ConfigMap、Deployment、Service、Ingress、Traefik Middleware、NetworkPolicy、PDB、ServiceMonitor；`Secret` 不進 Git）
- `argocd/`：Argo CD Application 宣告（`weamind.yaml`），設定 `manifests/` 的自動同步政策
- `helm/`：可觀測性 Helm values（`kube-prometheus-stack`）
- `terraform/`：GCP VM 的 Terraform IaC 實作與說明
- `docs/`：架構圖、設計與完成紀錄（`DONE-*`）、交接文件（`HANDOFF-*`）、Wiki 產物與歷史計畫
- `references/`：發版規則（`release-management.md`）、CI-to-K8s 流程與應用端設定參考
- `learning/`：主題預習（`prework/`）、課程紀錄（`lessons/`）、故障排查演練（`darkmind/`）與複習筆記（`review/`）
- `.github/workflows/`：GitHub Actions workflow（CI、Pages 部署、Release）
- `Makefile`：rollout 狀態檢查（`make rollout`）與 prompt 索引產生；`deploy`、`rollback` 是 Argo CD 接管前的入口，日常部署不使用
- `CHANGELOG.md`：以 Keep a Changelog 格式記錄每次叢集變更、理由與取捨

AI 協作規則與操作邊界見 [AGENTS.md](AGENTS.md)；可重用的任務提示詞見 [Prompt 索引](.github/prompts/index.md)。

## 靜態驗證 CI

`.github/workflows/ci.yml` 在每個 PR 與推上 `main` 時跑 `Validate` job，只做靜態檢查、不連叢集也不用憑證：Terraform 格式與逐模組 `validate`、`manifests/`／`helm/`／`learning/darkmind/` 的 YAML 語法、以及 `.github/prompts/index.md` 是否與各 prompt 的 `description:` 同步。各檢查的實際指令以 workflow 為單一維護來源。

`pages.yml`（架構圖與 Wiki 發布）與 `release.yml`（`v*` tag 發版）是另外兩條互不相關的 workflow。

## Deployment Overview

1. **K3s 叢集建立**：control-plane 安裝 K3s server，workers 使用 node-token 加入，並在建置時綁定私有網路介面。
2. **Traefik 設定**：確保內建 Ingress Controller 正確綁定私有網路。
3. **cert-manager 安裝**：部署 cert-manager + ClusterIssuer（Cloudflare DNS-01）。
4. **應用部署**：首次部署時，先準備 `weamind` Namespace、同一命名空間裡的 `weamind-secret`（不進 Git），以及 `ServiceMonitor` 所需的 CRD（由可觀測性堆疊提供）。由 `argocd/weamind.yaml` 定義的 Application 管理 `manifests/`。
5. **公開入口配置**：設定 Hetzner Load Balancer 的 HTTP `80 → 80`、TCP `443 → 443` 轉發與健康檢查，並讓 Cloudflare DNS 指向 LB 公網 IP。
6. **流量切換**：修改 LINE Developers webhook URL，將流量從 `api.kyomind.tw` 切換到 `k8s.kyomind.tw`。

`main` 的 `manifests/` 有變更時，Argo CD 會自動同步。確認 Application 的 revision 對應預期提交、狀態為 `Synced` 和 `Healthy`，再用 `make rollout` 檢查前後端。回滾請透過 PR 還原 Git 宣告，不要用 `make deploy` 或 `make rollback` 繞過 Git。刪除資源與修改 Application 本身需另行處理。

詳細實作進度與踩坑記錄請見 [PROGRESS.md](PROGRESS.md)；各版本的變更與設計理由請見 [CHANGELOG.md](CHANGELOG.md)。

## Why This Architecture

### K3s over kubeadm

單一二進位檔、內建 Traefik、CNCF 認證。對於單人維運的小型叢集，這是最務實的選擇。

### 資料層保留在 VM

PostgreSQL 與 Redis 透過內網連接 K8s 叢集。資料層穩定性優先，避免引入 StatefulSet 的管理複雜度。

### cert-manager + DNS-01

Hetzner 託管憑證不支援 Cloudflare DNS，改用 cert-manager 搭配 DNS-01 驗證。Hetzner Load Balancer 轉發 HTTP 並讓 TCP 443 passthrough；Traefik 負責將 HTTP 轉址至 HTTPS，並終止 TLS。

### LINE Webhook URL 切換

秒級生效，無 DNS 傳播延遲。遷移期間 K8s 與單機環境並行運行，方便測試與 rollback；切換完成後單機版應用已退役，`api.kyomind.tw` 不再提供應用服務，對外端點只有 `k8s.kyomind.tw`。

## Related Resources

- **主應用程式**：[WeaMind](https://github.com/kyomind/weamind) - LINE Bot FastAPI application
- **CKA 學習筆記**：[CKA-Notes](https://github.com/kyomind/CKA-Notes) - 獨立的 CKA 刷題、複習與考試實戰筆記
- **專案介紹文章**：[WeaMind 專案解析：從單機 LINE Bot 到 K8s 叢集](https://blog.kyomind.tw/weamind/)
