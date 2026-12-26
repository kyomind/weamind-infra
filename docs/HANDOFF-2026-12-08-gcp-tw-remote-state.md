# HANDOFF：GCP 台灣區 VM 的 Terraform 遠端 state

整理日期：2026-12-27

> 後續實際執行與落點見 `docs/DONE-2026-12-08-gcp-tw-remote-state.md`。本文的「兩台都驗收才算完成」已由 Kyo 修訂：工作機不參與這份 GCP 的驗收，以該檔為準。

## MEMOS

- 已完成（2026-12-08）：本機 state 已備份、建立零差異 plan 基準並遷移到 GCS backend；主力機讀回四個原資源地址、plan 仍為 0（No changes）。證據見 `docs/DONE-2026-12-08-gcp-tw-remote-state.md`（commit `b6bec87`）。
- 本文「實作草案與驗收（未執行）」與「待辦」已失效。工作機不參與驗收（Kyo 決定），#23 保留待辦；#20、#24 仍 OPEN，備份保留期限待 Kyo 決定。
- 只做 `terraform/gcp-e2-micro-tw/`。不動 `terraform/gcp-free-tier-vm/`、Kubernetes 或 CI。
- Kyo 已選定 GCS backend，bucket 獨立準備，不為 bucket 另建 Terraform stack；先做唯讀盤點，再決定是遷移既有 state 或初始化新 backend。
- （已失效，見上）本次停在盤點：工作機這份 checkout 未找到 TW 的 `terraform.tfstate`、state 備份或本機 `terraform.tfvars`，PATH 也找不到 `gcloud`。**這不代表主力機沒有 state，也不代表 GCP 沒有 VM。** Kyo 選擇回主力機再查。
- （已失效，見上）沒有新增 backend 設定、建立 bucket、搬 state 或操作 GCP。接手先讀本檔與 `AGENTS.md`，只做已同意的唯讀確認；確認盤點結果和驗收條件後，再等 Kyo 同意實作。後續提問用 `ask_user_question`。

## 為什麼做

從工作上的一個 OpenTofu 案例延伸：公司讓同事和 CI 透過 S3 backend 共用同一份 state，靠鎖避免同時修改、用版本紀錄協助復原。兩台機器拿到相同的 `.tf`，不表示拿到相同的 state；Git 裡的資源宣告和 state 裡的資源對應是兩件事。我們只借用這個模式，不引入 AWS 或改用 OpenTofu。GCS backend 支援 state locking，且要求 bucket 已存在。參考 [HashiCorp GCS backend 文件](https://developer.hashicorp.com/terraform/language/backend/gcs)。

TW VM 的原始實作見 `docs/HANDOFF-2026-06-04-gcp-e2-micro-tw-terraform.md`。它記載當時只驗證 `plan`、尚未 `apply`；那是歷史紀錄，不是現在的雲端現況。`.github/workflows/ci.yml` 的靜態驗證使用 `terraform init -backend=false`，本次不打算讓 CI 存取遠端 state。

## 主力機唯讀盤點（已完成）

1. 確認是在主力機與正確 checkout。先看 `git status`，不要把其他工作的暫存內容帶進本次改動。
2. 確認 TW stack 當初使用的個人 GCP 專案、變數與 workspace。在原操作目錄找本機 state 和備份；只核對資源地址及必要的資源識別資訊，不把 state 或憑證印到聊天、寫進文件或提交 Git。
3. 用同一個 GCP 專案唯讀核對 TW VM 及相關 firewall rules；不能只查 VM 就認定整個 stack 是空的。將雲端資源與 state 的對應結果回報給 Kyo。

- **有效 state 與雲端資源相符**：先安全備份，再與 Kyo 確認遷移。若已有 drift，先記下遷移前的 plan 基準。
- **沒有 state，也沒有這組既有資源**：可初始化新的遠端 backend，不必順便建立 VM。
- **有雲端資源但沒有可信的 state，或兩邊對不上**：停止，先釐清是否有其他 state 或需要另議復原／匯入；不要拿空 state 跑 `apply`。

### 盤點結果與 Kyo 的決定

- 盤點時在主力機的 `main`，工作樹乾淨。TW stack 使用 `default` workspace；本機有被 Git 忽略的 state 和 tfvars，在 stack 目錄內未找到 state 備份。雲端查詢明確使用 tfvars 指定的同一個 GCP 專案。
- `google_compute_instance.e2_micro_tw` 對應 `asia-east1-b` 的現有 VM，狀態為 `RUNNING`，資源路徑與數字 ID 均相符。
- `google_compute_firewall.allow_http`、`google_compute_firewall.allow_https`、`google_compute_firewall.allow_ssh` 分別對應同一專案、同一 VPC 的三條現有規則；資源路徑相符，本機 state 未提供可比對的規則數字 ID。
- 四個地址均找到對應資源；這是身分核對，不是 drift 檢查，尚未跑 `plan`。Kyo 選擇先安全備份並記錄遷移前的 plan 基準，再另行確認遷移；本次只更新交接，未執行備份或遷移。

## 實作草案與驗收（未執行）

- 獨立建立私有 GCS bucket，啟用物件版本控管，限制 IAM，給 TW 一個專用 prefix。bucket 不在 TW VM stack 的管理範圍，日後銷毀 VM 不應把 bucket 列入刪除目標。
- 只新增 TW 的 backend 設定並更新該 README；不提交憑證或 state。若已有 state，依確認後的流程用 `terraform init -migrate-state`；沒有舊 state 則走一般的 backend 初始化。遷移本身不需要 `apply`。
- 遷移後確認能從遠端讀回原有資源地址，且 `plan` 沒有因遷移多出意外新增、替換或刪除。若是空 stack，初始化成功不代表已建 VM。確認靜態 CI 仍可不連 backend 通過。

## 同一工作階段的獨立變更

已在 `add-matt-pocock-skills` 分支提交 12 個專案 skills：`grill-with-docs`、`to-spec`、`to-tickets`、`implement`、`code-review`、`codebase-design`、`grilling`、`domain-modeling`、`setup-matt-pocock-skills`、`tdd`、`improve-codebase-architecture`、`triage`。已核對 `.agents/skills/` 實體檔、`.claude/skills/` symlink 與 `skills-lock.json`，原有 `stack-diagram` 保留。該提交與 Terraform 工作分開處理。

使用 `/to-spec` 或 `/to-tickets` 前需先跑 `/setup-matt-pocock-skills` 產出 `docs/agents/issue-tracker.md` 等前置檔案。本次未跑 setup。安裝器的 Snyk 掃描將 `domain-modeling` 和 `improve-codebase-architecture` 標為 Critical；未獨立核實，使用前需審閱報告與內容。

## 待辦

待 Kyo 確認後，先安全備份本機 state 並記錄遷移前的 plan 基準，再確認 GCS backend 遷移流程。目前沒有建立 GitHub issue。
