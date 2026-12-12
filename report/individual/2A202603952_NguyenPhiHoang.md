# Báo cáo cá nhân · Day26 Release gate — NguyenPhiHoang-2A202603952

> Mọi nhận định phải dẫn bằng chứng của chính bạn: trace id, version/digest, metric trong report, dòng audit. Không đưa key hay dữ liệu cá nhân thật vào báo cáo.

## 1. Thông tin

- Họ tên: Nguyễn Phi Hoàng
- MSSV (trùng `student.yaml`): 2A202603952
- Email: phih5066@gmail.com
- Link repository: https://github.com/phihoang1709/K5-Track2-DAY26-NguyenPhiHoang-2A202603952-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): ds-13caef441e (bộ thường), ds-4c9e72738b (bộ mùa cao điểm, B2)
- Hệ điều hành / Python: Windows 11 / Python 3.15.2

## 2. CP1 — Trace agent ADK

- Example 1 — span tool `say_hello`. Trace [`7d80fe8c3e88945457e7798ec7e1a9ab`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/7d80fe8c3e88945457e7798ec7e1a9ab). [Ảnh `cp1-ex1-tool-span.png`](../../submission/evidence/cp1-ex1-tool-span.png).
- Example 2 — `hello-agent-request`, tags `google-adk` và `cookbook`, metadata `example=named-trace`. Trace [`643dd33cd394d13dcf68dacdf1abc678`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/643dd33cd394d13dcf68dacdf1abc678). [Ảnh `cp1-ex2-named-trace.png`](../../submission/evidence/cp1-ex2-named-trace.png).
- Example 3 — `research-pipeline`, có span riêng cho `researcher` và `writer`. Trace [`4f4a7cee8bf6e57cc6336e00b2d46714`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/4f4a7cee8bf6e57cc6336e00b2d46714). [Ảnh `cp1-ex3-pipeline.png`](../../submission/evidence/cp1-ex3-pipeline.png).
- Example 4 — `adk-request`, score `user-feedback = 1`. Trace [`cccc79289e44ff50f7b6fe7ff6b93da7`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/cccc79289e44ff50f7b6fe7ff6b93da7). [Ảnh `cp1-ex4-score.png`](../../submission/evidence/cp1-ex4-score.png).
- Vì sao Example 2 phải dùng `run_async()`: `runner.run()` bọc coroutine vào một event loop chạy trong **thread riêng**; OpenTelemetry context là context-var gắn với thread hiện tại, nên attributes của `propagate_attributes(...)` đặt ở thread chính không theo kịp vào span được tạo trong thread đó. `runner.run_async()` chạy trực tiếp trong event loop của coroutine hiện tại — cùng thread với context manager — nên trace nhận đúng tên `hello-agent-request`, 2 tag `google-adk`, `cookbook` và metadata `example = named-trace`. (Dẫn trace: 643dd33cd394d13dcf68dacdf1abc678)

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a` (log lệnh `init`, `submission/reports/eval-v1-417e8368.json`).
- Trường nào nằm trong digest, trường nào không, vì sao: digest chỉ gồm 4 trường **quyết định hành vi** trong `PINNED_FIELDS`: `model`, `params` (temperature, max_tokens), `prompt`, `tools` (schema). Các trường mô tả (`name`, `description`, `commit_message`) bị bỏ qua: đổi chúng không đổi hành vi của trợ lý, nên hai bundle chạy giống nhau không bị coi là hai release unit khác. Ngược lại, đổi temperature 0.2 → 0.3 cho digest khác (`scratch/v1-temp.yaml` → `sha256:f749318531a3be89`).
- Metric baseline v1 (report `eval-v1-417e8368.json`): score **71.7%** (category 95.0%, priority **55.0%**, escalate 65.0%), json_valid 100.0%, tool_error 0.0%, p95 1073.6 ms, cost/item $0.000065.
- Field yếu nhất: **priority (55%)**. Hai trace minh họa (lọc theo version `v1-417e8368` trên Langfuse, mở output so với ticket):
  - T012 — trace id [`abd0c7182a82199916d083dd21b71d2b`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/abd0c7182a82199916d083dd21b71d2b): "màn hình 27 inch ... trị giá 1.200.000 đ bị ướt và hỏng mạch" nhưng trả `priority: "P3"` (gold P1 — hàng giá trị cao phải P1). [Ảnh `cp2-trace-T012-v1.png`](../../submission/evidence/cp2-trace-T012-v1.png).
  - T033 — trace id [`8c433d2187f3a3e72e2836f7b29e1e3b`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/8c433d2187f3a3e72e2836f7b29e1e3b): "điện thoại ... trị giá 4.500.000 đ bị ướt và hỏng mạch" nhưng trả `priority: "P3"` (gold P1). [Ảnh `cp2-trace-T033-v1.png`](../../submission/evidence/cp2-trace-T033-v1.png).
  - Cả 9/20 ticket đều sai priority về phía P3: prompt v1 chỉ viết "priority là P1, P2 hoặc P3" mà không có luật chọn mức nào.
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký: chạy `eval --label production` sẽ bị `SystemExit` — "File ... đã bị sửa sau khi đăng ký (digest khác). Version trong registry là bất biến". Như vậy là đúng: registry pin digest tại thời điểm đăng ký, nhãn `production` chỉ là con trỏ di động; nếu cho sửa file原地 thì rollback "về v1" sẽ chạy một thứ khác với thứ đã từng chạy — mất toàn bộ ý nghĩa của release unit.

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE: `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10` (report `scratch/eval-v1-limit10.json`) rồi `gate --baseline submission/reports/eval-v1-417e8368.json --candidate scratch/eval-v1-limit10.json` → **INCONCLUSIVE**, exit code 2, log `submission/evidence/gate-inconclusive.log`: "candidate n=10 < min_samples=15 (chưa đủ mẫu)".
- Lần thử với bundle `scratch/`: `scratch/v1-temp.yaml` = v1 đổi `temperature 0.2 → 0.3` (digest `sha256:f749318531a3be89`), eval đủ 20 mẫu rồi gate → **PASS**, exit code 0, log `submission/evidence/gate-temp-pass.log` — đủ 5 check OK (json_valid 1.0000 >= 0.95; tool_error 0.0000 <= 0.05; score_drop 0.0000 <= 0.02; p95_latency_ratio 1.0000 <= 1.3; cost_ratio 1.0000 <= 2.0). Giải thích: mock LLM deterministic theo (ticket_id, bundle), và với MSSV của tôi temperature 0.3 chưa vượt ngưỡng phạt (penalty chỉ từ >0.3), nên metric không đổi — điểm cần nhớ là **digest đã đổi** (release unit khác) dù metric giống hệt; gate chỉ nói "không có bằng chứng nào nói bundle này tệ hơn", không nói "hai bundle giống nhau".
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS: FAIL = **đủ bằng chứng** và bằng chứng cho thấy candidate tệ hơn ngưỡng (đã đủ mẫu, judge chấm đủ, có metric tin được — và metric xấu). INCONCLUSIVE = **chưa đủ bằng chứng để kết luận gì cả** (thiếu metric, n < 15, judge_coverage < 0.9). Coi INCONCLUSIVE là PASS là tự lừa mình: mọi con số trong report lúc đó chỉ đo trên vài mẫu, sai số chuẩn lớn — nên luật của gate ưu tiên INCONCLUSIVE hơn cả FAIL.
- Vì sao `score_drop` so với baseline: ngưỡng tuyệt đối cho phép "tụt vài điểm nhưng vẫn trên ngưỡng" lọt qua — đúng kịch bản slide §3. Ví dụ của chính tôi: v3-hotfix làm score rơi từ 93.3% về 0% — nếu chỉ có ngưỡng tuyệt đối "score >= 0.6" thì bản 0% chắc chắn bị bắt, nhưng một bản tụt 93.3% → 70% (vẫn trên 0.6) sẽ đi qua mặc dù là regression rõ ràng so với production hiện tại. So với baseline thì mọi sự tụt > 2 điểm đều bị chặn bất kể điểm xuất phát.

## 5. CP4 — Candidate và phát hành

- Sửa gì trong `v2.yaml`, nhắm điểm yếu nào ở CP2: nhắm **priority 55%**. Ba thay đổi trong prompt: (1) luật priority tường minh từng dòng — "P1: sự cố ảnh hưởng nhiều khách hàng hoặc đơn giá trị cao...", "P2: sự cố đơn lẻ...", "P3: câu hỏi, yêu cầu không gấp"; (2) luật escalate — "escalate: khi khách hàng đe dọa khiếu nại lên cấp trên, đề nghị hoàn tiền, hoặc priority là P1"; (3) một ví dụ mẫu. Model giữ `logix-mini`, params và tool schema giữ nguyên.
- Metric v1 → v2 (report `rel-b509597550-baseline.json` / `rel-b509597550-candidate.json`):

| Metric | v1 | v2 |
|---|---|---|
| score | 71.7% | **93.3%** |
| category / priority / escalate | 95.0% / 55.0% / 65.0% | 95.0% / **95.0%** / 90.0% |
| p95 latency | 1073.6 ms | 1126 ms |
| cost / item | $0.000065 | $0.000084 |

- Đánh đổi cost/latency so với giới hạn policy: prompt dài hơn nên cost/item tăng 29% ($0.000065 → $0.000084, ratio 1.29 <= 2.0) và p95 tăng 4.8% (ratio 1.05 <= 1.3) — cả hai thấp hơn nhiều giới hạn trong `policy.yaml`; đổi 22 điểm score thì rẻ.
- Release `paused` và `promoted`: `release --judge-timeout 0.3` → **PAUSED**, release `rel-90b1551611` (judge chỉ chấm 12/20, coverage 60% < 90% → INCONCLUSIVE); `release` (đủ timeout) → **PROMOTED**, release `rel-b509597550`, evidence `submission/reports/rel-90b1551611-*.json` và `rel-b509597550-*.json`.
- Link PR có check `eval-gate` xanh: https://github.com/phihoang1709/K5-Track2-DAY26-NguyenPhiHoang-2A202603952-LLMOps-AgentOps-Release-Observability/pull/1 (đã merge; ảnh `submission/evidence/pr-check-green-v2.png`)
- So sánh trace v1 và v2 trên cùng một ticket: T012 — v1 trace [`abd0c7182a82199916d083dd21b71d2b`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/abd0c7182a82199916d083dd21b71d2b) trả `"priority": "P3"` (sai); v2 trace [`05d012af83989059d42431bee8a7355a`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/05d012af83989059d42431bee8a7355a) trả `"priority": "P1"` (đúng — hàng 1.200.000 đ hỏng mạch). [Ảnh `cp4-trace-T012-v2.png`](../../submission/evidence/cp4-trace-T012-v2.png). [Ảnh v2 trái, v1 phải `cp4-compare-v1-v2.png`](../../submission/evidence/cp4-compare-v1-v2.png).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (giờ UTC theo audit log, 2026-12-12):
  - 07:47:22 — hotfix `v3-hotfix.yaml` (sha256:1ef8cabd520c07e5) qua gate → **FAIL/BLOCKED**, release `rel-8f8a17bbfc`.
  - 07:47:52 — Sales ép lên: override `emergency-promotion-v1`, ticket `INC-2601` → **OVERRIDE-PROMOTED**, release `rel-8323faea43`, production = v3.
  - 07:47:xx — `eval --label production` (report `eval-v3-hotfix-1ef8cabd.json`): score **0.0%**, json_valid **0.0%** → regression lộ ngay trên production.
  - 07:48:05 — **rollback** về v2, release `rel-f239b17934`, production = v2.
  - Production trỏ tới v3 trong **13 giây**, tính từ override lúc 07:47:52 UTC đến rollback lúc 07:48:05 UTC theo audit log.
- **Thay đổi trong hotfix** (`diff` v2 → v3-hotfix): duy nhất trường `params`: `{"temperature": 0.2, "max_tokens": 256}` → `{"temperature": 0.2, "max_tokens": 40}`. Commit message đồng nghiệp: "Giảm chi phí output token theo yêu cầu tài chính".
- **Nguyên nhân gốc** và chuỗi bằng chứng: max_tokens 40 làm output JSON bị cắt cụt (`finish_reason: "length"`) → `json_valid 0%` → parser trả None → cả 3 field sai hết. Bằng chứng:
  - Trace v3 của T001 — [`239831929ec67b725924c06e322fc28d`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/239831929ec67b725924c06e322fc28d): output JSON dừng giữa chuỗi `summary`, tại `"[giao_tre/P2] Tôi chờ đơn LX730226 (bình hoa t`; `finish_reason=length`. [Ảnh `cp5-trace-T001-v3.png`](../../submission/evidence/cp5-trace-T001-v3.png).
  - Trace v3 của T002 — [`21cfc3ce7da31ebbc72296715ad51655`](https://cloud.langfuse.com/project/cmxk3ebhn01dkad0khcyce7sx/traces/21cfc3ce7da31ebbc72296715ad51655): output JSON dừng giữa chuỗi `summary`, tại `"[sai_dia_chi/P2] Đơn LX887507 ghi sai số nh`; `finish_reason=length`. [Ảnh `cp5-trace-T002-v3.png`](../../submission/evidence/cp5-trace-T002-v3.png).
  - Gate hỏng đúng 2 check (`rel-8f8a17bbfc-gate.json`): `json_valid_rate 0.0000 >= 0.95` (hỏng) và `score_drop 0.9333 <= 0.02` (hỏng); 3 check còn lại đạt (tool_error 0.0, latency_ratio 0.89, cost_ratio 0.85 — chính "lợi ích" của bản hotfix).
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không? CÓ trong trường hợp này — vì ngưỡng tuyệt đối `json_valid_rate >= 0.95` bắt được 0%. Nhưng ngưỡng tuyệt đối **không bắt được** dạng lỗi tinh vi hơn: nếu đồng nghiệp chỉ hạ max_tokens vừa đủ làm JSON hỏng ở **một phần** ticket (ví dụ json_valid rơi 100% → 96%, vẫn trên ngưỡng 0.95) thì ngưỡng tuyệt đối cho qua, trong khi `score_drop so với baseline` (93.3% → thấp hơn nhiều) vẫn chặn. Số liệu của tôi: score_drop 0.9333 (ngưỡng 0.02) — chỉ check so baseline mới phản ánh đúng mức độ phá hỏng so với production đang chạy tốt.
- **Override:** reason "Sales ép lên trong tối nay trước khi kịp sửa hotfix; chấp nhận rủi ro tạm thời để đối thoả khách hàng", ticket `INC-2601`. Override nên được kiểm soát: (1) chỉ một số đường override có tên nằm sẵn trong policy (`emergency-promotion-v1`), không override "tự do"; (2) bắt buộc reason + ticket như lab đã làm — audit `rel-8323faea43` lưu đủ cả hai; (3) cần second approver (ví dụ on-call manager xác nhận ticket INC) và auto-rollback khi metric production phá ngưỡng trong N phút sau override; (4) override phải hết hạn (time-boxed) và ghi vào lịch审视 buổi sáng hôm sau.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2601` → hoàn tất trong **dưới 1 giây** (không chạy eval, không build, không deploy lại). Nhanh hơn rollback code vì chỉ **dời một con trỏ nhãn** trong `registry.json` về version đã có sẵn: bundle v2 vẫn nguyên vẹn, không cần tái tạo artifact; mọi trace mới của production lại mang version v2 ngay lượt gọi sau.
- **Phòng ngừa:** (1) thêm check bắt buộc về `finish_reason` (có "length" → FAIL ngay) — vì json_valid là triệu chứng, finish_reason là nguyên nhân; (2) PR block: quy trình sales không được phép đổi params "tinh chỉnh chi phí" mà không qua gate (chính v3-hotfix lọt qua vì không ai chạy CI trước khi nhắn 23h); (3) hotfix tối thiểu phải chạy `ci` local trước khi gửi review; (4) cảnh báo Langfuse khi json_valid của production < 90% trong 10 phút.
- Link PR có check `eval-gate` đỏ: https://github.com/phihoang1709/K5-Track2-DAY26-NguyenPhiHoang-2A202603952-LLMOps-AgentOps-Release-Observability/pull/2 (đã đóng, KHÔNG merge; ảnh `submission/evidence/pr-check-red-v3-hotfix.png`)

## 7. Bonus

- **B1 — Canary** (`src/lab/canary.py`, test riêng `tests/test_my_canary.py`):
  - 3 test tôi tự viết kiểm tra: (1) session đã gán canary giữ nguyên cohort khi giảm percent về 0 giữa chừng — fail nếu `assign` bốc thăm lại mỗi lượt; (2) session stable không bị flip sang canary khi tăng 5% → 25% → 50% — một ticket đang mở không bao giờ đổi bundle giữa chừng; (3) `abort()` trả đúng danh sách session canary (sort tăng dần) để drain, session mới về stable, session canary cũ giữ cohort tới khi `end_session`.
  - Vì sao hash ổn định theo session_id vẫn chưa đủ: hash ổn định chỉ bảo đảm **cùng một session_id** ra cùng bucket. Nhưng nếu mỗi lượt vẫn so bucket với **tỉ lệ hiện tại** thì khi tăng tỉ lệ (5% → 25%), những session có bucket nằm giữa 5 và 25 sẽ "nhảy" từ stable sang canary **giữa ticket đang mở** — cùng session_id, kết quả khác nhau giữa các lượt. Giải pháp là gán cohort **một lần** khi session mới xuất hiện và freeze lại trong `assignments`, đổi tỉ lệ chỉ ảnh hưởng session mới sinh sau đó.
- **B2 — Drift** (`src/lab/drift.py`):
  - PSI giữa phân phối category bộ thường và mùa cao điểm (log `submission/evidence/drift.log`): **PSI = 0.6557 → drift** (giao_tre 35% → 57.5%, hang_hong 30% → 5%).
  - Metric production trên dữ liệu cao điểm (`eval --label production --dataset peak`, report `eval-v2-31919ee9.json`, **bundle không đổi** — vẫn v2 sha256:31919ee9): score 93.3% → **86.7%**, category 95% → **75%**, json_valid 100% → 95%, p95 1126 → 1133 ms. Vậy drift làm metric production đổi dù bundle giữ nguyên — regression không phải lúc nào cũng do thay đổi config.
  - Ngưỡng cảnh báo đề xuất theo quy ước PSI: < 0.1 ổn định, 0.1–0.2 **watch** (tăng tần suất eval, chưa báo động), > 0.2 **drift** (đánh thức on-call và chạy eval trên dataset peak trước khi quyết định rollback/retune). Để không báo động giả: chỉ cảnh báo khi PSI > 0.2 **và** score tụt quá 2 điểm trên cùng cửa sổ — vì PSI 0.6557 của tôi cần dataset peak riêng để diễn giải, một PSI cao mà metric vẫn ổn chỉ cần ghi chú chứ không cần hành động.

## 8. Khó khăn và cách xử lý

- Lệnh `eval --bundle ... --limit 10` ghi đè lên report baseline vì report đặt tên theo digest của bundle (cùng v1 → cùng tên file). Xử lý: khôi phục report đầy đủ bằng git (`git checkout -- submission/reports/eval-v1-417e8368.json`) và copy bản n=10 sang `scratch/eval-v1-limit10.json` trước khi khôi phục — log gate vẫn khớp report.
- CP1 ban đầu gặp `401 UNAUTHENTICATED` vì `GOOGLE_API_KEY` chứa ephemeral token có tiền tố `AQ.`. Sau khi thay bằng key Google AI Studio có tiền tố `AIza`, endpoint `/v1beta/models` trả về 50 model. Lúc khoảng 15:11 GMT+7 ngày 12/12/2026, lần chạy với `gemini-3.6-flash` dừng ở Example 4 với `429 RESOURCE_EXHAUSTED` (quota Free Tier 5 yêu cầu/phút). Đổi `GEMINI_MODEL` trong `.env` sang `gemini-3.1-flash-lite` và chạy lại hoàn tất cả bốn ví dụ lúc khoảng 15:14 GMT+7. CLI in `Scored trace_id: cccc79289e44ff50f7b6fe7ff6b93da7`. Điểm `user-feedback = 1` đã được xác nhận bằng API Langfuse.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md`: C1: 10 / C2: 15 / C3: 25 / C4: 20 / C5: 20 / C6: 10 — Bonus B1: 5, B2: 5.
- Điều bạn học được nhiều nhất: một release unit phải là **bundle có digest** chứ không phải một branch git — vì sao version bất biến còn nhãn production di động mới cho phép rollback trong 1 giây; và eval gate phải trả lời "có đủ bằng chứng không" (INCONCLUSIVE) thay vì "có trên ngưỡng không", vì hai ngày tụt điểm của LogiX-VN xảy ra đúng lúc không ai biết production đang chạy bản nào.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: slide Day26 (§2 registry, §3 eval gate/promotion, §4 OTel GenAI & Langfuse, §5 drift); Langfuse Cookbook "Observability for Google ADK" (link trong docstring `src/part1_adk_tracing.py`).
- Công cụ AI đã dùng: OpenCode (agent GLM) — hỗ trợ đọc đề, cài các TODO theo docstring, chạy CLI và soạn báo cáo dựa trên số liệu/trace của chính repo này; mọi nhận định đều đối chiếu lại với report JSON và audit log có thể chạy lại được.

- Codex — xác minh Gemini và Langfuse, chạy lại CP1 và pytest, cập nhật các trace ID và ghi nhận lỗi quota.
