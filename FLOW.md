# Jarvis 技能家族流程規格 v1（2026-12-29，Derek Plan A 拍板後定）

原則：程式做正確、模型做判斷、人做最後決定。
核心技能上限約 5 個，每個 SKILL.md 壓到約 300 tokens 以下；
檢查邏輯全部喺程式層，唔入 prompt。

## 層次與數據流

1. 入口層 Context Firewall：長文件先揀相關段落，輸出證據窗口。
2. 做嘢層 文件管家：問答／抽欄位／分類；抽唔到標 needs_review，唔估。
3. 檢查層（模組，唔佔技能位）：
   - claim-checker 宣傳講法拆解器：pitch 文字入，flags＋questions＋
     walk_away JSON 出（原型完成 2026-12-29，15/15，A/B 已驗）。
   - doc-checker 文件交付檢查（Kami 抽招）：交付檔＋來源數字入，
     漏字漏數 placeholder JSON 出（已併入產品目錄 2026-12-29，
     測試 14/14）。
   - slop-checker AI 味偵測（impeccable 抽招）：HTML 入，模板味
     JSON 出（已併入產品目錄 2026-12-29，測試 16/16）。
4. 驗收層 完成閘門 Lite：finish 前五欄程式驗收，REJECT 最多改 3 次，
   改唔好失敗歸檔；裁決全部入審計日誌。

## 介面約定

- 每個檢查模組：文字/檔案入，JSON 出，flags 逐項有
  kind/detail/ask/evidence/line + flag_count（真總數）；輸出上限
  6000 字元，超界明示 flags_truncated/flags_omitted，唔靜默丟；
  模型只准排序同解釋，唔准發明或刪走 flag，截斷要明講。
- 驗收重試：attempts.py 計連續 REJECT，3 次歸檔失敗＋審計日誌，
  永不假放行（0.3.2 入包，全包 147 測試／8 suites）。
- 邊界：程式保證結構同數字；模型判斷嚴重程度；涉及錢、健康、
  合約嘅決定永遠人手確認。
- 驗收：每個模組有陷阱樣本＋乾淨樣本測試；打包前跑聯合硬線
  （文件管家 77/77、完成閘門 20/20 假放行 0、claim-checker 15/15）。

## 未定

- claim-checker 已裝入 Jarvis 做第 5 技能（2026-12-29 Derek 批准，
  真機重測 9/9 flags 齊全）。
- doc-checker／slop-checker 已併入產品目錄（2026-12-29，測試
  14/14、16/16）；未裝入 Jarvis，係檢查層模組唔佔技能位，
  裝唔裝同點接入等 Derek 拍板。
- 家族打包形式（單一 zip 定 Pro 更新版）同上架方式，Derek 拍板。
