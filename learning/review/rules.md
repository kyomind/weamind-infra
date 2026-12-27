# Review Notes 寫作規則

## 目的

`learning/review/notes.md` 是 WeaMind infra 複習模式的即時問答筆記。

它不是正式 lesson，也不是完整報告；它的用途是把使用者複習時臨時提出的疑問，整理成之後可以快速回看的短版解析。

## 適用與排除

當使用者啟用 `review-mode`，或明確表示現在是在複習、不要進行課程時，AI 應依照本文件寫入 `learning/review/notes.md`。

只記錄使用者真正提出的技術問題、架構問題、debug 問題或需要保留的概念釐清。

不用記錄：

- 純確認語氣，例如「了解嗎」
- 沒有形成技術疑問的閒聊
- 使用者明確說不要記下來的內容
- 只是在要求 AI 改文件格式的中介指令，除非該指令本身就是要保留的 Review 規則

如果追問其實是在修正文風、格式或記錄原則，而不是形成新的複習內容，優先更新規則，不要追加到 `learning/review/notes.md`。

## 成品邊界

檔案內只保留可直接使用的最終內容。

- 不要把 AI 的思考過程、修改紀錄、自我提醒、階段性註解寫進 `learning/review/notes.md`
- 若需要說明取捨、判斷或修改理由，放在當下對話回覆中，不放進成品筆記
- 若某個原則需要長期保留，更新 `learning/review/rules.md`，不要把它寫成 `learning/review/notes.md` 的一題筆記

## 基本格式

`learning/review/notes.md` 的每個 H2 都是一個使用者問題。

```md
## <使用者問題的精簡標題>

<回答與解析>
```

標題可以稍微整理使用者的口語問法，但要保留原本技術意圖。標題用直述句或疑問句都可以，看哪種讀起來更自然。若使用者用語音輸入造成小錯字或轉錄偏差，直接改成正確術語，不需要特別指出。

## 內容與風格

以短段落為主，常搭配少量 bullet、短指令區塊或簡短對照。

實際上最常見、也最推薦的結構是「起承轉合」：

1. 起：先用 1 句短答直接回答
2. 承：中間用 2 到 4 個 bullet 拆關鍵理由、層次或對照
3. 轉：當題目涉及取捨、使用情境或常見誤解時，用 1 到 2 個短段落整合重點；若題目單純，可省略
4. 合：最後用 1 句「一句話記法」收斂

如果題目非常小，也可以只有短段落加一句話記法，不一定每題都硬加 bullet。如果題目已經能在「起、承、合」內講清楚，就不要硬補「轉」。

風格範例請參照 `learning/review/note-samples.md`，寫入時以該檔案的簡潔程度為標準。

例外：如果有重要的、可以一目了然的表格，應該保留。表格適合用於對照、比較、取捨類的內容。

表格、ordered list、code block 都可以使用，只要它們能明顯提升可讀性。

- 表格：適合對照、比較、取捨
- ordered list：只用在明顯有順序、固定步驟或先後流程的情況
- 一般列點：若沒有強烈順序需求，預設使用 bullet list 即可

每一題的內容應該：

- 先直接回答問題
- 補上必要原因、邊界或 trade-off
- 當問題明確涉及 WeaMind 或需要 repo 依據時，使用 WeaMind repo 內的實際架構、manifest、文件或 lesson note 作為依據
- 寫成使用者之後能直接拿來重講的版本
- 避免把一題擴成完整 lesson

風格限制：

- 預設先短答，再補必要背景，不要一開始就長篇展開
- 若需要展開，優先使用「短答 -> 少量 bullet -> 一句話記法」這種節奏，而不是連續長段落
- 若重點超過 4 個 bullet，優先拆成短段落、表格或更小的對照，不要把所有資訊硬塞進同一串列表
- 段落不要太長；同一段若同時包含路徑、判斷語意、失敗後行為或多個角色對照，應拆成短段或簡短 bullet，讓筆記容易掃讀
- 能用 2 到 5 句講清楚時，不要硬拆成很多 bullet；但若題目本身有明顯的分層、對照或步驟，少量 bullet 通常會比純段落更貼近既有 notes 風格
- 優先使用直接句型，例如「簡答：...」「比較準的說法是：...」
- 保持像複習教練的語氣：短、準、可重講，不寫成講義或文章
- 不主動使用 Markdown 加粗標記；重點標記由使用者後續自行處理
- 若只是小概念釐清，答案應以短篇筆記為上限，不要過度延伸

