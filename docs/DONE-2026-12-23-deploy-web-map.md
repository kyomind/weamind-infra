# 部署地圖前端 `weamind-web` 至 `/map`

整理日期：2026-12-24

## MEMOS

`kyomind/weamind-infra#25`：`weamind-web:0.1.0` 已於 2026-12-23 部署並驗證（PR #28、#29），2026-12-24 升至 `0.2.2`（PR #30）。LIFF 頁面也由 Kyo 確認正常，驗收全部完成，已於 2026-12-24 關票。沒有待辦；要退版或下線時看下面的「復原」。

部署後曾發現 `/map`（不帶尾斜線）回 404：Traefik 預設讓較長的規則優先，`Exact /map` 輸給後端的 `Prefix /`。PR #29 把地圖路由移到獨立的 `manifests/ingress-web.yaml`，並用 `router.priority` 指定優先度。dry-run 與宣告比對看不出這類問題，改路由後要實際請求。

## 設計與部署前驗證（2026-12-23）

- CI 的 Ruby Psych 語法檢查通過，共 25 份 YAML。`make -n deploy` 先列出套用 `manifests/`，接著與 `make -n rollout` 一樣依序等待 `weamind`、`weamind-web`。兩條等待命令各自一行，未忽略錯誤。
- `manifests/deployment-web.yaml` 使用單副本，節點維護時接受地圖短暫中斷。Pod、Deployment、Service、NetworkPolicy 的 selector 或標籤均為 `app: weamind-web`。後端 Deployment、Service、PDB、兩份 NetworkPolicy 均選 `app: weamind`；ServiceMonitor 也只選帶此標籤的 Service。
- `manifests/service-web.yaml` 的 ClusterIP `80 → 8080` 對上容器 `http` 埠與兩個 `/healthz` 探針。`manifests/networkpolicy-web.yaml` 僅允許同時符合 `kube-system` namespace 與 Traefik Pod 標籤的來源連入 TCP 8080，拒絕所有出站。預報由瀏覽器直接請求同源 `/weather/forecasts`。
- `manifests/ingress-web.yaml` 的 `Exact /map`、`Prefix /map/` 轉給 `weamind-web:80`，不移除前綴；`/mapfoo` 落回 `manifests/ingress.yaml` 的後端 `/`。`/weather` 限流與 `/metrics` 封鎖各有獨立 Ingress，路徑不重疊。
- 部署前的 server-side dry-run 全部通過，`kubectl diff` 只有預期的新增資源與路由。
- 用前端 `scripts/open-infra-version-pr.sh` 的比對式確認 `manifests/deployment-web.yaml` 唯一命中 `image: ghcr.io/kyomind/weamind-web:0.1.0`。未執行發布腳本。

## 驗收結果（2026-12-23）

- [x] 可匿名拉取 `0.1.0`；以 UID 101、禁止提權、移除全部 capabilities 啟動，`/healthz` 回 200。
- [x] 兩個 Deployment rollout 成功，前端 Pod Ready，Service 有 endpoint，Traefik 可連線。
- [x] HTTP `/map` 回 301 至 HTTPS；`/map?x=1` 回 302、相對 `Location: /map/?x=1`；HTML、JS、CSS 正常，桌面 Chrome 看得到真實預報。
- [x] `/mapfoo`、`/weather/forecasts` 由後端回應。
- [x] `/health` 回 200、無簽章 `POST /line/webhook` 回 422、公開 `/metrics` 回 403。
- [x] LIFF 能開啟與操作（2026-12-24，Kyo 在 LINE 裡確認）。

## 升級至 `0.2.2`（2026-12-24）

- `kubectl diff` 只有前端映像會變；`weamind-web` NetworkPolicy 也列出差異，但只有 `generation`，內容相同。只套用 `manifests/deployment-web.yaml`，沒有執行 `make deploy`。
- rollout 成功，線上映像 digest 與發布的一致，Pod 沒有重啟。
- HTTP `/map` 回 301、`/map?x=1` 回 302 至 `/map/?x=1`、JS 與 CSS 回 200；`/mapfoo` 由後端回 404、`/health` 回 200、無簽章 `POST /line/webhook` 回 422、公開 `/metrics` 回 403。桌面 Chromium 看得到真實預報。
- 換版當下有兩個請求失敗：一個 504、一個 15 秒沒回應。約一分鐘後連續 30 次 `/map/` 都是 200。原因未查；可能是舊 Pod 停止時流量還沒完全切到新 Pod。目前先不處理。

## 復原

需要整個下線時，先執行 `kubectl delete -f manifests/ingress-web.yaml` 撤掉地圖路由，確認後端正常，再移除前端 Deployment、Service、NetworkPolicy。同步從 Git 撤回前端 manifests 和 Makefile 的前端等待步驟，確認資源已移除並重驗後端與 `/metrics`。

2026-12-24 升級後，revision 1 是 `0.1.0`，revision 2 是 `0.2.2`。後續升級先確認並記錄穩定 revision，使用 `kubectl rollout undo deployment/weamind-web -n weamind --to-revision=<穩定版次>`，等待前端 rollout 成功。`make rollback` 只回退後端。另行還原有變更的路由與政策，同步 Git 映像版本及設定，重跑路由與回歸驗收。
