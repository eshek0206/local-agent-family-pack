---
name: context-firewall
description: 私隱優先的本地問答防火牆。文件先入 SQLite 索引，問題只取命中片段俾本地模型回答，附逐字證據並由程式驗證。適合大批文件問答，唔使把全量塞入 context。
---

# Context Firewall v3

## 呢個技能做什麼
把指定資料夾的文件切段入 SQLite FTS5 索引。回答問題時，只檢索最相關的乾淨原文窗口（無高亮標記）俾 qwen3:8b，答案必須附逐字證據，程式驗證證據真的在原文出現，不過關帶錯誤重試一次。

## 點用
經 `run_context_firewall` 工具，俾 `folder`（工作區內資料夾）同 `question`。工具會先索引該資料夾，再檢索回答，回傳 JSON：answer、evidence、evidence_verbatim、retries、secs、sent_bytes、total_bytes。

## 規則
- 只索引工作區內的資料夾；索引檔存在技能目錄，唔改原文件。
- 資料冇答案就答 null，唔好猜。
- evidence 唔係逐字原文就標記 evidence_verbatim=false，匯報時要老實講。
- 檢索唔等於判斷：片段入面可能有作廢舊值，要靠證據同上下文分辨。

## 實測（2026-12-23）
28 個檔案、54,475 bytes 語料，7 題有效：7/7 答啱、證據逐字 6/7，傳輸約全量十分之一、時間約九分之一。

## 限制
- 中文檢索靠雙字詞計分，語意搜尋（bge-m3）係之後升級路線。
- 只索引 .txt/.md/.py/.json/.csv/.log；PDF/DOCX 要先經文件管家轉文字。
