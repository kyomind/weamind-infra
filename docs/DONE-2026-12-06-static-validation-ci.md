# 靜態驗證 CI：terraform、YAML 與 prompt index

整理日期：2026-12-06

## MEMOS

- **狀態**：已完成並上 `main`（`03c01fb`）。issue [#17](https://github.com/kyomind/weamind-infra/issues/17) 關閉，PR [#18](https://github.com/kyomind/weamind-infra/pull/18) 合併；正向 PR、負例、`main` push 三段驗收都有 run 連結。
- **一句話**：`.github/workflows/ci.yml` 在 `ubuntu-latest` 的 `Validate` job 跑四段靜態檢查——`terraform fmt -check`、逐模組 `init -backend=false` + `validate`、`manifests/`／`helm/`／`learning/darkmind/` 的 YAML 語法、`.github/prompts/index.md` 同步——不連叢集、不用憑證、`permissions: contents: read`。
- **待處理**：一件待決。`terraform/gcp-e2-micro-tw/.gitignore` 排除了 `.terraform.lock.hcl`，該模組在 CI 每次解析最新 `google ~> 6.0`，與 `gcp-free-tier-vm` 行為不一致；是否把 lock file 納入 Git 屬 IaC 政策，尚未開票。
- **接手入口**：CI 契約看本文件〈CI 檢查什麼〉；跨 repo 流程看 `~/Code/Portal/docs/DONE-2026-12-06-github-actions-ci-batch-three.md`。

## CI 檢查什麼

`.github/workflows/ci.yml`（新增，與 `pages.yml`、`release.yml` 並存）：

| step | 指令 | 失敗時 |
| --- | --- | --- |
| Terraform fmt | `terraform fmt -check -recursive terraform/` | 印出未格式化檔名，exit 3 |
| Terraform validate | 逐 `terraform/*/`：`init -backend=false -input=false`（有 committed lock file 才加 `-lockfile=readonly`）後 `validate -no-color` | 該模組的 provider 或設定錯誤 |
| YAML syntax | `ruby -rpsych -e '... Psych.parse_stream ...'`（`manifests/`、`helm/`、`learning/darkmind/`） | 語法錯誤含檔名與行號 |
| Prompt index | `LC_ALL=C make update-prompt-index`，先印 `git diff` 再 `git diff --exit-code` | index 與 prompt `description:` 不同步 |

工具版本：`actions/checkout@v7`、`hashicorp/setup-terraform@v4.0.1`（`terraform_version: "1.15.1"`、`terraform_wrapper: false`）。緩慢但刻意的選擇：不設 provider cache（每次 init 重新下載），不上 tflint／kubeconform／trivy。

## 兩個踩到的坑

1. **`-lockfile=readonly` 不能一律套用**。`terraform/gcp-e2-micro-tw/.gitignore` 把 `.terraform.lock.hcl` 排除，repo 沒有那份檔；乾淨 checkout 上 `init -lockfile=readonly` 會 `Provider dependency changes detected`。票面原本要求每個模組都加，實測後改成「該模組有 committed lock file 才加」。本機會過是因為工作目錄留著被忽略的 lock file——典型的假綠。
2. **lock file 缺 linux 平台雜湊**。`gcp-free-tier-vm` 的 `.terraform.lock.hcl` 只有 darwin_arm64 的 `h1:`，Linux runner 上 readonly init 報 `the cached package ... does not match any of the checksums recorded in the dependency lock file`。修法：

```bash
cd terraform/gcp-free-tier-vm
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64
```

只新增一行 `h1:`（linux_amd64 目錄雜湊），commit `03c01fb`。日後若在其他平台跑，記得一起加 `-platform`。

## 驗收證據

| 項目 | 內容 |
| --- | --- |
| 本機基準 | fmt exit 0；兩模組 validate Success（Terraform 1.15.1）；20 個 YAML 可解析；`make update-prompt-index` 無 diff |
| 正向 PR | [CI 47633154990](https://github.com/kyomind/weamind-infra/actions/runs/47633154990) 綠 |
| 負例 | [CI 47632763681](https://github.com/kyomind/weamind-infra/actions/runs/47632763681) 紅在 `Terraform fmt`，log 指名 `terraform/gcp-e2-micro-tw/variables.tf`；草稿 PR #19 已關、分支已刪 |
| `main` push | [CI 47633736207](https://github.com/kyomind/weamind-infra/actions/runs/47633736207) 綠 |
| Pages 未受影響 | 最近一次 Pages run 仍是 `612ce7f`；`pages.yml` 的 paths 只含 `docs/site/**`、`docs/wiki/**` |

## 過程與處置

1. 本機基準 → 開票（seam 清單、四段檢查、`不連叢集` 邊界）→ 隔離 worktree 派工。本 repo `AGENTS.md` 的〈Commit Approval〉要求 Kyo 先看 diff 才 commit，這次取得當次特例授權：worktree 內可自行 commit，push／PR／合併由主 agent 執行。
2. 交付 `bad7381`；兩軸 review。接受：YAML 檢查改 `Psych.parse_stream`（只驗語法，anchor 不會假紅）、prompt index step 加 `LC_ALL=C` 與失敗時印 diff、README 條目精簡與標題改〈靜態驗證 CI〉、`README.en.md` 結構清單同步（`b107da7`）。駁回：`setup-terraform@v4.0.1` 改浮動 `@v4`（刻意精確 pin）、把 YAML glob 擴大到 `references/` 與 workflow 檔自身（票面明列三個目錄）。
3. 第一次正向 PR 紅在 lock file 缺 linux 雜湊，補 `terraform providers lock`（`03c01fb`）後綠。
4. `git push origin infra-ci:main` 遠端 fast-forward 整合；本地 checkout 用 `git pull --ff-only` 跟上。

## 限制

- CI 只做靜態驗證：不 `plan`、不 `apply`、不碰叢集，`manifests/` 的語意（apiVersion 是否存在、欄位是否合法）沒有驗，只驗 YAML 語法。
- `helm/` 只有 values 檔，沒有 chart，所以沒有 `helm lint` 標的。
- `gcp-e2-micro-tw` 的 provider 版本每次 run 可能不同（見待處理）。
- 負例只驗到 fmt 那一關，validate／YAML／index 三段各自的失敗路徑沒有負例覆蓋。
