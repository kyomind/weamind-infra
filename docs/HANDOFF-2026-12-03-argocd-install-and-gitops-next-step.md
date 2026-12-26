# Argo CD 安裝完成與 GitOps 接管前交接

整理日期：2026-12-27

## MEMOS

- **2026-12-27 核對：** 自動同步驗收仍無紀錄。2026-12-25 接管後已有三個改動 `manifests/` 的 PR 合併（#32 2026-12-25、#33、#34 2026-12-26），但 repo 沒有自動觸發、revision 對上、`Synced`/`Healthy`、`make rollout` 或功能驗證的紀錄，本輪未連叢集（未驗證）。
- 接手先唯讀查 `argocd` Application 的 revision、operationState 與 health，再補記結果；勿直接 apply。下方 2026-12-03 原始交接與「下次接手流程與待辦」的安裝與建立 Application 步驟已失效；`Makefile`／部署回滾責任已由 2026-12-26 的 `README.md`、`AGENTS.md`（`9e4b7c2`）改為 Argo CD 路徑。selfHeal、prune、Sealed Secrets 仍尚未做。

**2026-12-25 更新：已接管，勿重建或重跑首次同步。** `argocd/weamind.yaml` 管理同步政策，不在自己的監看目錄內。live 已啟用自動同步，`prune`、`selfHeal` 關閉。要暫停後續自動同步，須先核准再將 live 的 `spec.syncPolicy.automated.enabled` 設為 `false`，並對齊檔案；這不會取消進行中的操作。

- 建立 Manual Application 後為 `OutOfSync`、`Healthy`。19 個資源的 last-applied 去除空 annotations 後與 Git 相符。`kubectl diff` 模擬加入追蹤註記只見 19 筆註記與 generation 差異，非 Argo CD 原生 diff。
- 首次 patch 遭拒，重讀確認尚無 operation 且 resourceVersion 已變，不能確定拒絕原因。重新檢查後帶最新 resourceVersion 以 merge patch 指定 `207a10d` 完整 SHA、不 prune。結果 `Succeeded`、19/19 `Synced`、`Healthy`，前後端 2/2、1/1，Pod UID 和重啟次數未變。再啟用自動同步，確認 live spec 與檔案一致。
- **合併後驗證**：PR #31 合併至 `main` 後，CI 通過，Argo CD 的 `status.sync.revision` 已跟到 `2e9b870`，19/19 `Synced`、`Healthy`。這次沒改 `manifests/`，只確認 Argo CD 讀到了新提交，不能當作自動部署的證據。
- **待驗收**：下次真正改動 `manifests/` 的 PR 合併後，不手動部署，確認新 revision 的自動同步紀錄、`Synced`、`Healthy`、`make rollout` 及實際功能。若失敗先看 conditions 與 operationState，不要直接 apply。只有文件或 Application 本身的 PR 無法驗證此流程。事後複習見 `learning/walkthroughs/2026-12-25-argocd-gitops.html`。製頁時已重跑唯讀檢查，未重做叢集寫入。

### 2026-12-03 原始交接（以下停點已失效）

- **本文件是回顧整理**：安裝操作發生於 2026-10-16；本次整理沒有重新查詢或修改叢集。下述版本、Pod 狀態是當時的證據，不是 2026-12-03 的即時狀態。
- **已完成**：Kyo 親手以 Helm 安裝 Argo CD；AI 從 Herdr 另一個 terminal tab 讀取結果，確認 release deployed、七個 Pod 全部 Ready。Kyo 另回報已登入 UI；AI 沒有親眼驗證瀏覽器畫面。
- **停點**：AI 已提供建立 `weamind` Application 的 UI 操作，但 Kyo 沒有回報已建立，之後要求暫停與整理。不能把「提供過步驟」寫成「已執行」。
- **較晚的 repo 證據**：`CHANGELOG.md` 的基準紀錄、`docs/DONE-2026-11-14-release-management.md` 仍記載 Argo CD 已安裝、尚無 Application。整理當下的 `manifests/` 也沒有 Application YAML；但檔案不存在不代表叢集裡一定不存在，仍要查 live state。
- **下一步**：先恢復討論，核對是否已有 Application、實際 release 與同步政策，再與 Kyo 確認接管範圍。若尚未建立，先用 Manual sync 建 Application、看 diff，未經核可不要按 Sync。
- **本次採用的安全推進順序**：Manual → 檢視 diff → 核准後首次 sync → 驗證 → 再討論 automated、selfHeal，最後才評估 prune。不要照舊 checklist 一開始就全開。
- **目前沒有已確認的安裝故障**；GitOps 接管、Sealed Secrets 與部署責任移交尚未完成。
- **不要自動延伸範圍**：本次整理不修改 manifests、Makefile、舊 lesson 或歷史計畫，不代表已完成整堂 lesson。下一次應遵守最新 `AGENTS.md`，每次叢集變更都要當下取得 Kyo 同意。