若需要 fenced code block，預設使用 `bash`，不要使用 `text`。即使內容只是 Service FQDN、URL、環境變數名稱或一小段可貼到 shell 觀察的片段，也優先用 `bash`，讓筆記保有基本 highlight。

例外是內容本身有明確格式，例如 YAML、Markdown、JSON、TOML，才使用對應語言標記。

指令範例：

```bash
kubectl get ingress -n weamind
kubectl describe ingress -n weamind
```

## 長度原則

預設每題控制在短篇筆記等級。

可以比一般聊天回答更完整，但不要寫成報告。預設先用短答加最小補充完成；若問題本身很大，先收斂成當下最有用的觀念與判斷順序，必要時在結尾加一小段「可以延伸但先不展開」。

## Repo 依據

查叢集宣告、環境設定或部署現況時，依根目錄 `AGENTS.md` 的 `Configuration Work` 查證；資料衝突時以 `manifests/` 為準。

以下文件用來補充背景，舊計畫與進度紀錄只作歷史參考：

- `docs/WeaMind Infra核心架構.md`
- `docs/WeaMind-README.md`
- `PROGRESS.md`
- `learning/lessons/`
- `.privatedocs/12週計畫.md`
- `.privatedocs/Phase2三週計畫.md`
- `.privatedocs/六週版學習計畫.md`
- `.privatedocs/28day-progress.md`
- `.privatedocs/ai-memories.md`

不要為了 Review 問答自動啟動 lesson workflow。Review 模式下，這些文件是查證與補脈絡用，不是排課入口。

## 寫入方式

新問題一律追加在 `learning/review/notes.md` 檔案末尾。

原則上每次都以新的獨立 Note 為主，也就是新增一個新的 `##` 題目。

不要預設把新內容補進舊 Note。只有在下面情況才適合用補充方式：

- 使用者明確要求要補充到原本那一題
- 內容明顯仍屬於同一個概念，補在原題會比另開新題更清楚
- AI 先明確詢問是否要補在原題，且使用者同意

寫入前，先確認 `learning/review/notes.md` 是否存在。若不存在，AI 應依照「Notes 檔案生命週期」建立新的目前筆記檔，再追加本次問答。

如果使用者追問同一個問題，可以選擇：

- 在原本 H2 底下補一段「補充」
- 或另開一個新的 H2，標題清楚表示它是延伸問題

判斷標準是：預設仍以另開新題為主；只有在同一概念內補在原題明顯更清楚，而且已取得使用者同意時，才補在原題。如果已經換成新的判斷軸或 debug 情境，直接另開新題。

不要回頭修改原本的筆記，除非使用者明確要求更新舊筆記。

## Notes 檔案生命週期

`learning/review/notes.md` 永遠代表目前正在累積的複習筆記。

如果 AI 準備寫入時發現 `learning/review/notes.md` 不存在，應先檢查 `learning/review/` 目錄是否存在：

- 若 `learning/review/` 不存在，先建立 `learning/review/`
- 若 `learning/review/notes.md` 不存在，建立新的 `learning/review/notes.md`
- 新檔案預設初始化為：

```md
# Lesson 複習筆記

<!-- Review mode notes will be appended here. Each H2 is one user question. -->
```

已編號的舊檔案，例如 `notes-01.md`、`notes-02.md`，視為歷史卷。不要覆蓋、合併或改名這些舊檔，除非使用者明確要求。

## 公開性與敏感資訊

`learning/review/notes.md` 預設視為可公開文件。

不要寫入：

- 真實密碼、token、secret、API key
- 私有 IP 或敏感 domain 的完整值，除非 repo 內公開文件已經允許使用
- 會讓系統攻擊面過度具體化的細節

需要提到敏感設定時，使用描述性代稱，例如「保壘機內網 IP」、「K8s 對外網域」、「LINE webhook URL」。

## 完成前檢查

寫入後快速確認：

- 每個新增區塊都是 `##` 問題標題
- 新增段落沒有過長；複合對照題已拆成短段或簡短 bullet
- 新增回答沒有主動加入 Markdown 加粗標記
- 回答沒有不必要地展開成課程
- 沒有寫入敏感資訊
- 內容和 repo 事實不衝突
- 語氣像複習筆記，不像正式報告或行銷文
