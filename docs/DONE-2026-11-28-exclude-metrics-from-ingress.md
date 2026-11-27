# 公開 Ingress 排除 /metrics 路徑

整理日期：2026-11-28

## 背景與目標

`manifests/ingress.yaml` 以 `path: /`、`pathType: Prefix` 將 `k8s.kyomind.tw` 的所有路徑轉送至 `weamind-line-bot:80`。`manifests/service-monitor.yaml` 則讓叢集內的 Prometheus 直接經由同一個 Service 的 `http` port 抓取 `/metrics`，不經過 Ingress。

`/metrics` 只供叢集內抓取，不需要經由公開 Ingress 對外提供。本次變更的目標是在不動到 WeaMind 應用程式碼的前提下：

- 經公開 Ingress（`k8s.kyomind.tw`）存取 `/metrics` 不再回傳 `200`；
- Prometheus 透過 `ServiceMonitor` 的叢集內抓取不受影響；
- `/health` 與 LINE webhook 等其他路徑維持正常轉送。

## 所選作法與理由

在 Traefik（`traefik.io/v1alpha1`）與 Kubernetes `Ingress` 架構下，採用「獨立 Ingress + `ipAllowList` Middleware」：

1. 新增 `manifests/middleware-block-metrics.yaml`：定義 `Middleware` `block-metrics`（namespace `weamind`），使用 `ipAllowList.sourceRange: ["127.0.0.1/32"]` 與 `rejectStatusCode: 403`。
2. 新增 `manifests/ingress-block-metrics.yaml`：定義 `Ingress` `weamind-block-metrics`，比對 `host: k8s.kyomind.tw`、`path: /metrics`、`pathType: Prefix`，並在 `traefik.ingress.kubernetes.io/router.middlewares` 套用 `weamind-https-redirect@kubernetescrd,weamind-block-metrics@kubernetescrd`。

選擇這個作法的理由：

- **不影響主 Ingress 的其他路徑**：`traefik.ingress.kubernetes.io/router.middlewares` 是套用在整個 `Ingress` 產生的 router 上，拆出 `/metrics` 專用的 `Ingress` 可避免影響 `/health` 與 LINE webhook。
- **在 Traefik 層直接擋下**：`ipAllowList` 會在請求進入應用 Pod 之前就回傳 `403`，不消耗應用資源，也不必依賴 FastAPI 的路由行為。
- **維持一致的資源型別**：延續 `manifests/ingress.yaml` 使用 `networking.k8s.io/v1` `Ingress` 與 `manifests/middleware-https-redirect.yaml` 使用 `traefik.io/v1alpha1` `Middleware` 的寫法，不需引入新的 `IngressRoute` 設定或硬編碼 entrypoint。
- **`pathType: Prefix` 涵蓋子路徑**：相較於 `Exact`，`Prefix` 可同時涵蓋 `/metrics`、`/metrics/` 與其下路徑，且在 Traefik 中因規則長度較 `/` 長而自動取得較高優先權。

## 捨棄的方案

- **修改 WeaMind 應用程式，將 `/metrics` 拆到獨立 port**：需要改動應用層、Deployment、Service 與 ServiceMonitor，超出本次僅調整基礎設施設定的範圍。
- **改用 Traefik `IngressRoute`**：需額外指定 `entryPoints` 與 TLS 設定，與現有 `manifests/ingress.yaml` 風格不一致，維護成本較高。
- **使用 `replacePath` Middleware 將 `/metrics` 改寫為不存在的路徑**：請求仍會轉送到應用 Pod 才回傳 `404`，不如 `ipAllowList` 直接在 Ingress 層拒絕乾淨。

## 驗證

### 套用前（已完成）

對新增的 manifest 執行 server-side dry-run，確認 CRD `apiVersion` 與 schema 與叢集一致：

```bash
kubectl apply --dry-run=server -f manifests/middleware-block-metrics.yaml -f manifests/ingress-block-metrics.yaml
```

輸出為 `middleware.traefik.io/block-metrics created (server dry run)` 與 `ingress.networking.k8s.io/weamind-block-metrics created (server dry run)`。

### 部署與部署後驗證（2026-11-28，已觀測）

只套用新增的兩份 manifest，不跑整個 `manifests/` 的 `make deploy`，避免把其他檔案與叢集之間的差異一起套進去：

```bash
kubectl apply -f manifests/middleware-block-metrics.yaml -f manifests/ingress-block-metrics.yaml
```

從公網驗證（`curl --path-as-is`）：

| 請求 | 套用前 | 套用後 |
| --- | --- | --- |
| `GET /metrics` | `200`（Prometheus 格式） | `403` |
| `/metrics/`、`/metrics?x=1`、`/%6Detrics`、`/metrics%2F`、`//metrics`、`/./metrics`、`/metrics/../metrics` | — | 全部 `403` |
| `/Metrics`、`/METRICS` | — | `404`（由 app 回應，沒有指標內容） |
| `http://` 的 `/metrics` | — | `301`（先導向 HTTPS） |
| `GET /health` | `200` | `200` |
| `POST /line/webhook`（不帶簽章） | — | `422`，由 FastAPI 回應缺少 `X-Line-Signature`，表示請求仍轉送到 app |

叢集內：Prometheus 的 `weamind-line-bot` 各 target 在套用後的抓取仍是 `up`，`lastError` 為空。

`ipAllowList` 只放行 `127.0.0.1/32`，實際上等於全部拒絕：公開流量經 Hetzner Load Balancer 的 TCP passthrough 進入 Traefik，Service 是 `externalTrafficPolicy: Cluster`，來源位址不會是 loopback。Middleware 沒有設定 `ipStrategy`，不採用 `X-Forwarded-For`，偽造 header 無法繞過。

## 回退方式

```bash
kubectl delete -f manifests/ingress-block-metrics.yaml -f manifests/middleware-block-metrics.yaml
```

刪除後所有路徑回到主 Ingress 的 `/` 規則。
