# Kết quả xác minh nguồn dữ liệu (Giai đoạn 0)

Quá trình spike đã xác minh khả năng lấy dữ liệu NAV cho các sản phẩm trong danh mục hiện tại. Dưới đây là phân loại nguồn dữ liệu theo các nhãn `nav_source_type` đã được định nghĩa trong tài liệu LLD (`API`, `SCRAPE_HTML`, `MANUAL`).

| Sản phẩm          | `nav_source_type` | Endpoint sử dụng                                  | Ghi chú / Chi tiết                                                                            |
| :---------------- | :---------------- | :------------------------------------------------ | :-------------------------------------------------------------------------------------------- |
| **DCDE**          | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **VCBF-BCF**      | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **SSI-SCA**       | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket (Mã trên hệ thống FMarket: `SSISCA`)                  |
| **DCDS**          | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **VCBF-MGF**      | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **VESAF**         | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **VCBF-TBF**      | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **VNDBF**         | `API`             | `POST https://api.fmarket.vn/res/products/filter` | Lấy trực tiếp từ public API của FMarket                                                       |
| **Tiền gửi Topi** | `MANUAL`          | N/A (Không có API)                                | Tiền gửi có lãi suất cố định/đã biết trước. Giá trị sẽ được tính theo công thức tính lãi suất |

```bash
curl -X POST "https://api.fmarket.vn/res/products/filter" \
     -H "Content-Type: application/json" \
     -H "User-Agent: Mozilla/5.0" \
     -d '{"types": ["NEW_FUND", "TRADING_FUND"], "status": 1, "isAvailable": true}'
```

## Kết luận thiết kế Adapter

- **FMarket API Adapter:** Rất may mắn là toàn bộ các quỹ mở trong danh mục hiện tại đều có mặt trên FMarket. Do đó, chúng ta có thể tập trung phát triển một `FMarketAdapter` duy nhất gọi trực tiếp vào REST API của họ. Việc này mang lại độ ổn định cao hơn rất nhiều so với cào HTML.
- **Manual Adapter:** Dành riêng cho Tiền gửi Topi. Sẽ sử dụng công thức tính giá trị gia tăng theo thời gian dựa trên các giao dịch nạp/rút trong `contribution_history`.
- Không có sản phẩm nào bắt buộc phải dùng `SCRAPE_HTML` ở thời điểm hiện tại.
