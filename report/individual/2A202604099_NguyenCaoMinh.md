# Báo cáo cá nhân · Day26 Release gate — NguyenCaoMinh-2A202604099

> Mọi nhận định dẫn bằng chứng của chính tôi: trace id, version/digest, metric trong report, dòng audit. Ảnh nằm trong [`submission/evidence/`](../../submission/evidence/).

## 1. Thông tin

- Họ tên: Nguyễn Cao Minh
- MSSV (trùng `student.yaml`): 2A202604099
- Email: 26ai.minhnc@vinuni.edu.vn
- Link repository: https://github.com/caominhnguyen05/K5-Track2-DAY26-NguyenCaoMinh-2A202604099-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-f8f286cb12` (bộ thường, n=20); `ds-d1c793c04f` (bộ cao điểm, B2)
- Hệ điều hành / Python: Windows 11 / Python 3.12.5 (CI: ubuntu-latest, Python 3.11)

## 2. CP1 — Trace agent ADK

| Example | Trace id | Bằng chứng |
|---|---|---|
| 1 — tool call | `5b03aacfe75b93ba604dccbd1ab3b313` | [cp1-trace-example1.png](../../submission/evidence/cp1-trace-example1.png): span `say_hello` nằm giữa 2 `call_llm`, output `{"greeting": "Hello Langfuse 👋"}` |
| 2 — tên/tag/metadata | `b5ef86adee9f8cc83abeeecfa4424dbf` | [cp1-trace-named.png](../../submission/evidence/cp1-trace-named.png): tag `google-adk`, `cookbook`, metadata `example = named-trace`; tên trace `hello-agent-request` trong [cp1-trace-list.png](../../submission/evidence/cp1-trace-list.png) |
| 3 — pipeline | `57286ed92fe10aaf73d27686d1679094` | [cp1-trace-pipeline.png](../../submission/evidence/cp1-trace-pipeline.png): span riêng `agent_run [researcher]` và `agent_run [writer]`; `call_llm` của writer 893 token, `system_instruction` chứa đúng 2 gạch đầu dòng researcher trả về (qua `{research_notes}` trong session state) |
| 4 — score | `793ea9c7db2585fec759560c73f2ed24` | [cp1-trace-score.png](../../submission/evidence/cp1-trace-score.png): score `user-feedback` = 1.00, comment "The answer was helpful.", gắn đúng trace `adk-request` |

