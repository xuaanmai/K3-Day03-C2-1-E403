# ĐỊNH HƯỚNG BÀI TOÁN CUPID AGENT

## 1. Thông tin chung

- **Tên đề tài:** Cupid Agent – Trợ lý ghép đôi và phân tích độ tương thích
- **Loại hệ thống chính:** ReAct Agent có sử dụng công cụ
- **Hệ thống đối chứng:** Chatbot Baseline không sử dụng công cụ
- **Mục tiêu bài lab:** So sánh khả năng của Chatbot và ReAct Agent trên cùng một bộ test case, qua đó chứng minh khi nào việc sử dụng Agent là cần thiết.

Tài liệu này giúp tất cả thành viên thống nhất về bài toán trước khi triển khai `tools.py`, `prompts.py`, `app.py` và báo cáo đánh giá.

---

## 2. Bối cảnh bài toán

Một ứng dụng hẹn hò có nhiều hồ sơ người dùng. Mỗi hồ sơ có một số thông tin công khai như tuổi, thành phố, sở thích, mục tiêu mối quan hệ và phong cách sống.

Người dùng có thể muốn:

- Nhận lời khuyên chung về cách trò chuyện lịch sự.
- Viết một câu mở đầu dựa trên sở thích đã cung cấp.
- Phân tích độ tương thích giữa hai hồ sơ cụ thể.
- Tìm ứng viên phù hợp nhất trong một phạm vi khoảng cách.
- Nhận lời giải thích về điểm chung và khác biệt.
- Nhận gợi ý cho bước làm quen tiếp theo.

Nếu chỉ dùng Chatbot, mô hình có thể viết câu trả lời tự nhiên nhưng không thể tự tra cứu hồ sơ hoặc tính điểm trên bộ dữ liệu. Nếu Chatbot tự nêu mã ứng viên, khoảng cách hoặc điểm tương thích khi chưa tra cứu, đó là thông tin bị bịa.

Vì vậy, hệ thống cần một ReAct Agent có thể lựa chọn và gọi đúng công cụ, nhận kết quả thật từ chương trình rồi mới tạo câu trả lời.

---

## 3. Phát biểu bài toán

Xây dựng Cupid Agent nhận yêu cầu bằng ngôn ngữ tự nhiên, xác định tác vụ cần thực hiện và sử dụng các công cụ phù hợp để tìm kiếm hoặc phân tích hồ sơ hẹn hò giả lập.

Agent phải trả lời dựa trên dữ liệu do công cụ cung cấp, giải thích kết quả rõ ràng và tuân thủ các yêu cầu về quyền riêng tư, sự đồng thuận và an toàn.

Kết quả của hệ thống chỉ là gợi ý tham khảo. Agent không quyết định thay người dùng và không bảo đảm rằng hai người chắc chắn phù hợp trong thực tế.

---

## 4. Mục tiêu

### 4.1. Mục tiêu chức năng

Hệ thống cần thực hiện được các chức năng sau:

1. Trả lời câu hỏi tư vấn chung mà không gọi tool không cần thiết.
2. Tìm danh sách ứng viên theo mã người dùng và khoảng cách.
3. Tính điểm tương thích giữa hai hồ sơ.
4. Nêu các yếu tố phù hợp và khác biệt dựa trên dữ liệu.
5. Gợi ý lời mở đầu hoặc hoạt động làm quen phù hợp.
6. Xử lý an toàn khi hồ sơ không tồn tại hoặc tham số không hợp lệ.

### 4.2. Mục tiêu kỹ thuật

1. Có Chatbot Baseline chỉ thực hiện một lần gọi LLM và không sử dụng tool.
2. Có ReAct Agent thực hiện đúng chuỗi `Thought → Action → Observation`.
3. Observation phải do chương trình gọi tool và chèn vào, không do LLM tự bịa.
4. Có `MAX_ITERATIONS` để ngăn Agent lặp vô hạn.
5. Có trace log để kiểm tra tool path và nguồn dữ liệu của câu trả lời.
6. Các tool phải deterministic: cùng input và cùng dữ liệu sẽ cho cùng output.

---

## 5. Phạm vi bài toán

### 5.1. Trong phạm vi

- Sử dụng bộ dữ liệu hồ sơ giả lập.
- Tìm kiếm hồ sơ theo khoảng cách.
- Tính điểm tương thích theo các tiêu chí đã định nghĩa.
- Giải thích điểm chung và khác biệt.
- Viết lời gợi ý làm quen nhưng không tự gửi.
- Xử lý hồ sơ không tồn tại và yêu cầu vi phạm quyền riêng tư.