## 背景與文件入口

本次接續的是既有 GitOps 主題：把 WeaMind 從手動部署，逐步改成由 Argo CD 持續比對並同步 Git 的期望狀態。

- `weamind`：應用與 release image 的來源；既有流程會對 infra repo 提出 image 更新 PR。
- `weamind-infra`：保存部署宣告；當時部署仍透過 `Makefile` 的 `make deploy` 執行 `kubectl apply -f manifests/`。
- 安裝 Argo CD 不等於啟用 GitOps：必須另建 Application，宣告來源、目標與同步政策。

相關檔案：

- `learning/prework/2026-07-13-gitops-argocd-core-model.md`：2026-10-15 已回填的概念預習報告，不需因 lesson 目錄日期較早而重做。
- `learning/lessons/2026-07-13-gitops-argocd-basics/`：既有 lesson 骨架。本次對話完成 Step 1，但未回填其實作檔；不要只看骨架的「未開始」就重跑安裝。
- `docs/gitops-implementation-checklist.md`：舊實作草案，不是執行證據；部分內容需要重新討論。
- `docs/DONE-2026-11-14-release-management.md`、`references/release-management.md`：較晚的部署與版本規則。GitOps 預定追 `main`，tag 表示已部署驗證的狀態，不是部署觸發點。

## 已執行過程與證據

### 1. 安裝前盤點

Kyo 在另一個 Herdr terminal tab 執行檢查，AI 直接讀取輸出，沒有要求再次貼回：

```bash
kubectl config current-context
kubectl get nodes
helm list -A
kubectl get namespace argocd
```

當時的結論：節點均 Ready；Helm 已有 Traefik 與監控 release，沒有 Argo CD release；`argocd` namespace 不存在。另已核對部署目標。節點版本、連線方式與個別節點資訊不收錄於這份公開文件。

### 2. 查看 chart 並固定版本

```bash
helm repo add argo https://argoproj.github.io/argo-helm
helm repo update argo
helm show chart argo/argo-cd
```

當時讀到：

| 項目 | 值 |
| --- | --- |
| Chart | `argo/argo-cd` |
| Chart version | `10.10.5` |
| appVersion | `v3.5.5` |

chart version 是 Helm 套件版本，appVersion 是其應用版本，兩者不能混用。這是當時固定的版本，不是下次應直接升級或重裝的指示。

### 3. Helm 安裝

以下是當時實際執行的指令，保留供理解與重現；不是下次接手時要直接執行的命令：

```bash
helm upgrade --install argocd argo/argo-cd \
  --version 10.10.5 \
  --namespace argocd \
  --create-namespace \
  --set server.service.type=ClusterIP \
  --wait --timeout 5m
```

終端證據：

- `Release "argocd" does not exist. Installing it now.`
- `STATUS: deployed`
- `REVISION: 1`
- `DESCRIPTION: Install complete`

接著執行 `kubectl get pods -n argocd`，以下七個元件均為 `1/1 Running`、零重啟：application-controller、applicationset-controller、dex-server、notifications-controller、redis、repo-server、server。

`--wait` 用來等待 Helm 判定相關資源就緒，不代表所有產品功能已驗證。若未來安裝逾時，也不能假定已自動撤銷；應先查 release 與資源現況。

### 4. 釐清 `--set` 與預設值

Kyo 追問 `--set server.service.type=ClusterIP`，這次釐清：

```yaml
server:
  service:
    type: ClusterIP
```

這是覆寫 chart 的 values，再由 template 產生 Kubernetes Service 的 `spec.type`，不是直接修改任意 Kubernetes 欄位。value 路徑必須由 chart 定義。

AI 最初沒有先確認預設值，經 Kyo 指出後，才實際查詢：