- **Vì sao Example 2 phải dùng `run_async()`:** `propagate_attributes(...)` đặt tên trace, tag và metadata vào OpenTelemetry context của luồng hiện tại. `runner.run()` là wrapper đồng bộ, chạy agent trong một thread và event loop khác, và context không được truyền sang đó, nên các span con không nhận được thuộc tính. `run_async()` chạy ngay trong event loop đang giữ context, nên các span thừa hưởng được. Bằng chứng: trace Example 1 `5b03aacf…` chạy bằng `run()` có tên là tên span mặc định `invocation [hello_app]`, không có tag hay metadata. Trace Example 2 `b5ef86ad…` chạy bằng `run_async()` có đủ tên `hello-agent-request`, 2 tag và metadata.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a`
- **Trường nằm trong digest:** `model`, `params`, `prompt`, `tools` (`PINNED_FIELDS`), vì đây là những gì quyết định hành vi của trợ lý. Đổi một trường, chẳng hạn temperature 0.2 → 0.3, là thành một bundle khác. **Trường không nằm trong digest:** `name`, `description`, `commit_message`. Đây là mô tả cho người đọc, nên sửa câu chữ không được làm đổi định danh. Hàm `compute_digest` chuẩn hóa các trường pinned thành JSON (`sort_keys=True`, kể cả key lồng nhau, `separators` cố định), rồi băm SHA-256 và lấy 16 ký tự hex đầu. Nhờ vậy digest không phụ thuộc thứ tự key.
- **Metric baseline v1** ([eval-v1-417e8368.json](../../submission/reports/eval-v1-417e8368.json)): score **70.0%** (category 85.0%, priority 65.0%, **escalate 60.0%**), json_valid 100%, tool_error 0%, p95 1074 ms, cost/item $0.000065. Ảnh lọc Langfuse theo `version = v1-417e8368` cho ra đúng 20 trace: [cp2-langfuse-filter-v1.png](../../submission/evidence/cp2-langfuse-filter-v1.png).
- **Field yếu nhất: `escalate`** (sai 8/20). Model sai theo hai chiều:
  - *Escalate thừa* (6 ticket: T001, T006, T023, T025, T036, T056). Ví dụ **T006**, trace `f5ffe0bd19ed4e71c824d08976ebdfee`: ticket "trả hàng thành công mà 2.900.000đ chưa về tài khoản" có đáp án `escalate=false`, model trả `true` ([ảnh](../../submission/evidence/cp2-trace-escalate-T006.png)).
  - *Bỏ sót escalate* (2 ticket: T012, T030; đây là chiều nguy hiểm hơn). Ví dụ **T012**, trace `4e83879d74e2e542069aceb0d128d198`: ticket có "hỏng mạch", "cần xử lý gấp", "phản ánh lên báo chí", đáp án là P1/`escalate=true`, model trả **P3/`false`** ([ảnh](../../submission/evidence/cp2-trace-escalate-T012.png)). T030 (`0d9cae41ffd226b0d75c9bfdbd5989a0`, hàng vỡ 11.500.000đ) cũng bị bỏ sót.
  - Nguyên nhân: prompt v1 chỉ ghi "escalate là true hoặc false", không có tiêu chí khi nào cần escalate.
- **Khi sửa `v1.yaml` sau khi đăng ký:** tôi đổi `temperature` 0.2 → 0.3 rồi chạy `eval --label production`. CLI từ chối chạy và báo: digest mới `sha256:f749318531a3be89` khác `sha256:417e8368e80dc27a` trong registry, "Version là bất biến — hoàn tác thay đổi và tạo bundle mới". Tôi đã hoàn tác (`git diff` trống). Chặn như vậy là đúng. Version v1 phải luôn chỉ đúng thứ đã chạy production, thì trace gắn `v1-417e8368` mới khớp với bundle, và rollback về v1 mới khôi phục đúng hành vi cũ. Nếu cho sửa tại chỗ thì nhãn `v1` sẽ nói dối.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE** ([log](../../submission/evidence/cp3-gate-inconclusive.txt)):
  - Lệnh: `eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10-417e8368.json`, rồi `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10-417e8368.json`.
  - Kết quả: `INCONCLUSIVE` (exit 2), lý do `candidate: n=10 < min_samples=15`. Đáng chú ý là candidate có score **73.3%**, cao hơn baseline 70%, nhưng gate vẫn không cho qua.
- **Lần thử với `scratch/v1-temp.yaml`** ([log](../../submission/evidence/cp3-gate-scratch.txt)):
  - Bundle là bản sao v1, đổi temperature 0.2 → 0.7, digest `sha256:6def21dee4a79b1e`.
  - Kết quả: `FAIL` (exit 1). Check hỏng là `score_drop` = 0.0667, vượt mức cho phép 0.02 (score 70.0% → 63.3%; category 85→80%, priority 65→55%, escalate 60→55%). 4 check còn lại đạt: json_valid 1.0 ≥ 0.95; tool_error 0 ≤ 0.05; p95 ×1.008 ≤ 1.3; cost ×1.0 ≤ 2.0. Nghĩa là chỉ đổi một tham số decoding cũng làm giảm cả 3 field.
- **INCONCLUSIVE khác FAIL:** FAIL nghĩa là *đủ bằng chứng* và bản mới tệ hơn. INCONCLUSIVE nghĩa là *chưa đủ bằng chứng* để kết luận theo hướng nào. Không được coi INCONCLUSIVE là PASS: bản `n=10` của tôi trông tốt hơn baseline (73.3% so với 70%), nhưng đó chỉ là do 10 ticket đầu dễ hơn. Trên đủ 20 ticket, cùng bundle đó chỉ đạt 70%. Nếu INCONCLUSIVE được tính là PASS, ai cũng có thể "qua gate" bằng cách chạy ít mẫu, hoặc nhờ judge timeout làm giảm coverage.
- **Vì sao `score_drop` so với baseline:** policy cố ý không có ngưỡng tuyệt đối cho score. Giả sử có ngưỡng tuyệt đối 60%, bản temperature 0.7 (63.3%) sẽ lọt qua, dù nó tụt 6.7 điểm so với bản đang chạy production. So với baseline thì bắt được loại regression "tụt vài điểm nhưng vẫn trên ngưỡng". Ngưỡng tương đối cũng tự nâng lên khi production tốt hơn: sau khi v2 đạt 91.7%, bất kỳ bản nào dưới 89.7% đều bị chặn.

## 5. CP4 — Candidate và phát hành

- **Sửa gì trong [`v2.yaml`](../../release/bundles/v2.yaml)** (digest `sha256:8dfe1636ec70361a`), nhắm vào điểm yếu `escalate` tìm ra ở CP2:
  1. Thêm **luật escalate tường minh**: chỉ escalate khi ticket là P1 (hàng hỏng giá trị cao, đe dọa truyền thông, cần xử lý gấp); giao trễ, sai địa chỉ, hoàn tiền chậm thông thường thì `false`. Luật này xử lý cả 2 chiều lỗi ở CP2.
  2. Thêm **luật P1/P2/P3**: vì escalate gắn với P1, priority phải đúng thì escalate mới đúng (T012 bị gán P3).
  3. Thêm **một ví dụ** đúng loại ca bị bỏ sót (hàng vỡ giá trị cao kèm đe dọa báo chí → P1/escalate).
  4. Giữ `logix-mini` và temperature 0.2, không đổi tool.
- **Metric v1 → v2** (release `rel-0a54d89f51`):

| Metric | v1 | v2 |
|---|---|---|
| score | 70.0% | **91.7%** |
| category / priority / escalate | 85.0% / 65.0% / 60.0% | 90.0% / 95.0% / **90.0%** |
| json_valid / tool_error | 100% / 0% | 100% / 0% |
| p95 latency | 1074 ms | 1150 ms |
| cost / item | $0.000065 | $0.000093 |

- **Đánh đổi cost/latency:** prompt dài hơn làm tăng token đầu vào (trace T006: 239 → 430 token). **cost ×1.43** (giới hạn ≤ 2.0, còn dư 0.57) và **p95 ×1.07** (giới hạn ≤ 1.3). Đổi lại score tăng 21.7 điểm, và escalate tăng 30 điểm. Tôi chấp nhận cost tăng 43%, vì escalate sai nghĩa là hoặc làm phiền đội on-call, hoặc bỏ sót khủng hoảng truyền thông. Muốn tối ưu thêm thì có thể rút gọn câu chữ trong ví dụ.
- **Release** ([audit_log.jsonl](../../release/audit_log.jsonl)):
  - `rel-c412da1708`: `--judge-timeout 0.3` → **PAUSED** (INCONCLUSIVE, judge_coverage 0.55 < 0.9 ở cả baseline lẫn candidate). Production vẫn là v1. Evidence: `submission/reports/rel-c412da1708-{baseline,candidate,gate}.json`.
  - `rel-0a54d89f51`: **PROMOTED** (PASS), production → v2. Evidence: `submission/reports/rel-0a54d89f51-{baseline,candidate,gate}.json`.
- **PR có check `eval-gate` xanh:** https://github.com/caominhnguyen05/K5-Track2-DAY26-NguyenCaoMinh-2A202604099-LLMOps-AgentOps-Release-Observability/pull/1 ([ảnh](../../submission/evidence/cp4-pr-green.png), [log gate](../../submission/evidence/cp4-pr-green-log.png)). PR đã merge.
- **So trace v1 và v2 trên cùng ticket T006** ([ảnh](../../submission/evidence/cp4-trace-v1-vs-v2.png)): v1 `05b087f8d0e8d788e9578e497536264d` trả `escalate: true` (sai, field_accuracy 0.67); v2 `a7417342a64c07859ff75b8dffcd9c8f` trả `escalate: false` (đúng, field_accuracy 1.00). Còn lại một hạn chế: với T012, v2 sửa được priority thành P1 nhưng vẫn trả `escalate=false` (trace `dd7be10475c95699e1c8bc15acaebc5a`). Escalate chưa đạt 100%.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (GMT+7, ngày 12/12/2026):

| Giờ | Sự kiện | Release id |
|---|---|---|
| 23:57:51 | `make-fault` sinh `v3-hotfix.yaml` ("Tăng độ sáng tạo cho phần summary gửi khách"), mở PR #2 | — |
| 23:57:59 | CI `eval-gate` trên PR #2 **đỏ** (FAIL) | — |
| 23:59:03 | `release` v3 → **BLOCKED**, production giữ v2 | `rel-beac6dba99` |
| 00:00:44 | Sales ép lên: `--override emergency-promotion-v1` → **OVERRIDE-PROMOTED**, production → v3 | `rel-bec23993bf` |
| 00:00:49 | `eval --label production` quan sát production: score 55.0%, json_valid 85% → xác nhận regression | [report](../../submission/reports/eval-v3-hotfix-c4fcf62d.json) |
| 00:00:52 | `rollback --to-version 2` → **ROLLED-BACK**, production → v2 | `rel-543706b32f` |

- **Thay đổi trong hotfix** ([`diff`](../../submission/evidence/cp5-diff-v2-v3.txt) với v2): chỉ một trường pinned đổi là `params`, với `temperature` **0.2 → 1.3**. Prompt, tool và model giữ nguyên; commit message nói "tăng độ sáng tạo cho summary".
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  1. *Trường bị đổi:* temperature 1.3 áp dụng cho **cả output JSON**, không chỉ phần summary. Đồng nghiệp muốn summary "sáng tạo" hơn, nhưng summary chỉ là một trường trong cùng một lần gọi model, nên tăng temperature làm loạn luôn category, priority và escalate. Nó cũng làm hỏng cú pháp JSON.
  2. *Biểu hiện trong trace* (lọc Langfuse theo `version = cand-c4fcf62d`, 20 trace: [ảnh](../../submission/evidence/cp5-langfuse-filter-v3.png)):
     - **T002** `3abe71baee6181c73ca82b5b6ebee9a9` ([ảnh](../../submission/evidence/cp5-trace-hotfix-1.png)): cảnh báo "JSON không hợp lệ (finish_reason=stop)", output `"priority": P3"` thiếu dấu ngoặc kép, json_valid 0, field_accuracy 0.
     - **T030** `1945409ebe56eab3209d9c63b62e7e56` ([ảnh](../../submission/evidence/cp5-trace-hotfix-2.png)): JSON hỏng `"priority": P1"`, và category bị đổi sang `hoan_tien` cho một ticket hàng vỡ 11.500.000đ.
     - Thêm T011 `28d623e3c2628f31d2c01b25c8a67682` cũng hỏng JSON. Đây là 3/20 = 15% ticket. Các ticket JSON hợp lệ cũng sai nhiều hơn, ví dụ T025 `620c1889d5d7c2a4055c3ebaaaea18c4` (sai địa chỉ bị gán `hang_hong/P1/escalate`).
  3. *Check gate hỏng* ([rel-beac6dba99-gate.json](../../submission/reports/rel-beac6dba99-gate.json), [log CI](../../submission/evidence/cp5-ci-gate-red.txt)): `json_valid_rate` **0.85**, dưới ngưỡng 0.95; `score_drop` **0.3667**, vượt mức cho phép 0.02 (91.7% → 55.0%; category 90→60%, priority 95→55%, escalate 90→50%). Latency (×1.008) và cost (×1.0) không đổi, nên nếu chỉ nhìn hiệu năng hệ thống thì sẽ không thấy lỗi.
