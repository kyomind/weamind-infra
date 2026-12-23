# 部署地圖前端 `weamind-web` 至 `/map`

整理日期：2026-12-23

## MEMOS

`kyomind/weamind-infra#25`：已合併 `origin/main`（`064f722`）至草稿分支，完成部署前差異檢查，待審閱，未部署。`0.1.0` 是 manifest 指定版本，不代表已驗證公開映像。先核對 `kyomind/weamind-web#6` 的發布與映像驗證結果，確認後端限流入口已就緒；取得 Kyo 當次同意後才能部署。

## 設計與驗證（2026-12-23）

- CI 的 Ruby Psych 語法檢查通過，共 25 份 YAML。`make -n deploy` 先列出套用 `manifests/`，接著與 `make -n rollout` 一樣依序等待 `weamind`、`weamind-web`。兩條等待命令各自一行，未忽略錯誤。
- `manifests/deployment-web.yaml` 使用單副本，節點維護時接受地圖短暫中斷。Pod、Deployment、Service、NetworkPolicy 的 selector 或標籤均為 `app: weamind-web`。後端 Deployment、Service、PDB、兩份 NetworkPolicy 均選 `app: weamind`；ServiceMonitor 也只選帶此標籤的 Service。
- `manifests/service-web.yaml` 的 ClusterIP `80 → 8080` 對上容器 `http` 埠與兩個 `/healthz` 探針。`manifests/networkpolicy-web.yaml` 僅允許同時符合 `kube-system` namespace 與 Traefik Pod 標籤的來源連入 TCP 8080，拒絕所有出站。預報由瀏覽器直接請求同源 `/weather/forecasts`。
- `manifests/ingress.yaml` 保留 TLS、HTTPS 轉址及後端 `/`。`Exact /map`、`Prefix /map/` 直接轉給 `weamind-web:80`，不移除前綴；`/mapfoo` 應落回後端。`manifests/ingress-limit-forecasts.yaml` 的 `/weather` 限流與 `manifests/ingress-block-metrics.yaml` 的 `/metrics` 封鎖各自獨立，路徑不重疊。唯讀查詢當下只見 `/` 和 `/metrics`，限流與地圖共存僅核對宣告，未做線上測試。
- 只對上述三份前端資源與主 Ingress 執行 `kubectl apply --dry-run=server`，結果為三筆 created、一筆 configured。`kubectl diff` 回傳 1（有差異）：新增三個 `weamind-web` 資源，主 Ingress 僅新增兩條地圖路由。
- 用前端 `scripts/open-infra-version-pr.sh` 的比對式確認 `manifests/deployment-web.yaml` 唯一命中 `image: ghcr.io/kyomind/weamind-web:0.1.0`。未執行發布腳本。

## 待驗收

- [ ] 部署前確認可匿名拉取 `0.1.0`，以映像 UID/GID `101:101`、禁止提權、移除全部 capabilities、無出站下啟動，`/tmp` 可寫、`GET /healthz` 回 200。未啟用唯讀根檔案系統，不另掛 `emptyDir`。
- [ ] 部署後兩個 Deployment rollout 成功，前端 Pod Ready、Service 有對應 endpoint、Traefik 可連線。
- [ ] HTTP `/map` 回 301 至 HTTPS；HTTPS `/map` 補尾斜線，`/map?x=1` 回 302、相對 `Location: /map/?x=1`，跟隨後 HTML、實際 JS 與 CSS 均可載入。
- [ ] `/mapfoo`、`/weather/forecasts` 仍交給後端，不回前端 HTML。預報資料整合另驗。
- [ ] `/health` 回 200、無簽章 `POST /line/webhook` 回 422、LIFF 能開啟與操作、公開 `/metrics` 回 403。

## 復原

首次部署沒有舊 revision。先只移除主 Ingress 的兩條地圖路由並套用，確認後端正常，再移除前端 Deployment、Service、NetworkPolicy。同步從 Git 撤回前端 manifests 和 Makefile 的前端等待步驟，確認資源已移除並重驗後端與 `/metrics`。

後續升級先確認並記錄穩定 revision，使用 `kubectl rollout undo deployment/weamind-web -n weamind --to-revision=<穩定版次>`，等待前端 rollout 成功。`make rollback` 只回退後端。另行還原有變更的路由與政策，同步 Git 映像版本及設定，重跑路由與回歸驗收。
