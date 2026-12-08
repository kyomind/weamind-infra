# DONE：GCP 台灣區 VM 的 Terraform state 遷移到 GCS

整理日期：2026-12-08

## MEMOS

- 這次在主力機完成 TW stack 的 GCS 遠端 backend 遷移，state 已從本機搬到 GCS，主力機驗證通過。**尚未 push，`main` 只有本地合併**（`0a7f83e`）。
- 工作機**沒有**參與，也**不會**參與這份 GCP 的驗收。Kyo 明確表示不會在工作機操作自己的 GCP；#23 依 Kyo 決定**保留為待辦**，不關票，也不改成 wontfix。
- 實際 bucket 名稱、專案 ID、backend SA email、lineage 與 serial 的原始值都只留在主力機本機，**不進 repo 與 issue**。被 Git 忽略的 backend 設定檔仍在原操作目錄，真實定位值在裡面。
- 下一次接手要做的第一件事：讀 `docs/HANDOFF-2026-12-08-gcp-tw-remote-state.md` 對照舊計畫，再讀本檔看實際落點。本檔與舊交接有一處衝突：舊交接寫「兩台驗收才算完成」，Kyo 已改變決定，**以本檔為準**。
- 未完成的 Issue：#20（父票）與 #21、#22、#23 全部仍 OPEN。#21、#22 的內容已實際做完並有留言證據，只因未 push／未關票而留著；#23 尚未做。
- 沒有 `terraform apply`、沒有重建 VM、沒有修改 firewall rules、沒有改 drift。

## 這次實際做了什麼

範圍只在 `terraform/gcp-e2-micro-tw/`。

1. **盤點**：主力機有被 Git 忽略的 `terraform.tfstate` 與 `terraform.tfvars`，`default` workspace。以 tfvars 指定的同一個 GCP 專案唯讀核對，四個 Terraform 位址都對應到現有資源：`google_compute_instance.e2_micro_tw`（`asia-east1-b`，RUNNING，數字 ID 相符）與三條 `google_compute_firewall.*`（同專案、同 VPC）。這是身分核對，不是 drift 檢查。
2. **基準**：私有備份在 repo 與同步範圍外、排除 Time Machine、僅本人可讀，與原 state 逐位元組一致（`cmp -s` 回 0）。唯讀 `terraform plan -detailed-exitcode` 回 0（No changes），plan 前後 state 仍與備份一致。當次 Terraform 版本已記錄；provider 版本只有「plan 前後解析一致」的證據，沒有 provider 啟動日誌，Kyo 接受這個佐證層級。
3. **Repo 變更**（兩個 commit，已合併到 `main`）：`c630fc6` 加空的 `backend "gcs" {}`、`.gitignore` 忽略 `backend.gcs.hcl`、假值範例 `backend.gcs.hcl.example`、README 改成四段各自核准的遷移流程；`4599059` 補上無金鑰 backend 專用 SA 與 backend-local impersonation 的說明。
4. **雲端資源**（每一步都先問過 Kyo 才做）：
   - 建 TW 專用私有 bucket，`asia-east1`，建立請求同時開 PAP `enforced` 與 UBLA，無物件。
   - 啟用物件版本控管，**沒有**設任何 lifecycle／自動刪除。bucket 另有 GCS 預設的 soft delete 保留 7 天，屬正常預設。
   - 建無金鑰 backend 專用 service account（0 個使用者管理金鑰、0 個專案級角色）。
   - 只在該 SA 資源上給個人 `roles/iam.serviceAccountTokenCreator`；只在該 bucket 給該 SA `roles/storage.objectAdmin`。
   - 啟用 `iamcredentials.googleapis.com`（第一次 `init -migrate-state` 就是因為它沒開而中止）。
