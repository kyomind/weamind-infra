# GCP E2 Micro Taiwan VM

這個目錄是 `terraform/gcp-free-tier-vm/` 之後的第二個最小 Terraform 練習。

目標不是建立 production-grade GCP 架構，而是用 Terraform 建出一台台灣區、低成本、可 SSH 驗證的 `e2-micro` VM，並用第一個月帳單觀察實際成本。

## 這個目錄要解什麼問題

- 用 Terraform 管理一台不在 Free Tier 區域內的 GCE VM
- 保留與 free tier 版本相近的最小 IaC workflow：`plan`、`apply`、必要時 `destroy`
- 明確記錄這台 VM 的成本邊界，避免監控、備份或額外資源默默擴張

## 成本契約

第一版刻意使用下面這組規格：

- region：`asia-east1`
- zone：`asia-east1-b`
- machine type：`e2-micro`
- boot disk：`pd-balanced` 25GB
- external IP：ephemeral external IP，network tier 為 `STANDARD`
- monitoring：不安裝 Ops Agent，也不透過 startup script 安裝 monitoring agent
- backups：不建立 Backup and DR backup plan、snapshot schedule 或其他自動備份資源

25GB boot disk 是第一個月的保守起點，用來替 external IPv4、少量 network egress 或其他估算外項目保留緩衝。若第一個月帳單穩定，再評估是否擴到 30GB。

## 範圍邊界

- 這裡只建立一台 VM、三條必要 firewall rule，以及最小 SSH access path。
- 這裡使用既有 `default` network，不建立自訂 VPC、subnet、Cloud NAT、load balancer 或 IAM service account。
- 這裡不管理現行 WeaMind cluster；目前 Kubernetes deploy source 仍是 `manifests/`。
- 停止 VM 不等於停止所有成本；若不再需要這台 VM，應以 `terraform destroy` 移除本目錄建立的資源。

## 檔案

- `versions.tf`：GCS backend 宣告、Terraform 與 provider 版本約束
- `backend.gcs.hcl.example`：只含假值；實際設定放在 Git 忽略的 `backend.gcs.hcl`
- `provider.tf`：GCP provider 設定
- `variables.tf`：可調整參數，例如 project、region、zone、instance name、disk 與 SSH 輸入
- `main.tf`：VM 與 firewall resource
- `outputs.tf`：apply 後用來驗證的輸出
- `terraform.tfvars.example`：範例變數檔

## Backend 與 VM provider 的認證

兩台各自用個人 Application Default Credentials（ADC）向 IAM Credentials API 取得 backend 專用服務帳號的短效 access token。只有 GCS backend 使用這個短效身分：在 Git 忽略的 `backend.gcs.hcl` 填寫 `impersonate_service_account`，不要為此設定共用的 `GOOGLE_IMPERSONATE_SERVICE_ACCOUNT`、`GOOGLE_CREDENTIALS`，也不要把整機 ADC 改成 impersonated ADC。VM 的 Google provider 維持既有認證設定。gcloud CLI 登入不等於 ADC；不建立或交換長效 JSON 金鑰，不把憑證或 token 填入 backend 設定。

## 首次遷移既有 state（主力機）

遷移期間只由主力機操作原 TW Terraform 目錄；工作機維持暫停。以下各步都等 Kyo 當下同意，**不執行 apply**。

1. **建空 bucket。** 確認原目錄使用 `default` workspace、repo 外的私有本機備份與來源一致、已取得零差異 plan 基準。主力機先私下核對執行身分、目標專案、建立權限，以及會套用至新 bucket 的繼承 IAM 存取是否符合預期；有不明或非預期存取就先停。建立獨立於 VM stack 的全新 `asia-east1` 專用私有 bucket；在同一建立請求強制啟用 Public Access Prevention（PAP）與 Uniform Bucket-Level Access（UBLA）。唯讀確認目標、區域、兩項保護與 bucket 為空；PAP／UBLA 不會移除具名主體的繼承授權。
2. **建立 backend 專用服務帳號。** 不建立金鑰。若 IAM Service Account Credentials API 尚未啟用，另行取得核准才啟用。
3. **設定 bucket／IAM。** 啟用物件版本控管，不設定自動刪除舊版本。只在 TW bucket 授予 backend 服務帳號 `roles/storage.objectAdmin`（讀寫 state、列舉物件及建立／刪除鎖物件）；不給它專案層級 Storage 或 VM 管理權限。只在該服務帳號上授予核准的個人身分 `roles/iam.serviceAccountTokenCreator`，不在專案層級授予，不授權 CI。主力機私下確認短效身分可取得、有效權限符合範圍，目標 prefix 無既有 state（含歷史版本）或 lock；有不符就停。
4. **變更原目錄 backend。** 只帶入經審閱的 repo 變更，保留原有 state、`.terraform/`、provider lockfile 與 `terraform.tfvars`。複製範例為 `backend.gcs.hcl`，先確認未追蹤的設定受到 `git check-ignore backend.gcs.hcl` 保護，再私下填入 bucket、prefix 與 backend 專用服務帳號。這一步先不執行 `init`。
5. **遷移 state。** 確認來源仍有原本四個地址、state 與備份仍一致、仍是 `default`，並沿用 baseline 的 Terraform 與 provider 版本。由原操作目錄互動執行 `terraform init -migrate-state -backend-config=backend.gcs.hcl`；只在提示符合既有本機 state 搬到預期目標時確認。不用 `-reconfigure`、`-force-copy` 或 `-upgrade` 取代這次遷移，也不在無既有 state 的 worktree 執行。

初始化成功後，主力機以 `terraform workspace show`、`terraform state list` 驗證 `default` 與既有四個地址：`google_compute_instance.e2_micro_tw`、`google_compute_firewall.allow_http`、`google_compute_firewall.allow_https`、`google_compute_firewall.allow_ssh`。不可單獨執行 `terraform state pull`：它會將完整 state 寫到 stdout。需要比對時，直接把 stdout 接到只取 lineage／serial 的私下處理，確認讀取與解析皆成功，不印出完整 state，不把原始輸出存到 repo。核對遠端 lineage 與來源一致，私下留存遠端 lineage／serial 供工作機驗收。執行正常鎖定的 `terraform plan -detailed-exitcode -input=false`，預期與 #21 的零差異基準一致（exit 0）。對外只回報比對結果，不貼原始輸出。

若遷移中斷、身分／目標不符、state 無法讀回或 plan 非零，凍結操作並保留原備份和所有已寫入的遠端物件；不要重跑遷移、強制解鎖、回退、覆寫或刪除 state。備份至少保留到兩台驗收完成。

## 遠端 backend 已驗收後

主力機確認遷移成功前，不在其他目錄或機器初始化此 backend。工作機的唯讀驗收另行交接：使用自己的個人 ADC，私下配置相同 bucket、prefix、backend 服務帳號，且不得遷移第二份 state。兩台都要確認 `default`、原有四個地址及同一份遠端 lineage／serial；只回報是否一致，通過前不恢復工作機日常操作。

日常使用各機 Git 忽略的 `backend.gcs.hcl` 及 `terraform.tfvars`，不互相複製憑證。已完成該機接入後，日常有需要時以 `terraform init -backend-config=backend.gcs.hcl` 初始化，不加 `-migrate-state`。只做靜態檢查時沿用 CI 的 `terraform init -backend=false -input=false` 與 `terraform validate`，不用實際 backend 設定或 GCP 憑證。

若只是第一個月觀察成本，建議同時在 Cloud Billing 設定 budget alert。這件事不由本目錄 Terraform 管理，避免把帳務設定混進單台 VM 練習。