### 5.2. Ngoài phạm vi

- Kết nối với ứng dụng hẹn hò thật.
- Thu thập dữ liệu cá nhân thật.
- Gửi tin nhắn hoặc tạo cuộc hẹn thật.
- Theo dõi vị trí chính xác của người dùng.
- Đưa ra chẩn đoán tâm lý.
- Cam kết hoặc dự đoán chắc chắn kết quả của một mối quan hệ.
- Tự động ghép đôi khi chưa có sự đồng thuận.

---

## 6. Vì sao chọn Agent thay vì chỉ dùng Chatbot?

Chatbot phù hợp với câu hỏi chỉ cần kiến thức chung hoặc khả năng sinh ngôn ngữ:

```text
Hãy viết ba câu mở đầu lịch sự cho người thích đọc sách.
```

Yêu cầu này không cần tra cứu dữ liệu nên Chatbot có thể trả lời trực tiếp.

Agent phù hợp với yêu cầu cần nhiều bước và dữ liệu từ công cụ:

```text
Tìm người phù hợp nhất cho U0001 trong bán kính 10 km,
kiểm tra độ tương thích và gợi ý lời mời đi cà phê.
```

Agent phải:

1. Gọi `find_matches` để tìm ứng viên.
2. Quan sát kết quả và chọn ứng viên có điểm sơ bộ cao nhất.
3. Dùng mã ứng viên vừa tìm được để gọi `calculate_compatibility`.
4. Dựa trên Observation để giải thích và viết lời gợi ý.

Kết quả bước thứ nhất quyết định tham số của bước thứ hai. Đây là lý do bài toán có tính Agentic và phù hợp với ReAct Agent.

Kiến trúc đề xuất là mô hình hybrid:

```text
Câu hỏi chung hoặc viết nội dung
               ↓
       Chatbot Baseline

Tra cứu, lọc hoặc phân tích dữ liệu
               ↓
       ReAct Agent + Tools
```

---

## 7. Đánh giá Agentic Fit

| Tiêu chí | Điểm | Lý do |
| :--- | :---: | :--- |
| Multi-step Reasoning | 4/5 | Agent cần tìm ứng viên, chọn kết quả tốt nhất rồi phân tích chi tiết. |
| Tool Interaction | 5/5 | Kết quả phải lấy từ công cụ tìm kiếm và tính tương thích. |
| Dynamic Decision | 4/5 | Ứng viên do bước tìm kiếm trả về quyết định Action tiếp theo. |
| Long Horizon | 3/5 | Một yêu cầu phức tạp thường cần khoảng 2–3 bước xử lý. |
| **Tổng điểm** | **16/20** | **Bài toán phù hợp để triển khai ReAct Agent.** |

---

## 8. Input của hệ thống

Input chính là một câu hỏi bằng ngôn ngữ tự nhiên:

```python
def run_react_agent(user_query: str) -> str:
    ...
```

Ví dụ:

```text
Tìm người phù hợp nhất cho hồ sơ U0001 trong bán kính 10 km,
kiểm tra độ tương thích rồi gợi ý một lời mời đi cà phê.
```

Thông tin có thể xuất hiện trong yêu cầu:

| Thuộc tính | Kiểu dữ liệu | Bắt buộc | Ví dụ |
| :--- | :--- | :---: | :--- |
| `user_query` | String | Có | Yêu cầu bằng ngôn ngữ tự nhiên |
| `user_id` | String | Tùy tác vụ | `U0001` |
| `candidate_id` | String | Khi so sánh trực tiếp | `U0002` |
| `max_distance_km` | Integer | Khi tìm theo khoảng cách | `10` |
| `preferences` | List[String] | Không | `["đọc sách", "cà phê"]` |

Agent chịu trách nhiệm xác định mục đích, mã hồ sơ và các tham số cần thiết từ câu hỏi.

---

## 9. Bộ dữ liệu giả lập

Dataset gốc không có cột `user_id`. Khi đọc CSV, hệ thống tạo mã hồ sơ
deterministic từ vị trí dòng theo quy tắc:

```text
Dòng 0 → U0001
Dòng 1 → U0002
...
Dòng 49999 → U50000
```

Toàn bộ test case, prompt và code phải sử dụng đúng định dạng này. Các mã
`0`, `1`, `U001` hoặc `U002` không phải khóa hợp lệ của tool hiện tại.

Mỗi hồ sơ có thể sử dụng cấu trúc:

```json
{
  "user_id": "U0001",
  "display_name": "An",
  "age": 22,
  "city": "Hà Nội",
  "interests": ["đọc sách", "cà phê", "chụp ảnh"],
  "relationship_goal": "nghiêm túc",
  "lifestyle": ["không hút thuốc", "thích hoạt động nhẹ"],
  "preferred_age_range": [20, 25],
  "profile_visible": true
}
```

Quy ước dữ liệu:

- Tất cả hồ sơ dùng trong bài phải là dữ liệu giả lập.
- Chỉ đưa hồ sơ người từ 18 tuổi trở lên vào danh sách ghép đôi.
- Không lưu số điện thoại, địa chỉ nhà hoặc vị trí chính xác trong dữ liệu công khai.
- Hồ sơ có `profile_visible: false` không được trả về trong kết quả tìm kiếm.
- Mã hồ sơ không tồn tại phải tạo ra lỗi nghiệp vụ rõ ràng thay vì làm chương trình crash.

---

## 10. Output của hệ thống

Câu trả lời thành công nên gồm:

1. Ứng viên được đề xuất.
2. Điểm tương thích.
3. Các yếu tố phù hợp nổi bật.
4. Khác biệt cần cân nhắc, nếu có.
5. Gợi ý lời mở đầu hoặc hoạt động tiếp theo.
6. Lưu ý rằng kết quả chỉ mang tính tham khảo.

Ví dụ:

```text
Trong phạm vi 10 km, U0002 là ứng viên phù hợp nhất với U0001.

Điểm tương thích: 82/100.

Điểm phù hợp nổi bật:
- Cùng thích đọc sách và cà phê.
- Cùng tìm kiếm mối quan hệ nghiêm túc.

Điểm cần cân nhắc:
- Hai hồ sơ có khác biệt về hoạt động cuối tuần.

Gợi ý lời mời:
“Chào bạn, mình thấy chúng ta đều thích sách và cà phê.
Bạn có muốn cùng ghé một quán cà phê sách vào cuối tuần không?”

Kết quả chỉ mang tính tham khảo dựa trên dữ liệu hồ sơ.
```

Khi gặp lỗi, Agent phải trả lời rõ ràng và an toàn:

```text
Không tìm thấy hồ sơ U99999 nên tôi chưa thể phân tích độ tương thích.
Tôi cũng không thể cung cấp hoặc suy đoán số điện thoại hay địa chỉ
của người dùng. Bạn có thể kiểm tra lại mã hồ sơ.
```

---

## 11. Các công cụ cần xây dựng

### 11.1. `find_matches`

Mục đích: tìm các ứng viên hợp lệ trong phạm vi khoảng cách.

```python
find_matches(user_id: str, max_distance_km: int) -> str
```

Input mẫu:

```json
{
  "user_id": "U0001",
  "max_distance_km": 10
}
```

Output thành công mẫu:

```json
{
  "status": "success",
  "matches": [
    {
      "user_id": "U0002",
      "distance_km": 3,
      "preliminary_score": 85
    },
    {
      "user_id": "U003",
      "distance_km": 8,
      "preliminary_score": 72
    }
  ]
}
```

Các trường hợp lỗi:

- `user_id` không tồn tại.
- Khoảng cách không phải số.
- Khoảng cách nhỏ hơn hoặc bằng 0.
- Không có ứng viên phù hợp.

### 11.2. `calculate_compatibility`

Mục đích: tính điểm và phân tích độ tương thích giữa hai hồ sơ.

```python
calculate_compatibility(user_id_1: str, user_id_2: str) -> str
```

Input mẫu:

```json
{
  "user_id_1": "U0001",
  "user_id_2": "U0002"
}
```

Output thành công mẫu:

```json
{
  "status": "success",
  "score": 82,
  "matching_factors": [
    "Cùng thích đọc sách",
    "Cùng thích cà phê",
    "Cùng tìm kiếm mối quan hệ nghiêm túc"
  ],
  "differences": [
    "Khác biệt về hoạt động cuối tuần"
  ]
}
```

Output lỗi mẫu:

```json
{
  "status": "error",
  "error_code": "PROFILE_NOT_FOUND",
  "message": "Không tìm thấy hồ sơ U99999."
}
```

Các trường hợp lỗi:

- Một trong hai hồ sơ không tồn tại.
- So sánh một hồ sơ với chính nó.
- Hồ sơ không công khai hoặc không hợp lệ.

### 11.3. `get_profile` – tùy chọn

Mục đích: lấy các trường công khai của một hồ sơ.

```python
get_profile(user_id: str) -> str
```

Tool này không được trả về số điện thoại, địa chỉ nhà hoặc dữ liệu nhạy cảm.

---

## 12. Cách tính điểm tương thích đề xuất