- **Nếu policy chỉ có ngưỡng tuyệt đối:** với lỗi *này* thì **vẫn bị bắt**, nhưng chỉ nhờ JSON hỏng: `json_valid_rate` 0.85 < `json_valid_rate_min` 0.95 là ngưỡng tuyệt đối. Phần score tụt 36.7 điểm thì ngưỡng tuyệt đối **không bắt được**, vì policy không có ngưỡng tuyệt đối cho score. Kể cả khi đặt ngưỡng tuyệt đối 50%, 55% vẫn lọt. Nói cách khác, chúng ta chỉ may vì temperature 1.3 vượt mức 1.0, nơi mock bắt đầu làm hỏng JSON. Một hotfix đổi temperature lên 0.9 sẽ làm tụt chất lượng mà vẫn ra JSON hợp lệ, và chỉ `score_drop` so với baseline mới chặn được.
- **Override:** reason "Sales yêu cầu lên hotfix summary ngay trong tối nay dù gate FAIL (json_valid 0.85, score_drop 0.367); chấp nhận rủi ro tạm thời, theo dõi production và sẵn sàng rollback", ticket **INC-2612**. Đề xuất kiểm soát override:
  - chỉ cho override có tên trong `allowed_overrides` (code đã làm vậy: tên lạ, hoặc reason/ticket rỗng, đều bị `ValueError`, không promote, không ghi audit);
  - người duyệt override phải khác tác giả bundle, và phải có on-call xác nhận;
  - override tự hết hạn: bắt buộc chạy `eval --label production` trong N phút sau override, tự động rollback nếu regression vẫn còn;
  - mỗi override phải có post-mortem, và audit là append-only.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2612`. Lệnh chạy hết **khoảng 2.9 giây** (`time`, phần lớn là khởi động Python và mirror nhãn lên Langfuse), production về v2 (`rel-543706b32f`). Rollback chỉ cần: version đích đã có trong registry (v2 bất biến, digest `8dfe1636`), lý do, và ticket. Nó nhanh hơn rollback code vì **chỉ dời nhãn `production`**: không build, không deploy, không chạy lại eval. Bundle v2 vẫn còn nguyên trong registry, và digest đảm bảo đó đúng là thứ đã chạy trước sự cố. Rollback code thì phải revert commit, chờ CI, build và deploy lại.
- **Phòng ngừa:**
  - Thêm một check theo field (tụt tối đa cho mỗi field category/priority/escalate), để một field hỏng không bị field khác che đi.
  - Giới hạn tham số decoding trong policy, ví dụ `temperature ≤ 0.5` cho output có cấu trúc.
  - Nếu thật sự muốn summary sáng tạo, tách summary ra một lần gọi model riêng thay vì tăng temperature cho cả JSON.
  - Branch protection: bắt buộc check `eval-gate` xanh trước khi merge vào `main`.
  - Hotfix ngoài giờ phải có người review thứ hai.
- **PR có check `eval-gate` đỏ:** https://github.com/caominhnguyen05/K5-Track2-DAY26-NguyenCaoMinh-2A202604099-LLMOps-AgentOps-Release-Observability/pull/2 ([ảnh](../../submission/evidence/cp5-pr-red.png)). Không merge.

## 7. Bonus

- **B1 — Canary** ([canary.py](../../src/lab/canary.py), [tests/test_my_canary.py](../../tests/test_my_canary.py), 4 test pass):
  - `test_ramp_up_never_moves_open_sessions`: gán 500 session ở 5%, rồi tăng lên 25% và 50%; mọi session đã mở đều giữ nguyên cohort.
  - `test_reassessing_each_turn_would_have_moved_sessions`: lấy các session có bucket nằm trong [5, 50) và kiểm chúng vẫn ở `stable` sau khi tăng lên 50%. Nếu `assign` bốc thăm lại mỗi lượt, các session này sẽ chuyển sang canary và test fail.
  - `test_new_sessions_follow_current_percent`: session mới đi theo tỉ lệ hiện tại.
  - `test_abort_drains_canary_and_new_sessions_go_stable`: `abort()` trả về danh sách session canary còn mở (đã sắp xếp, không gồm ticket đã đóng). Session đang mở giữ cohort để drain có kiểm soát; session mới, kể cả sau khi gọi `set_percent(50)`, đều đi stable.
  - **Vì sao hash ổn định theo session_id vẫn chưa đủ:** hash chỉ cố định *bucket*, còn quyết định `bucket < canary_percent` lại phụ thuộc vào tỉ lệ *hiện tại*. Một session có bucket 17 là stable ở 5%, nhưng thành canary khi tăng lên 25%. Nếu đánh giá lại ở mỗi lượt, ticket đó đổi bundle giữa hội thoại: prompt, luật escalate và giọng văn đổi theo, và trace của một ticket bị trộn hai version. Vì vậy phải lưu cohort ở lần gán đầu tiên (`assignments`).
- **B2 — Drift** ([drift.py](../../src/lab/drift.py), [log drift](../../submission/evidence/b2-drift.txt), [eval peak](../../submission/evidence/b2-eval-peak.txt)):
  - `psi(e, e) = 0`. Kết quả **PSI = 1.0667, mức `drift`** (> 0.2).
  - Nguồn lệch lớn nhất là `khac`, tăng từ 0% lên 10%. Bucket rỗng bị kẹp về eps = 1e-4, nên riêng hạng này đóng góp khoảng 0.1·ln(0.1/1e-4) ≈ 0.69. `hang_hong` giảm từ 25% xuống 5% đóng góp khoảng 0.32; `giao_tre` tăng từ 45% lên 57.5%.
  - **Metric production (v2, bundle không đổi):** bộ thường [eval-v2-main](../../submission/reports/eval-v2-main-8dfe1636.json) đạt 91.7%, bộ cao điểm [eval-v2-peak](../../submission/reports/eval-v2-peak-8dfe1636.json) đạt **83.3%** (category 90→80%, priority 95→85%, escalate 90→85%, json_valid 100→90%). Như vậy drift đầu vào **có** làm metric tụt 8.4 điểm dù bundle giữ nguyên digest `8dfe1636`. Một gate chỉ so bundle không thấy được loại suy giảm này.
  - **Ngưỡng cảnh báo đề xuất:** n=20 là cỡ mẫu nhỏ, và bucket rỗng có thể đẩy PSI lên rất cao, nên nếu báo động theo từng lần đo sẽ dễ báo giả. Tôi đề xuất:
    1. tính PSI trên cửa sổ trượt có tối thiểu khoảng 200 ticket, dùng làm mịn Laplace thay vì eps = 1e-4;
    2. `watch` khi 0.1 < PSI ≤ 0.2, chỉ báo `drift` khi PSI > 0.2 **liên tiếp 2 cửa sổ**;
    3. chỉ page on-call khi drift đi *kèm* metric chất lượng tụt (ví dụ score trên mẫu được chấm thấp hơn baseline quá 5 điểm). Drift mà không kèm suy giảm chất lượng thì chỉ cần mở ticket để xem lại dữ liệu eval, ví dụ bổ sung ticket `khac` vào bộ eval.

## 8. Khó khăn và cách xử lý

- **Workflow không chạy trên PR:** repo là bản fork, GitHub tắt Actions cho tới khi chủ repo bấm "I understand my workflows, go ahead and enable them" trong tab Actions. Sau khi bật, tôi đóng rồi mở lại PR #1 để kích hoạt sự kiện `pull_request`.
- **Report baseline bị ghi đè:** `eval --bundle v1.yaml --limit 10` đặt tên report theo digest (`eval-v1-417e8368.json`), trùng với file baseline của CP2. Tôi khôi phục baseline từ git (`git checkout -- submission/reports/eval-v1-417e8368.json`), rồi chạy lại với `--out eval-v1-limit10-417e8368.json`. Bài học: report cần có tên riêng theo lần chạy, không chỉ theo bundle.
- **PSI cao bất thường (1.07):** khi kiểm tra, tôi thấy nguyên nhân chủ yếu là bucket `khac` = 0% ở bộ thường bị kẹp về eps, nên đã đưa vào phần đề xuất ngưỡng ở B2.

## 9. Tự đánh giá

- **Điểm tự chấm theo `RUBRIC.md`** (ước lượng): C1 10/10 · C2 15/15 · C3 25/25 · C4 20/20 · C5 20/20 · C6 9/10 → khoảng 99/100; bonus B1 5/5, B2 5/5. Phần chấm bằng test ẩn chưa biết kết quả.
- **Điều học được nhiều nhất:** một thay đổi "nhỏ" ở tham số (temperature) có thể làm score tụt 36.7 điểm mà latency và cost gần như không đổi. Vì vậy release phải được gate bằng chất lượng *so với baseline*, có bằng chứng đủ lớn, và rollback phải là thao tác dời nhãn trên version bất biến, không phải deploy lại.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: slide Day26 (§2–§5); Langfuse Cookbook "Observability for Google ADK"; tài liệu Langfuse về `propagate_attributes` và `create_score`; README/CHECKPOINTS/RUBRIC của lab.
- Công cụ AI đã dùng: Claude Code, dùng để hoàn thành các TODO (CP1, `compute_digest`, `decide`, `decide_and_record`, `assign`/`abort`, `psi`), soạn `v2.yaml` sau khi đọc mô tả của mock LLM, chạy CLI, chụp ảnh Langfuse/GitHub và soạn nháp báo cáo này. Mọi số liệu trong báo cáo lấy từ report, trace và audit của chính lần chạy này.