```bash
helm show values argo/argo-cd --version 10.10.5
```

確認這版預設已是 `ClusterIP`。所以本次首次安裝的 `--set` 屬於明示意圖、不是必要設定；實際執行仍有保留，並無問題。日後升級時則需連同現有 release values 判斷，不能直接推論刪除參數必然會重設設定。

### 5. UI 登入

AI 提供以 port-forward 存取 UI、將初始密碼直接複製到本機剪貼簿的做法，避免在對話或終端輸出密碼。Kyo 隨後明確回報「登入了」。

驗證分級：

- **AI 看過的證據**：Helm 安裝成功與 Pod 就緒輸出。
- **使用者回報**：UI 登入成功。
- **未獨立驗證**：登入後頁面、Application 清單與 UI 功能。

AI 嘗試透過 Playwright 連接既有 Chrome，但該瀏覽器沒有開啟所需的遠端除錯介面，未能接入；沒有修改瀏覽器設定。這是當次工具連線的限制，不是「Pi 永遠不能控制使用者瀏覽器」。本次未因此另取登入憑證或建立新登入 session。

## 已提出但尚未確認執行：Application

AI 最後提供的 UI 操作是 NEW APP → 以下欄位 → CREATE，並明確要求先不要 SYNC：

| 欄位 | 建議值 |
| --- | --- |
| Application Name | `weamind` |
| Project Name | `default` |
| Sync Policy | `Manual` |
| Repository URL | `https://github.com/kyomind/weamind-infra.git` |
| Revision | `main` |
| Path | `manifests` |
| Cluster URL | `https://kubernetes.default.svc` |
| Namespace | `weamind` |

此處 cluster URL 是 Argo CD 在叢集內使用的 Kubernetes Service，不應直接照抄操作者電腦上的 API endpoint。

**沒有 CREATE 或 SYNC 的執行證據，也沒有 Synced／Healthy 的驗收結果。** 下一次不得跳過確認就當作已建立。

## 下次接手流程與待辦

1. **先讀最新規則並盤點，不先變更。** 可用唯讀查詢確認：

   ```bash
   helm list -n argocd
   kubectl get pods -n argocd
   kubectl get applications.argoproj.io -n argocd
   ```

   若已有 Application，先查其 source、destination、syncPolicy 與 status，不要重建或覆蓋。讀取終端時重新探索 Herdr pane ID，舊 session 的 ID 不可當成固定位置。

2. **討論目前 manifests 的接管範圍。** 安裝對話之後 repo 已有其他變更，不能繼續使用當時「7 個 YAML」的假設。檢查目前的 manifests、Secret 來源、資源所有權與其他部署入口，再定驗收標準。
3. **確認後才建 Application，先 Manual。** UI 操作適合 Kyo 建立手感；後續也要討論 Application 宣告如何納入版控。舊草案把它放進自己監看的 `manifests/`，這涉及自我管理，需先決定是否採用，不要不加說明地照抄。
4. **先看 diff，再取得首次 sync 核可。** 比對預期資源與變更，未確認前不開 automated、selfHeal 或 prune。首次同步後再分開驗證 sync 狀態、健康狀態與應用功能。
5. **後續尚未做**：selfHeal 實測、prune 政策、Sealed Secrets 方案與復原驗證、Makefile／部署與回滾責任移交。這些是待討論範圍，不是已核准連續執行的任務。

舊 checklist 仍有幾點不能當成現成操作指令：固定「每 3 分鐘」不是所有事件的反應時間保證；刪除 Application 的效果取決於 finalizer 與級聯刪除選項；Secret 的接管也不能直接以刪除現有 Secret 當預設方案。執行到相關階段時，先重新設計並取得核可。

## 本次整理的範圍與未做事項

- 新增本交接文件，沒有重新部署、安裝、升級或同步。
- 沒有已確認的安裝 issue；待處理的是上述未完成的 GitOps 導入工作。
- 沒有回填 QA、report 或代填使用者理解，沒有建立 flashcards，也沒有修改歷史計畫。
- 沒有新增 CHANGELOG 項目：本次僅回顧文件；Argo CD 已安裝、未接管的基準已記在既有 CHANGELOG。未來真的導入 GitOps 時，再依當時的 release 規則記錄。
- 沒有 commit、push、開 PR 或發版；文件留在 working tree 供 Kyo review。
