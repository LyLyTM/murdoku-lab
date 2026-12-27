# murdoku-lab

Mô phỏng exact (số hữu tỉ `Fraction`, thư viện chuẩn thuần) **độ trung thực
của transcription trong câu đố logic sơ đồ mặt bằng: chép sai gợi ý phòng
phần lớn tự lộ vì bảng chép thành vô nghiệm, nhưng phần nhỏ còn lại là sai
âm thầm — nghiệm duy nhất, sai người, và cổng kiểm tra duy nhất không thấy
được** — lấy cảm hứng từ paper *MurdokuBench: Interactive Multimodal
Reasoning with Verifiable Solutions* (Kefei Yan, Ziyi Yang, Hanlong Liu,
arXiv:2612.41301, nộp 24/12/2026, https://arxiv.org/abs/2612.41301).

> **Phạm vi trung thực:** lab này chỉ đọc abstract của paper. Nó **không**
> tái lập 1.000 puzzle + 60 puzzle văn bản lớn, ba mô hình, hay các số
> 98,1–98,7% (văn bản) / 47,3–71,0% (ảnh) / +33–59 điểm (mô tả chính xác) /
> +3,75, −2,50 điểm (transcription của chính model) / kiểm toán +18, −12 và
> +9, −13 của tác giả. Lab tự hình thức hoá câu hỏi ở quy mô liệt kê toàn
> bộ được và hiệu chuẩn hai tham số giao diện theo trung điểm abstract:
> solver văn bản τ = 197/200, solver ảnh σ = 3/5.

## Mô hình

- Bàn n×n chia thành n phòng (mỗi phòng n ô). n người đặt mỗi người một
  hàng một cột (hoán vị). Gợi ý = phòng của từng người. Puzzle **hợp lệ**
  khi gợi ý cho nghiệm duy nhất. Họ chính: n = 4, 160 phân hoạch xác định
  theo seed, 2.814 puzzle hợp lệ; đối chiếu n = 3 (census toàn bộ 1.680
  phân hoạch, 7.956 puzzle) và n = 5 (60 phân hoạch, 5.082 puzzle).
- Lỗi chép đơn liệt kê toàn bộ: đọc sai phòng một người (`misread`), đổi
  gợi ý hai người (`swap_clues`), bỏ một gợi ý (`drop`), dịch một ô sang
  phòng kề trong sơ đồ chép (`wall`), đổi nhãn hai phòng trong gợi ý
  (`label_swap`).
- Mỗi (puzzle, lỗi) phân loại theo bảng đã chép: `preserved` (nghiệm duy
  nhất vẫn đúng), `silent_wrong` (nghiệm duy nhất nhưng sai người),
  `ambiguous_in`/`ambiguous_out` (nhiều nghiệm, có/không chứa đáp án),
  `unsat` (vô nghiệm — phát hiện được, quay về giải từ ảnh).
- Solver: bảng chép đúng nghiệm duy nhất giải được với xác suất τ; bảng
  mơ hồ chọn đều trong các nghiệm rồi nhân τ; bảng vô nghiệm quay về σ.
  Mọi kỳ vọng đều exact.

## Phát hiện chính (exact)

- **Loại lỗi quyết định mọi thứ:** `misread` không bao giờ bảo toàn nghiệm
  (gợi ý sai mâu thuẫn đáp án theo cấu trúc): 81,78% vô nghiệm tự lộ,
  15,34% sai âm thầm, 2,88% mơ hồ mất đáp án. `drop` và `wall` ngược lại
  hiền: bảo toàn 59,37% / 68,90%, sai âm thầm 0% (`drop` không thể loại
  đáp án; `wall` trong họ này cũng không tạo nghiệm duy nhất sai). Gộp mọi
  loại: bảo toàn 41,24%, sai âm thầm 4,93%, vô nghiệm 46,92%.
- **Kiểm toán bảo toàn nghiệm tách dấu đúng cơ chế abstract:** khi một lỗi
  đã xảy ra, nhóm bảo toàn giải 0,9850 (+0,3850 so với ảnh), nhóm không
  bảo toàn chỉ 0,5247 (−0,0753 so với ảnh). Transcription của chính model
  là con dao hai lưỡi vì nó trộn hai nhóm này theo tỉ lệ lỗi của model.
- **Hoà vốn phụ thuộc cơ cấu lỗi, không chỉ tỉ lệ lỗi:** nếu lỗi toàn
  `misread`, transcription chỉ thắng ảnh khi xác suất có lỗi ε < 0,7789
  (`swap_clues` 0,8757, `label_swap` 0,8749); nếu lỗi là `drop`/`wall`
  hoặc trộn đều năm loại thì **không bao giờ hại** — ngay cả ε = 1 vẫn
  giải 0,7145 > σ = 0,6000, vì lỗi tự lộ được quay về ảnh còn lỗi hiền
  giữ nguyên đáp án.
- **Cổng duy nhất + chép lại cứu phần tự lộ, mù phần âm thầm:** ε = 1/2,
  không cổng 0,8498; cổng nghiệm-duy-nhất (từ chối bảng mơ hồ/vô nghiệm,
  quay về ảnh) 0,8571; chép lại 1/2/4 lần: 0,9263 / 0,9449 / 0,9513 —
  bão hoà dưới τ vì `silent_wrong` qua cổng mọi lần. Bỏ phiếu đa số k
  bản chép độc lập mạnh hơn: k = 3/5/9 cho 0,9427 / 0,9735 / 0,9842,
  gần τ = 0,9850 (giả định các đáp án sai dồn một khối — cận trên của hại).
- **Puzzle đã chứa dư thừa sẵn:** mọi puzzle hợp lệ đều bỏ được ít nhất 1
  gợi ý mà nghiệm vẫn duy nhất; 44,35% bỏ được 2, 34,47% bỏ được 3,
  8,07% bỏ được cả 4. Thêm một gợi ý dư thừa chủ động (chẵn lẻ cột của
  người 0) cắt sai âm thầm khi `misread` 15,34% → 11,17%, đẩy phần còn
  lại sang vô nghiệm tự lộ 81,78% → 87,64%.
- **Hai lỗi đọc sai ít hại hơn một lỗi:** hai `misread` đồng thời sai âm
  thầm 10,80% (một lỗi: 15,34%) và vô nghiệm 87,53% (81,78%) — lỗi chồng
  nhau dễ mâu thuẫn nhau nên dễ bị cổng bắt hơn. Kỳ vọng giải bảng lỗi
  0,5252 > 0,4907.
- **Đúng người chưa chắc đúng thủ phạm, và ngược lại:** dưới `misread`,
  8,52% ca bảng chép cho nghiệm duy nhất sai người nhưng thủ phạm (người
  duy nhất trong phòng nạn nhân) vẫn đúng, 7,72% sai cả hai — chấm điểm
  thủ phạm riêng cứu được hơn nửa số ca sai âm thầm.
- **Bàn lớn hơn, lỗi hiền hơn:** tỉ lệ bảo toàn tăng theo n (0,3590 ở
  n = 3 census toàn bộ → 0,4124 n = 4 → 0,4571 n = 5), sai âm thầm giảm
  0,0677 → 0,0493 → 0,0404: gợi ý nhiều hơn thì một lỗi đơn càng dễ bị
  các gợi ý còn lại mâu thuẫn.

## Chạy

```bash
python3 -m unittest discover -s tests   # 17 test
python3 -m benchmarks.run               # 11 bảng, ~50 giây
```

## English summary

Exact rational simulation of transcription fidelity for floor-plan logic
puzzles (inspired by MurdokuBench, arXiv:2612.41301, abstract only). On a
4x4 board with room clues and a unique solution, every single transcription
error is enumerated and classified as preserved / silently wrong / ambiguous
/ unsatisfiable. Clue-corrupting errors mostly expose themselves as
unsatisfiable (81.8% for a misread clue) but 15.3% yield a unique wrong
answer that no uniqueness check can catch; benign errors (dropped clue,
shifted wall) never hurt. The preserved/not-preserved audit split reproduces
the sign pattern reported in the abstract (+0.385 / −0.075 vs screenshot),
break-even error rates depend on error composition rather than rate alone,
a uniqueness gate with re-transcription saturates below the text rate while
majority voting over transcriptions nearly reaches it, and two compounding
misreads are less harmful than one because they contradict each other.