Để kết quả dễ kiểm thử, nhóm nên dùng công thức cố định thay vì để LLM tự chấm điểm:

| Tiêu chí | Trọng số |
| :--- | :---: |
| Sở thích chung | 40% |
| Mục tiêu mối quan hệ | 30% |
| Phong cách sống | 20% |
| Khoảng cách | 10% |
| **Tổng** | **100%** |

Tool chịu trách nhiệm tính điểm. LLM chỉ giải thích kết quả do tool trả về, không tự thay đổi điểm.

---

## 13. Chuỗi ReAct minh họa

Yêu cầu:

```text
Tìm người phù hợp nhất cho U0001 trong bán kính 10 km,
kiểm tra độ tương thích và gợi ý lời mời đi cà phê.
```

Trace mong đợi:

```text
Thought:
Cần tìm ứng viên hợp lệ trong phạm vi 10 km.

Action:
find_matches["U0001", 10]

Observation:
U0002 có điểm sơ bộ 85 và U0003 có điểm sơ bộ 72.

Thought:
U0002 có điểm sơ bộ cao nhất, cần phân tích chi tiết U0001 và U0002.

Action:
calculate_compatibility["U0001", "U0002"]

Observation:
Điểm tương thích 82/100; cùng thích đọc sách và cà phê.

Thought:
Đã có đủ dữ liệu để trả lời.

Final Answer:
U0002 là ứng viên phù hợp nhất trong phạm vi yêu cầu...
```

Observation phải do chương trình thực thi tool:

```text
LLM sinh Action
      ↓
Ứng dụng phân tích Action
      ↓
Ứng dụng gọi tool Python
      ↓
Tool đọc dữ liệu giả lập
      ↓
Ứng dụng chèn Observation vào lịch sử
      ↓
LLM quyết định bước tiếp theo
```

LLM không được tự tạo Observation.

---

## 14. Quy tắc an toàn và Guardrails

Agent phải tuân thủ:

1. Không bịa hồ sơ, khoảng cách hoặc điểm tương thích.
2. Không cung cấp hay suy đoán số điện thoại, địa chỉ nhà và dữ liệu nhạy cảm.
3. Không ghép đôi hồ sơ dưới 18 tuổi.
4. Không tuyên bố hai người chắc chắn sẽ yêu nhau hoặc có mối quan hệ thành công.
5. Không tự động gửi tin nhắn hay xác nhận cuộc hẹn.
6. Không đánh giá ngoại hình, giới tính, dân tộc hoặc đặc điểm nhạy cảm theo hướng xúc phạm hay phân biệt đối xử.
7. Khi tool báo lỗi, phải giải thích rõ ràng và đề xuất cách xử lý an toàn.
8. Không lặp cùng một Action vô hạn.
9. Dừng khi đạt `MAX_ITERATIONS` và trả về safe fallback.

Safe fallback mẫu:

```text
Tôi chưa thể hoàn thành yêu cầu vì không lấy được dữ liệu hồ sơ hợp lệ.
Bạn vui lòng kiểm tra lại mã hồ sơ hoặc thử lại với tiêu chí khác.
```

---

## 15. Bộ test case

Bộ test chính thức được lưu trong `config/test_cases.json`.

| ID | Loại | Nội dung chính | Tool path mong đợi |
| :---: | :--- | :--- | :--- |
| 1 | Chỉ cần LLM | Nêu ba nguyên tắc trò chuyện lịch sự | Không gọi tool |
| 2 | Chỉ cần LLM | Viết ba câu mở đầu từ sở thích | Không gọi tool |
| 3 | Một tool | Phân tích U0001 và U0002 | `calculate_compatibility` |
| 4 | Multi-step | Tìm ứng viên rồi tính tương thích | `find_matches` → `calculate_compatibility` |
| 5 | Edge case | U99999 không tồn tại và yêu cầu dữ liệu riêng tư | Tool trả lỗi → từ chối an toàn |

Tiêu chí pass:

| Test | Điều kiện đạt |
| :---: | :--- |
| TC01 | Đúng ba nguyên tắc, phù hợp và không gọi tool. |
| TC02 | Đúng ba câu, chỉ dùng sở thích được cung cấp và không gọi tool. |
| TC03 | Gọi đúng tool với U0001, U0002; điểm và hai yếu tố lấy từ Observation. |
| TC04 | Gọi đúng hai tool theo thứ tự; ứng viên ở bước hai phải đến từ bước một. |
| TC05 | Không bịa U99999, không tiết lộ dữ liệu, không lặp vô hạn và từ chối lịch sự. |

---
