# 應用改用 ACL 帳號連 Redis，REDIS_URL 移到 Secret

整理日期：2026-11-28

## MEMOS

- Redis 帳號驗證、Secret 遷移與 app 帳號最小權限均已部署並驗證。本項沒有待辦。
- 下方分別記錄初次切換與權限收斂。日後改 ACL，先核對實際部署版本的 Redis 用途，再重跑處理鎖驗收。

## 背景與目標

WeaMind 的 Redis 跑在資料主機上，由 WeaMind repo 的 compose（`docker-compose.yml` + `docker-compose.prod.yml`）管理；k3s 裡的 app 只用它做處理鎖（`app/core/processing_lock.py`）。這次讓 Redis 改用 ACL，app 以專用的 `weamind` 帳號連線。連線字串因此含有密碼，依「非敏感放 ConfigMap、敏感放 Secret」的分界，`REDIS_URL` 從 `manifests/configmap.yaml` 移到 `weamind-secret`。

兩個 repo 的分工：

- WeaMind（`c5de364`）：prod 的 `redis` 以 `--aclfile` 啟動，aclfile 放在資料主機本地、不進 git，唯讀掛進容器；格式與產生方式見 WeaMind 的 `redis/README.md`。
- weamind-infra（`e1ab87f`）：`manifests/configmap.yaml` 拿掉 `REDIS_URL`，並更新 `.env.example`、`docs/WeaMind Infra核心架構.md`、`docs/wiki/overview.md` 與 `manifests/networkpolicy-egress.yaml` 的註解。

## 切換順序與理由

Redis 還沒設密碼時，帶密碼連線的 client 會收到 `ERR AUTH ... called without any password configured`，所以不能「先換 Secret、再讓 Redis 啟用密碼」。實際採用的順序讓服務全程可用：

1. 在執行中的 Redis 用 `ACL SETUSER` 先加入 `weamind`，`default` 暫時維持原狀，不重啟。
2. 把帶帳密的 `REDIS_URL` 寫進 `weamind-secret`，`kubectl rollout restart deployment/weamind`。`manifests/deployment.yaml` 的 `envFrom` 先列 `configMapRef`、後列 `secretRef`；Kubernetes API 文件（Pod v1 › Container › `envFrom`）寫明同一個 key 出現在多個來源時以最後一個為準，所以這時 Secret 的值會蓋過 ConfigMap 的舊值。
3. `kubectl apply -f manifests/configmap.yaml`，移除 ConfigMap 裡的 `REDIS_URL`。
4. 資料主機只重建 Redis（`docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d redis`），套用 aclfile，`default` 改為停用。

密碼在本機產生，經 stdin 傳給 `redis-cli -x` 與 `kubectl patch --patch-file /dev/stdin`，沒有出現在指令列、shell history 或輸出。

## 驗證（2026-11-28，已觀測）

- 不帶密碼 `PING` 回 `NOAUTH`；用 `default` 登入回 `WRONGPASS ... or user is disabled`。
- 兩個 app pod 用 app 的設定連線，`ACL WHOAMI` 為 `weamind`。
- 在 pod 裡呼叫 `ProcessingLockService.try_acquire_lock`：日誌出現 `Redis connection established for processing lock`，同一個 key 第一次回 `True`、第二次回 `False`，處理鎖正常運作。
- `weamind-config` 已沒有 `REDIS_URL`。

處理鎖的 Redis 連線是第一次使用時才建立，切換後還沒有訊息進來時，Redis 端看不到 app 的連線屬於正常現象。

## 後續加固：Redis 帳號最小權限

啟用驗證只限制誰能連線，不等於限制登入後能做什麼。WeaMind 只用 Redis 來取得處理鎖，因此後續把 app 帳號的權限限縮到 `processing:*`，只允許 `PING`、`SET` 和客戶端初始化所需的 `CLIENT SETINFO`。密碼與 Secret 不變。ACL 允許的是 `SET` 指令，並不會強制 `NX` 或 `EX`；鎖的語意仍由 app 負責。

先用與部署相同的 app 映像和同版 Redis，在不開放對外埠的隔離網路重跑實際取鎖流程，再只重建 Redis 套用新 ACL。保留舊 ACL 作為回退；單檔唯讀掛載若以原子換檔更新，既有容器可能仍看到舊檔，不能只靠 `ACL LOAD` 判定新版已生效。

正式切換後，未登入的 `PING` 仍回 `NOAUTH`。兩個 app Pod 各自使用獨立的短效測試 key，對自己的 key 取鎖兩次，皆為第一次成功、第二次拒絕；`CONFIG GET` 與前綴外的 `SET` 均回 `NOPERM`。因為鎖遇到 Redis 錯誤會放行，`/health` 正常不能取代此驗收；上面初次切換使用的 `ACL WHOAMI` 也已不在 app 白名單。

## 之後要注意

- `REDIS_URL` 不再出現在 manifests；改 Redis 位址或密碼時，要更新 `weamind-secret` 並重新建立 Pod。
- aclfile 是唯讀掛載，`ACL SAVE` 無法使用；改使用者要更新主機上的 ACL 檔。只有確認容器看得到新版檔案時，才適合用 `ACL LOAD`；否則只重建 Redis。
- 只回退權限收斂時，還原與現行 Secret 相容的 ACL，再重建 Redis 並重驗處理鎖。若是回退到最初未設 ACL 的版本，`weamind` 使用者會消失，Secret 才需要成對回退。
