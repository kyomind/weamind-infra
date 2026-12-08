# WeaMind Infrastructure Agent Guide

描述 WeaMind V2(K8s 部署) 的架構與關鍵配置。

## Project Purpose

管理 WeaMind 系統的 Kubernetes 基礎設施。這是一個 **K8s + VM 混合架構**，只有 line-bot 運行於 K8s，資料庫保留在原 VM。

## 架構重點（必讀）

```
LINE → k8s.kyomind.tw → Hetzner LB (TCP passthrough) → K3s(Traefik，TLS終止) → line-bot Pods → 原VM(PostgreSQL/Redis)
```

**流量架構**：
- **對外端點**：只有 `k8s.kyomind.tw`。LINE → Hetzner LB → K3s Traefik → line-bot Pods → PostgreSQL/Redis (原VM)
- **遷移歷史**：遷移期間 K8s 與單機環境（`api.kyomind.tw`）並行，透過 **LINE webhook URL 切換**（秒級生效，無 DNS 傳播延遲）；單機版應用已退役，`api.kyomind.tw` 不再提供應用服務。

| 服務         | 部署位置                    |
| ------------ | --------------------------- |
| line-bot     | **K8s 集群** ← 本 repo 管理 |
| PostgreSQL   | 原 VM (Docker)              |
| Redis        | 原 VM (Docker)              |
| wea-data     | 原 VM (Docker)              |
| Hetzner LB   | Hetzner Cloud 服務          |

## Key Facts

- **Cloud Provider**: Hetzner Cloud (德國)
- **K8s Distribution**: K3s
- **Ingress**: Traefik (K3s 內建)
- **Domain**: `k8s.kyomind.tw`（唯一對外端點；單機版 `api.kyomind.tw` 已退役）

## VM 節點配置

| 節點            | 規格   | 月費         | 服務                                                   |
| --------------- | ------ | ------------ | ------------------------------------------------------ |
| 原 VM           | 4C/8GB | €6.5         | PostgreSQL + Redis + wea-data + 堡壘機（SSH 跳板）     |
| K8s 控制平面    | 2C/4GB | €3.5         | API Server + etcd（僅內網）                            |
| K8s 工作節點 x2 | 2C/4GB | €7           | line-bot Pods + Traefik（僅內網）                      |
| Hetzner LB      | -      | €5           | TCP 443 passthrough + 健康檢查（TLS 在 Traefik 終止）  |
| **K8s 總成本**  | -      | **€15.5/月** | LB 是唯一對外入口，需常駐                              |

**網路安全設計**：K8s 三台機器不暴露公網，僅透過原 VM 堡壘機 SSH 管理

**成本優化說明**：K3s 輕量級設計，控制平面 2C/4GB 對於單一 line-bot workload 綽綽有餘。省下的成本用於 Hetzner LB，實現生產級流量管理。

## K8s 需部署的服務

WeaMind 的應用服務只有 **line-bot** 部署在叢集；PostgreSQL 和 Redis 留在 VM。叢集也運行獨立的可觀測性元件，Helm values 見 `helm/watchmind-values.yaml`。

| Service  | Image                     | Port | Type                     |
| -------- | ------------------------- | ---- | ------------------------ |
| line-bot | `ghcr.io/kyomind/weamind` | 8000 | Deployment（`weamind`）  |

映像版本、副本數與資源設定以 `manifests/deployment.yaml` 為準。

## Critical Environment Variables

非敏感設定以 `manifests/configmap.yaml` 為準；Deployment 透過 `envFrom` 載入 `weamind-config` 和同一命名空間的 `weamind-secret`。Secret 不進 Git，需另外建立。

```yaml
# 必填 - Secrets
POSTGRES_PASSWORD: ""
LINE_CHANNEL_SECRET: ""
LINE_CHANNEL_ACCESS_TOKEN: ""
REDIS_URL: "redis://weamind:<密碼>@<資料主機內網位址>:6379/0"  # 含帳密，所以放 Secret；不是 K8s service

# 必填 - ConfigMap
POSTGRES_USER: "<your_db_user>"
POSTGRES_DB: "<your_db_name>"
POSTGRES_HOST: "<原VM內網IP>"  # 重要：不是 K8s service name
POSTGRES_PORT: "5433"
ENV: "production"
BASE_URL: "https://k8s.kyomind.tw"
LINE_CHANNEL_ID: "<LINE Login channel ID>"  # 驗證 LIFF 權杖用；公開值，所以放 ConfigMap
PROCESSING_LOCK_TTL_SECONDS: "2"
```

## line-bot Container Command

```yaml
command:
  - uvicorn
  - app.main:app
  - --host
  - "0.0.0.0"
  - --port
  - "8000"
  - --workers
  - "1"  # 每個 Pod 一個 worker，擴展靠副本數；多 worker 會讓 in-memory metrics 各自計數
  - --proxy-headers
  - --loop
  - uvloop
  - --http
  - httptools
```

## Health Checks

- **Readiness 與 liveness probes**：都以 HTTP 檢查容器連接埠 `8000` 的 `/health`。
- **Prometheus 指標**：`manifests/service-monitor.yaml` 在叢集內透過 Service 發現抓取目標，抓取 `/metrics`；公開 Ingress 不轉送該路徑。

## 成功標準

**最小目標**：line-bot 能接收 LINE webhook 並正常回應。

## Related Repos

- `WeaMind` - LINE Bot FastAPI 應用 → K8s
- `wea-data` - 天氣資料 ETL → 原 VM
