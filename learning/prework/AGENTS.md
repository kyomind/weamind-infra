# Prework AGENTS.md

## 用途

`learning/prework/` 存放主題式外部預習 prework（以及少數 lesson 後補建的課後 homework，見下方「課後 Homework 型補強」）。

這份 `AGENTS.md` 是 `learning/` 底下的第二層規則檔，進入前提為二選一：

- 新主題依 root `AGENTS.md` 的 Learning Workflow Step 1 直接建立 prework。
- 經 `learning/AGENTS.md` 完成 prework decision 或課後 homework 判斷後進入。

這些檔案不是給 repo 內 AI 直接教學用的，而是給外部 AI 對話服務使用，目的是把純知識預習先外包出去，減少 repo 內協作時閱讀長篇通用教學的負擔。

每份 prework 在同一份文件中包含兩段：前半段是貼給外部 AI 的教學任務（建立最小理解骨架），後半段是學完後要帶回 repo 的學習報告回填區（收斂成可保存的紀錄）。兩段之間通常加一句簡短邊界說明，提醒外部 AI 先完成教學，再回到報告模板。

格式骨架請看 `learning/prework/prework-template.md`；本檔只保留規則與流程。

## 責任邊界與路由

- 本檔負責：prework 的命名規則、交付形式、建立流程、內容原則，以及課後 homework 型補強規則。
- 判斷是否需要外部預習（含 readiness 問句）：回 `learning/AGENTS.md`。
- 已確定進入 repo-backed lesson：改看 `learning/lessons/AGENTS.md`。
- 格式骨架：改看 `learning/prework/prework-template.md`。

## CKA 邊界

純 CKA 考試資料的歸屬依 root `AGENTS.md` 的 `CKA Repository Boundary`（統一放 `CKA-Notes`，既有 CKA 取向 prework 僅作歷史紀錄）。本目錄的局部規則：

- 只有當使用者明確要先補一個通用概念，之後再回來對照 WeaMind manifests、docs、commands 或 debug sequence 時，才在本目錄建立新 prework。
- CKA 題目可以作為這類 prework 的明確輸入，但不能只因為 repo 內有歷史 CKA prework，就自行推導下一個考試主題；純考試解題、刷題紀錄或整理 CKA notes 不在這裡建立平行副本。

## 外部 AI 與 repo 內協作的分工

每份 prework 的核心目的，是把外部 AI 的教學任務、範圍與節奏寫清楚，讓它自然聚焦在「純知識預習」與「最小理解骨架」，不自行延伸到專案細節。

外部 AI 負責：

1. 名詞理解與白話解釋
2. 建立最小理解骨架
3. 用少量問題做輕量理解確認

repo 內 AI 協作負責：

1. 對照 WeaMind 實際 manifests 與文件，指出專案特定設計選擇
2. 帶 YAML 觀察、操作題與 debug 題
3. 追問 Why、trade-off、debug sequence 與驗收練習
4. 視需要更新 `.privatedocs/ai-memories.md`

## 命名規則

prework 檔名一律使用 `YYYY-MM-DD-slug.md`（例如 `2026-03-09-ingress-basics.md`、`2026-03-10-ingress-debug-story.md`、`2026-03-12-deployment-pod-management.md`）：

1. 日期放前面，使用西元年與兩位數月份、日期。
2. `slug` 使用英文小寫與連字號。
3. `slug` 應描述外部 AI 要教的核心主題，不要取太泛。
4. 同日原則上一份 prework；若需拆成兩份，第二份在 `slug` 上明確區分。

## 新 prework 應如何產生

在新的對話裡產生 prework 時，repo 內 AI 協作應遵守以下流程：

1. 確認已進入 prework 路徑（root `AGENTS.md` 新主題 Step 1，或已完成 `learning/AGENTS.md` 的判斷）。
2. 若有 active plan，對照它確認日期、主題與學習範圍；沒有時以使用者指定的主題為準。
3. 判斷這次主題有哪些內容屬於「純知識預習」，哪些內容應保留到 repo 內做專案對照。
4. 在 `learning/prework/` 建立新檔，檔名依 `YYYY-MM-DD-slug.md`，骨架參考 `learning/prework/prework-template.md`。
5. 內容必須明確寫出：
   - 這次要學什麼
   - 這份 prework 要怎麼用
   - 要建立的最小理解骨架
   - 建議教學順序
   - 學完後要產出的學習報告格式
6. prework 建立後，預設先停在 prework 階段，等使用者完成外部預習後，回到 root `AGENTS.md` 的 Learning Workflow 進入設計討論；使用者開口要 lesson 時才進入 `learning/lessons/`。
7. 正式交付外部預習前，再快速自檢一次，確認內容符合本檔的結構與輕量原則。
8. 寫完後，若有必要，更新 `.privatedocs/ai-memories.md`，記錄新的 prework 已建立。

## 內容原則

### 原則 1：先學骨架，不先考試

prework 的目標不是讓外部 AI 一開始就考使用者，而是先幫使用者聽懂該主題最需要的基礎。

### 原則 1.5：保持輕量

prework 應盡量短、小、直接。目標是讓外部預習控制在 45 到 60 分鐘左右，而不是寫成需要花 2 小時執行的微型課程。能少一個 section 就少一個 section，能少一組要求就少一組要求，只保留真正必要的骨架、限制和輸出。

### 原則 2：只教本次要用到的知識

不要讓外部 AI 把主題擴展成 Kubernetes 全科總複習。

### 原則 3：用正向邊界引導

優先寫清楚教學任務、範圍、節奏與輸出。當責任被定義得夠清楚時，外部 AI 自然較容易維持聚焦，不需要堆疊太多負向限制語句。

### 原則 4：專案細節留在 repo 內對照

repo 路徑、資源名稱、具體 YAML、CI/CD workflow、TLS 資源名稱等，應由 repo 內 AI 協作對照實際檔案處理。外部 AI 這裡只需要理解背景與概念脈絡。

### 原則 5：最後一定要產出可回帶的學習報告

每份 prework 最後都應要求外部 AI 產出：

1. 一份完整的學習報告，而不是只在對話中簡短回答「今天學到什麼」
2. 重點摘要
3. 白話版理解
4. 目前卡住處
5. 帶回 repo 內做專案對照的問題

## 課後 Homework 型補強

若 repo-backed lesson 已完成或接近完成，但收尾時發現仍有一小塊通用骨架待補齊，可在 `learning/prework/` 補建輕量 homework 型 prework。重點不是回頭重做 lesson，而是把已碰到但未完整展開的通用知識交給外部 AI 輕量補學。

- **存放與標示**：仍放在 `learning/prework/`，但檔案前言必須明確標示為課後補強 homework，不是正式課前預習。
- **命名**：沿用 `YYYY-MM-DD-slug.md`，建議在 `slug` 加入 `followup`、`review` 或 `homework`（例如 `2026-03-24-k8s-debug-tools-followup.md`、`2026-03-24-k8s-debug-tools-homework.md`）。
- **流程與原則**：可直接從「判斷哪些內容屬於通用補強、適合交給外部 AI」開始，其餘仍遵守本檔的輕量、結構與學習報告輸出原則。

## 目前範例

- 範例 prework：`2026-03-09-ingress-basics.md`
- 範例課後 homework：`2026-03-24-k8s-debug-tools-followup.md`
- 模板：`prework-template.md`

新增 prework 時先看本檔再參考既有範例，不要機械複製內容，應根據主題調整最小骨架與教學順序。