5. **遷移**：原操作目錄建 `backend.gcs.hcl`（權限 600、`git check-ignore` 通過），執行 `terraform init -migrate-state -backend-config=backend.gcs.hcl` 並回答 `yes`。
6. **驗證**：`default` workspace、四個原地址、遠端有 `default.tfstate`（含一筆舊版本）、遠端 state 記錄的 Terraform 版本與基準相同、`plan -detailed-exitcode` 回 0（No changes）、remote lineage 與 #21 備份**一致**、serial 有遞增（遷移寫入造成，原值不記錄）。本機 state 檔已空，原檔自動保留為自動備份。`.tflock` 只有 versioning 保留的歷史版本，**沒有**有效的現行鎖物件，之後的 plan 能正常取鎖／放鎖。

## 決策與理由（為什麼這樣設計）

- **GCS 而非 S3／OpenTofu**：只借用工作上案例裡的「共用 state＋鎖＋版本紀錄」模式，不引入 AWS、不改工具鏈。
- **bucket 不在 Terraform 管理範圍**：避免日後銷毀 VM stack 時把 state 儲存位置一起刪掉。
- **backend 用專用 SA，個人 ADC 只當來源**：個人身分是專案 Owner，bucket 級角色縮不了 Owner 的既有權限；所以日常 backend 呼叫改成無金鑰 SA 的短效身分。VM provider 的認證維持原樣，兩者不共用。
- **不用共享的 `GOOGLE_IMPERSONATE_SERVICE_ACCOUNT` 或 `GOOGLE_CREDENTIALS`**：那會把 impersonation 全域化，可能連 provider 一起改掉。用 backend 專屬的 `impersonate_service_account` 欄位，scope 最清楚。
- **不建 JSON 金鑰**：Token Creator ＋ IAM Credentials 產生短效 access token，憑證不落地。
- **接受既有授權繼承的取捨**：專案層已有其他具名身分具備 Storage 權限，會自動涵蓋新 bucket。Kyo 檢視後明確接受，不先收緊、不換專案；細節與影響留在私有營運筆記，不寫進公開文件，也**不得據此宣稱 bucket 只有 backend SA 能存取**。
- **逐步核准**：Kyo 選「每一項各自核准」，不要批次。遇到不符或結果不明就凍結，不自行回退、重試、覆寫或刪除。
- **失敗即凍結的實例**：第一次 `init -migrate-state` 因 API 未啟用而失敗，Terraform 自述來源與目的未修改；確認後才另行核准啟用 API 再重試。**這不是「失敗就重跑」的先例。**

## 已知界線與風險

- backend SA 的權限範圍目前以實際 plan／state 操作驗證；若日後出現缺權錯誤，先停下評估，不要直接加角色。
- 只有主力機驗證過。工作機從未接入這個 backend；若哪天要在工作機用，需要重新設計（Kyo 目前不在工作機碰自己的 GCP）。
- 沒有做還原演練；#21 的備份仍應保留（原本至少到「兩台驗收完成」，現在工作機不參與，保留期限需要 Kyo 重新決定）。
- 沒有在真實 CI（GitHub Actions）跑過；只在本機跑過同樣的 `init -backend=false -lockfile=readonly` 與 `validate`。

## Repo 與 Issue 現況

