# 更新記錄

這份檔案記錄 WeaMind 基礎設施每個版本的變更，以及每筆變更背後的理由與取捨。格式依循 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)。

- **tag 的定義**：tag 代表「已同步到叢集並驗證過」的狀態，不是部署的觸發點。目前的流程是 merge → Argo CD 自動同步 `manifests/` → 驗證 → 打 tag。
- **版號**：獨立的 [SemVer](https://semver.org/lang/zh-TW/)，不跟 WeaMind app 的版本連動。
  - major：整個部署或維運模型的重大改動才會動，不輕易升。
  - minor：引進新的機制，也就是叢集原本沒有的資源種類、元件或保護，例如 topology spread、PDB、NetworkPolicy、導入 GitOps。
  - patch：調整既有的東西，也就是值、版本或數量，例如 image 版本更新、資源限制、副本數、K3s 升版。

## [Unreleased]

### 工作負載
- **WeaMind app 映像升至 `1.5.2`**：基底映像改用持續更新的官方 Python 映像，取得 glibc 安全性更新；原本的基底已停止更新。同時修正部分分享位置無法直接辨識，以及最近查詢可能遺漏較早地點的問題。代價是 uv 改由獨立映像複製，版本要另外維護。只更新映像版本，不調整部署設定。
- **網頁前端映像升至 `0.4.5`**：拒收重複、重疊、逆序預報時段與異常溫度欄位，避免缺資料被當成完整預報。跨分頁修改釘選時寫入前先重讀儲存內容，取消剛新增的釘選時撤銷對應合併請求以保留既有摘要（定時更新失敗仍會清除舊預報）。只更新前端映像。
- **網頁前端映像升至 `0.4.4`**：釘選預報彈窗的主文字改用較柔和的藍灰色，排版不變。加深遮罩讓預報更醒目，代價是彈窗開啟時較難看清後方地圖。
- **網頁前端映像升至 `0.4.3`**：為了讓桌面版預報更容易閱讀，字級統一為 16 和 18px，並調整欄距。較長的天氣描述可能換行，手機版排版不變。
- **網頁前端映像升至 `0.4.2`**：桌面版預報的溫度區間容易換行，改用數字字寬預留空間。天氣描述欄稍微縮窄，手機版排版不變。
- **網頁前端映像升至 `0.4.1`**：新增釘選地點時，既有摘要保持不動，只有新釘的地點顯示載入中。查詢失敗時仍會清掉全部摘要，避免舊預報被當成最新的。只更新前端映像。

## [1.3.0] - 2026-12-27

### 工作負載
- **WeaMind app 映像升至 `1.5.1`**：重用資料庫連線前先檢查是否仍有效，避免閒置連線失效導致第一筆天氣查詢失敗。代價是每次重用連線多一次資料庫往返。
- **WeaMind app 映像升至 `1.5.0`**：LINE Bot 預設選單加入「天氣地圖」，讓使用者從聊天室直接開啟 `/map`；只更新映像版本，不調整部署設定。
- **WeaMind app 映像升至 `1.4.0`**：提供地圖網頁要用的公開預報 API，並修正資料庫連線時區不是 UTC 時，新鮮預報會被判為過期的問題；只更新映像版本，不調整部署設定。
- **新增網頁前端 `weamind-web` Deployment 與 Service（映像 `0.1.0`）**：將地圖網頁前端獨立成單獨的 `Deployment`（`manifests/deployment-web.yaml`）與 `Service`（`manifests/service-web.yaml`），使用 `app: weamind-web` 與後端 `app: weamind` 隔離，避免被既有的 Service、PDB、ServiceMonitor 與 NetworkPolicy 誤選。容器以非 root 身分監聽 `8080`，設定 `/healthz` 探針與資源上下限，不掛載 ServiceAccount token。採單副本，代價是節點維護期間 `/map` 會短暫中斷，換取小叢集上的低資源占用。
- **網頁前端映像升至 `0.2.2`**：包含瀏覽器上一頁回到全台、外觀改成印刷海圖風格，以及鏡頭停下才畫海岸光暈，避免沒有 GPU 的裝置縮放卡頓。`0.2.0` 與 `0.2.1` 的發布都被測試擋下，沒有可部署的映像；`0.2.2` 修好釘選重新整理的偶發測試失敗後發布。只更新映像版本，不調整部署設定。
- **網頁前端映像升至 `0.3.0`**：可直接切換到畫面中的周邊縣市，保留預報時段，方便比較各地的降雨機率。瀏覽器上一頁仍回到全台，不逐一回到看過的縣市。只更新前端映像。
- **網頁前端映像升至 `0.3.1`**：先檢查預報 API 的回應，遇到空的預報、不存在的時間或超出範圍的降雨機率時，顯示錯誤並可重試，避免看起來像不會下雨。代價是只要有一個地點的資料異常，整次查詢都會顯示失敗。只更新前端映像。
- **網頁前端映像升至 `0.4.0`**：點周邊縣市時地圖先不動，改為顯示「前往某縣市」按鈕，按下才切換，避免手機誤觸就跳走；點其他地方按鈕會自動消失，不必另外關閉。代價是切換周邊縣市要多點一下。只更新前端映像。

### 安全
- **新增 `weamind-web` NetworkPolicy**：入站只允許 `kube-system` 命名空間的 Traefik 連至 `8080` 埠，出站預設全拒絕（靜態前端不需要外部或內網連線）。代價是若未來前端改為需要伺服器端出站呼叫，須再放行對應規則。

### 部署
- **Argo CD 接管部署**：首次手動同步 19 個資源後，已啟用 `main` 的 `manifests/` 自動同步，省去每次合併後手動部署的步驟。不自動刪除資源或立即修復叢集漂移；`argocd/weamind.yaml` 放在監看目錄外，政策變更需另行套用。
- **`make deploy` 與 `make rollout` 一併確認 `weamind-web` rollout 狀態**：確保部署指令會等待前後端兩個 Deployment 都完成更新。

### 入口與流量
- **公開 Ingress 新增 `/map` 與 `/map/` 路由導向 `weamind-web`**：以獨立的 `manifests/ingress-web.yaml` 新增 `Exact /map` 與 `Prefix /map/` 兩條規則導向 `weamind-web:80`，沿用既有 `k8s.kyomind.tw` 網域、憑證與 `https-redirect` Middleware。拆成 `Exact /map` 加 `Prefix /map/` 而不是單一 `Prefix /map`，是為了避免不同 Traefik 版本把 `/mapfoo` 誤導到前端；`/metrics` 封鎖與其餘路徑仍維持原樣。Traefik 預設讓較長的規則優先，`Exact /map` 會輸給後端的 `Prefix /` 而回 404，所以地圖路由自成一個 Ingress 並指定優先度。
- **公開預報 API 加上總量限流**：WeaMind app 從 `1.4.0` 起提供免登入的 `/weather/forecasts`，與 LINE webhook 共用同一組 Pod。新增 Traefik `rateLimit` Middleware（`manifests/middleware-limit-forecasts.yaml`）與專用的 Ingress（`manifests/ingress-limit-forecasts.yaml`），`/weather` 開頭的路徑平均每秒放行 10 次、短時間約 20 次，超過就在入口層回 `429`，不轉送至應用 Pod；LINE webhook 與其他路徑不受影響。計數不分訪客，全部共用一個額度，分組用入口自己寫入的固定 header，不用訪客能改寫的 `Host`。代價是有人大量請求時，正常使用者也可能暫時拿到 `429`；額度由每個 Traefik 副本各自計算，日後增加副本時要一併調低。

## [1.2.1] - 2026-12-01

### 設定
- **ConfigMap 補上 `LINE_CHANNEL_ID`**：WeaMind app 從 `1.3.1` 起要求設定 LINE Login channel ID，用來確認 LIFF 權杖是發給自己的 channel；叢集原本沒有這個值，地點設定的 API 一律回 `500`。這個 ID 已公開在 LIFF ID 與 LIFF URL 中，不是機密，所以放在 ConfigMap 而不是 Secret。ConfigMap 透過 `envFrom` 注入，變更後要重新建立 Pod 才會生效。

### 工作負載
- **WeaMind app 映像升至 `1.3.2`**：修正地點設定頁仍連到舊單機網域的問題；只更新映像版本，不調整部署設定。
- **WeaMind app 映像升至 `1.3.1`**：採用新版 LINE 登入權杖驗證；只更新映像版本，不調整部署設定。

## [1.2.0] - 2026-11-28

### 入口與流量
- **公開 Ingress 排除 `/metrics` 路徑**：`/metrics` 只供叢集內 Prometheus 透過 `ServiceMonitor` 直接從 Service 抓取，不需要對外開放。新增 Traefik `ipAllowList` Middleware（`manifests/middleware-block-metrics.yaml`）與對應的 `/metrics` Ingress（`manifests/ingress-block-metrics.yaml`），在入口層直接回傳 `403`，不轉送至應用 Pod。代價是增加一組 Ingress 與 Middleware manifest 需要維護，且若未來需要從特定外部來源存取 `/metrics`，須改為調整白名單或另開受保護端點。

### 安全
- **應用改用帳密連 Redis，`REDIS_URL` 從 ConfigMap 移到 `weamind-secret`**：資料主機的 Redis 改用 ACL，應用以專用的 `weamind` 帳號連線，連線字串因此含有密碼，依「設定與機密分開」的分界改放 Secret。`manifests/configmap.yaml` 拿掉這個 key；Secret 的值不進 Git，須另外建立或更新，`envFrom` 會在 Pod 重新建立時讀到它。代價是 Redis 位址不再能從 manifests 直接看到，改位址時要更新 Secret 並重新建立 Pod。

## [1.1.0] - 2026-11-14

### 工作負載
- **以 `topologySpreadConstraints` 強制兩個副本分在不同的工作節點**：被驅逐的 Pod 由排程器逐個挑節點，不保證分散，節點回來後也不會搬回去；2026-11-14 節點維護後，兩個副本就都落在同一台，那一台一停服務會整個中斷。`whenUnsatisfiable` 選 `DoNotSchedule`：drain 一台時，被驅逐的副本會 Pending，等節點回來再排回去。代價是那台節點不在的期間只剩一個副本，換來節點回來後不必人工重新平衡。這個代價在節點故障時同樣成立：故障節點的副本不會到另一台補位，要等節點修好或從叢集移除。
- **spread 加上 `matchLabelKeys: pod-template-hash`，只計算同一個 ReplicaSet 的 Pod**：少了這一行，滾動更新時舊 ReplicaSet 的 Pod 也會算進去，第二個新 Pod 排到哪一台都合法，等舊 Pod 砍完，兩個新 Pod 可能又在同一台。spread 只在排程當下檢查，事後不會修正，所以要在規則裡排除舊 Pod。
- **新增 PodDisruptionBudget，`minAvailable: 1`**：spread 只管排程，擋不住連續 drain 兩台節點。有了 PDB，另一個副本還沒 Ready 之前，第二次驅逐會被拒絕。它只對自願性中斷（drain、驅逐）有效，節點故障這類非自願中斷不在保護範圍內。

## [1.0.0] - 2026-11-14

第一個版本，為版本管理開始當下的架構留下基準：`main` 的內容已用 `kubectl diff` 確認與叢集一致。以下是這個基準包含的設計，以及各自的理由。

### 架構
- **應用層上 K8s，資料層留在 VM**：只有 line-bot 跑在叢集裡，PostgreSQL 與 Redis 留在原本的 VM，經 Hetzner Private Network 以內網 IP 連線。資料層以穩定為先，不為了「全部上 K8s」而承擔 StatefulSet 的管理成本。
- **K3s 三節點（1 控制平面 + 2 工作節點）**：單一執行檔、內建 Traefik，適合單人維運的小叢集。節點明確綁定私有網路介面，避免在 Hetzner 上誤用公網 IP，造成 flannel 與 Service 路由異常。
- **節點不對公網開放**：三台節點只能經堡壘機 SSH 管理，kubectl 透過 SSH tunnel 連 API server。對外的入口只剩 Load Balancer 一個。

### 入口與流量
- **Hetzner Load Balancer 只做 TCP 443 passthrough，TLS 在 Traefik 終止**：Hetzner 的託管憑證只支援 Hetzner DNS，而網域的 DNS 在 Cloudflare，所以憑證改由 cert-manager 以 DNS-01 簽發。DNS-01 不需要占用 80/443，也不必更動單機環境既有的 nginx 與 certbot。
- **LB 後端只放工作節點**：流量不經過控制平面。LB 的健康檢查需帶 `Host` 標頭，因為 Ingress 以 host 路由，不帶標頭時 `/health` 會回 404。
- **HTTP 轉 HTTPS 由 Traefik Middleware 處理**：LB 在 443 只轉送 TCP，看不到 HTTP，轉址只能在叢集內做。
- **以 LINE webhook URL 切換環境**：K8s（`k8s.kyomind.tw`）與單機（`api.kyomind.tw`）是兩個獨立端點，可以同時運作。切換秒級生效，不必等 DNS 傳播，回滾也是改回同一個設定。

### 工作負載
- **2 個副本，以 `nodeSelector` 限定在工作節點**：控制平面沒有 taint，Pod 預設會被排上去；用節點標籤加 `nodeSelector` 是最簡單的修正，也對齊 LB 只把流量送到工作節點的設計。
- **image 釘在 app 的正式版號**：`latest` 是會變動的 tag，repo 無法回答「叢集現在該跑哪一版」。app 發版後會自動對本 repo 開 PR 更新版號，讓部署的版本可以追溯，也保留人工審核這一關。
- **設定與機密分開**：非敏感設定放 ConfigMap 並進版控，機密放 Secret 且不進 Git。

### 可觀測性
- **kube-prometheus-stack 加 ServiceMonitor**：Prometheus 與 Grafana 以 Helm 安裝，應用的 `/metrics` 由 ServiceMonitor 宣告抓取。Helm values 納入版控，升級時只套用這份檔案，自訂的設定有跡可循，不會在下次升級時遺失。

### 安全
- **NetworkPolicy 限制應用 Pod 的進出流量**：威脅模型是「對外的應用 Pod 已經被攻破」。入站只放行 Traefik 與 Prometheus；出站只放行 DNS、資料層，以及公網的 443，叢集內網段與 cloud metadata 都連不到。原生 NetworkPolicy 沒有 FQDN 規則，LINE API 的 IP 又不固定，所以公網只能用 port 限制，這是規模與成本之間的取捨。
- **policy 只選應用 Pod，不做 namespace 層級的 default-deny**：cert-manager 會在同一個 namespace 建立暫時的 solver Pod，選整個 namespace 會讓憑證續期時才出問題。代價是之後新增工作負載時，要另外替它寫 policy。
- **Grafana 改用 namespaced RBAC**：chart 預設讓 Grafana 讀得到全叢集的 Secret，改成只能讀自己所在的 namespace，切斷「先打下 Grafana 再讀 Secret」這條路。
- **應用 Pod 不掛載 ServiceAccount token**：應用不呼叫 K8s API，少掛一張憑證，就少一個需要評估的攻擊面。

### 部署與 IaC
- **目前以手動 `kubectl apply` 部署**：`manifests/` 是部署的唯一來源。Argo CD 已安裝，但尚未建立 Application；GitOps 的導入計畫見 `docs/gitops-implementation-checklist.md`。
- **Terraform 與叢集部署分開**：`terraform/` 目前是 GCP VM 的 IaC 實作，每個情境一個獨立目錄，不做多 VM 的抽象化，以可驗證、好說明為先；它不是叢集的部署來源。
