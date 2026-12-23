# 部署網頁前端 `weamind-web` 至 `/map`（草稿，尚未部署）

整理日期：2026-12-23
對應 Issue：`kyomind/weamind-infra#25`（前置依賴：`kyomind/weamind-web#6`）

> 狀態：草稿。映像 `ghcr.io/kyomind/weamind-web:0.1.0` **尚未發布**，本文件記錄 manifests 設計、離線驗證結果、部署後待驗證項目與復原方式。

## 映像約定（待 `weamind-web#6` 實作並發布）

- 映像位置：`ghcr.io/kyomind/weamind-web:<版本>`（版本號不含 `v`，草稿暫用 `0.1.0`，尚未發布）
- 執行身分：非 root（搭配 `runAsNonRoot: true`，映像 `USER` 需為數值 UID）
- 監聽埠：container port `8080`
- 路由行為：網頁服務在 `/map/`，請求 `/map` 由前端容器重導至 `/map/`
- 健康檢查：`GET /healthz`

## 變更清單

- `manifests/deployment-web.yaml`：`Deployment/weamind-web`，單副本、限定 `nodepool: worker`、不掛載 ServiceAccount token、設定 `/healthz` readiness/liveness probe 與資源 requests/limits。
- `manifests/service-web.yaml`：`Service/weamind-web`（ClusterIP `80 -> 8080`）。
- `manifests/networkpolicy-web.yaml`：`NetworkPolicy/weamind-web`，入站只放行 `kube-system` 的 `traefik` 連到 TCP `8080`，出站全拒絕（`egress: []`）。
- `manifests/ingress.yaml`：新增 `Exact /map` 與 `Prefix /map/` 導向 `weamind-web:80`，沿用既有 `k8s.kyomind.tw` TLS 憑證與 `weamind-https-redirect@kubernetescrd`。
- `Makefile`：`deploy` 與 `rollout` 一併檢查 `deployment/weamind-web` 的 rollout 狀態。
- `CHANGELOG.md`：於 `## [Unreleased]` 記錄上述變更與取捨。

## Label 與既有資源隔離檢查

既有後端資源全部以 `app: weamind` 作為 selector，前端全面使用 `app: weamind-web`，互不重疊：

| 既有資源 | 檔案 | Selector | 是否會誤選 `weamind-web` |
| --- | --- | --- | --- |
| `Deployment/weamind` | `manifests/deployment.yaml` | `app: weamind` | 否 |
| `Service/weamind-line-bot` | `manifests/service.yaml` | `app: weamind` | 否 |
| `PodDisruptionBudget/weamind` | `manifests/pdb.yaml` | `app: weamind` | 否 |
| `ServiceMonitor/weamind-line-bot` | `manifests/service-monitor.yaml` | `app: weamind` | 否 |
| `NetworkPolicy/weamind-ingress` | `manifests/networkpolicy-ingress.yaml` | `app: weamind` | 否 |
| `NetworkPolicy/weamind-egress` | `manifests/networkpolicy-egress.yaml` | `app: weamind` | 否 |

路由隔離檢查：

- `/map` 由 `pathType: Exact` 命中 `weamind-web:80`。
- `/map/` 及其子路徑由 `pathType: Prefix` 命中 `weamind-web:80`。
- `/mapfoo` 不符合 `Exact /map` 也不符合 `Prefix /map/`，會落回 `Prefix /` 交由 `weamind-line-bot:80` 處理。
- `/metrics` 由獨立的 `manifests/ingress-block-metrics.yaml` 處理，維持 `weamind-https-redirect@kubernetescrd,weamind-block-metrics@kubernetescrd` 封鎖（未修改）。
- `http://k8s.kyomind.tw/map` 與 `http://k8s.kyomind.tw/map/` 沿用 `manifests/ingress.yaml` 的 `weamind-https-redirect@kubernetescrd` 轉址至 HTTPS。

## 驗證狀態

### 離線驗證（已完成，未連線叢集）

- Ruby Psych YAML 語法檢查（與 `.github/workflows/ci.yml` 相同指令）：23 份 YAML 全數通過。
- `kubectl kustomize`（離線渲染 `manifests/` 全部 15 份資源）：通過。
- 離線結構與路由檢查：確認既有 6 項後端資源 selector 皆為 `app: weamind`，不會誤選 `weamind-web`；確認 `weamind-web` 的 Deployment / Service / NetworkPolicy 埠號皆對齊 `8080`；確認 `/map`、`/map/`、`/map/...` 導向 `weamind-web`，而 `/mapfoo` 落回 `weamind-line-bot`。
- `make -n deploy` / `make -n rollout`：確認依序檢查 `deployment/weamind` 與 `deployment/weamind-web`。
- 離線工具限制：本機未安裝 `kubeconform`；`kubectl create/apply --dry-run=client` 在 `KUBECONFIG=/dev/null` 下仍會嘗試向 API server 查詢 `/api` 與 `/openapi/v2`，未連線叢集無法執行完整的 Kubernetes OpenAPI schema 驗證（待實際部署前於叢集執行 `--dry-run=server` 補足）。

### 部署後驗證（未驗證，待映像發布並部署後執行）

- [ ] `kubectl rollout status deployment/weamind-web -n weamind` 成功完成，Pod 以非 root 啟動且 Ready
- [ ] `GET https://k8s.kyomind.tw/map` 轉址至 `/map/`，`GET https://k8s.kyomind.tw/map/` 可正常開啟網頁
- [ ] `GET http://k8s.kyomind.tw/map` 回傳 `301` 導向 HTTPS
- [ ] `GET https://k8s.kyomind.tw/mapfoo` 導向後端（不落到前端）
- [ ] `GET https://k8s.kyomind.tw/health` 回傳 `200`
- [ ] `POST https://k8s.kyomind.tw/line/webhook`（不帶簽章）仍由後端回應 `422`
- [ ] LIFF 頁面可正常開啟與操作
- [ ] `GET https://k8s.kyomind.tw/metrics` 仍回傳 `403`

## 復原方式

### 情況一：第一次部署失敗或需緊急下線（沒有前一版可退）

`weamind-web` 第一次部署時只有一個 ReplicaSet revision，`kubectl rollout undo` 無法使用。復原步驟為先切斷入口路由，再移除前端資源：

1. 還原 `manifests/ingress.yaml`（移除 `/map` 與 `/map/` 兩條規則，或切回部署前 commit）：

   ```bash
   git checkout <部署前 commit> -- manifests/ingress.yaml
   kubectl apply -f manifests/ingress.yaml
   ```

2. 刪除前端新增的叢集資源：

   ```bash
   kubectl delete -f manifests/networkpolicy-web.yaml -f manifests/service-web.yaml -f manifests/deployment-web.yaml --ignore-not-found
   ```

3. 確認後端與入口狀態正常：

   ```bash
   kubectl get pods,svc,ingress,networkpolicy -n weamind
   curl -i https://k8s.kyomind.tw/health
   curl -i https://k8s.kyomind.tw/metrics
   ```

   預期結果：`/health` 回 `200`，`/metrics` 維持 `403`，`weamind` namespace 中不再有 `weamind-web` 資源。

### 情況二：已有穩定前一版後的升級回退

當 `weamind-web` 已有至少一個先前成功部署的 revision 時，可直接用原生 rollout undo 退回上一版：

```bash
kubectl rollout undo deployment/weamind-web -n weamind
kubectl rollout status deployment/weamind-web -n weamind
```

確認服務恢復後，同步將 Git 中 `manifests/deployment-web.yaml` 的映像版本退回對應版號，避免下次執行 `make deploy` 時再次套用有問題的版本。