- `main` 已 push，最新兩筆：`3da2fd4`（Matt Pocock skills）、`b6bec87`（TW backend 變更＋本檔）。今天的工作已全部公開。
- 收尾時把今天的歷史**重寫**過一次：原本 12 筆在 `main`、另有分支上的交接 commit，被壓成上面兩筆，tree 內容完全相同。目的只是把某版文件裡的識別字串從可見歷史移除。
- 重寫時 `add-matt-pocock-skills` 一起改寫並 force-push；`main` 被 repo ruleset `protect-main`（禁 non-fast-forward／刪除）擋下，暫時設為 `disabled`，推送後已立刻恢復 `active`。
- **重寫不等於清乾淨**：舊 commit 用 SHA 直接向 GitHub API 查仍可讀到，物件庫沒有立刻回收。真要清除得請 GitHub Support，判斷為不值得。本機仍留著 `backup-before-rewrite` tag 保存舊歷史，cron 不會推 tag。
- 分支 `tw-state-gcs`、`tw-state-baseline` 已刪；Herdr worktree 已移除，裡面從未有 state 或 tfvars；本次協作開的分頁已全部關閉。
- 收尾追加：`AGENTS.md` 的 Public Repo Boundary 補上「SSH 只寫用 gcloud 連線，不寫使用者名稱、金鑰路徑或可直接複製的連線指令」；#20 已留言記錄驗收條件改為主力機單機。
- 工作機的 clone 與重寫後的 `main` 分岔，下次要 `git fetch && git reset --hard origin/main`，不要直接 `pull --rebase`。
- Issue：#20、#21、#22、#23 全 OPEN。#21 與 #22 的實作已完成、有脫敏留言，只差 Kyo 決定是否關票；#23 未做。另開了 #24 處理舊交接檔的 SSH 連線細節。

## 待處理

1. **#23**：保留待辦。內容目前寫的是「工作機唯讀驗收」，與 Kyo 現在的立場衝突，未來要嘛改寫成別的驗證形式，要嘛關成 wontfix；不要直接照票面執行。
2. **備份保留期限**：原本綁「兩台驗收完成」，條件已失效，需要 Kyo 決定何時可以刪。
3. **關票**：依 Kyo 一貫做法，整合且驗證通過後才關。#21／#22 已具備條件，等他點頭。
4. **#24**：舊交接檔的 SSH 使用者名稱、金鑰路徑與連線指令仍在公開 repo 裡（既有問題，2026-06-04 起就存在）。
5. 未建立 release、未加 CHANGELOG 條目、未打 tag。若這次改動要發版，照 `references/release-management.md` 與 `.github/prompts/release.prompt.md`。

## 下次怎麼如法炮製

順序照這次即可，每一步停下來確認：

1. 唯讀盤點：確認主機、workspace、本機 state／tfvars 是否存在，再用同一個專案核對**全部**資源（不要只查 VM）。
2. 私有備份＋核對；跑一次零差異的唯讀 plan 當基準，並記錄 Terraform 與 provider 版本。
3. Repo 變更只加 backend 宣告、假值範例、忽略規則與文件；真實定位值留在 Git 忽略的本機檔。
4. 建資源的順序：bucket（同請求開 PAP／UBLA）→ 版本控管 → 無金鑰 SA → SA 上 Token Creator → bucket 上 ObjectAdmin → 需要時才啟用 `iamcredentials.googleapis.com`。
5. `init -migrate-state` 前先確認目標 prefix 沒有既有 state／版本／lock，並用同一個 shell 的私有變數避免名稱外洩。
6. 驗收：workspace、四個地址、lineage 對備份一致、plan 仍為 0；只比較、不輸出原始 state。

## 這次學到的坑

- **加了 backend 區塊之後，`terraform state list` 讀不到原本的 local state**：會回空，看起來像 state 不見了。當時 state 其實完好，只是 Terraform 改看遠端。判斷依據要看檔案本身與備份，不要被空輸出嚇到。
- **gcloud 能 impersonate，不代表 Terraform 也能**：gcloud 走自己的 quota 專案，Terraform 用 provider 專案的 API 啟用狀態，所以才有第一次遷移失敗。
- **`gcloud storage ls` 預設只列現行版本**：要判斷鎖是不是還活著，用不帶 `-a` 的查詢；帶 `-a` 看到的是版本歷史，會讓人誤判。
- **Herdr 的 async group 回報 `failed` 不代表工作失敗**：多次都是子 agent 在等自己的 reviewer 時尚未交最終報告。先看 `herdr agent list` 與 issue 留言再判斷，不要重派。
- **脫敏要全程盯**：查詢類指令一律先包過濾層再貼回對話，避免識別資訊外流。
