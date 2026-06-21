import unittest
from unittest.mock import patch, MagicMock
import json
import os
import shutil

from clawbot.scraper.base import NavFetchError
from clawbot.scraper.fmarket_adapter import FMarketAdapter

class TestFMarketAdapter(unittest.TestCase):
    def setUp(self):
        # Dùng thư mục tạm để không ghi đè vào cache thật khi chạy test
        self.test_cache_dir = "test_data_dir"
        self.adapter = FMarketAdapter(cache_dir=self.test_cache_dir)
        
    def tearDown(self):
        # Dọn dẹp thư mục test sau khi chạy xong
        if os.path.exists(self.test_cache_dir):
            shutil.rmtree(self.test_cache_dir)

    @patch('clawbot.scraper.fmarket_adapter.urllib.request.urlopen')
    def test_fetch_success(self, mock_urlopen):
        """Kiểm tra logic fetch API và mapping tên quỹ có hoạt động không."""
        
        # Giả lập (mock) response trả về từ FMarket API
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "status": 200,
            "data": {
                "rows": [
                    {
                        "shortName": "DCDE",
                        "nav": 28702.0,
                        "extra": {"lastNAVDate": 1781802000000} # 2026-06-18
                    },
                    {
                        "shortName": "SSISCA",
                        "nav": 43534.71,
                        "extra": {"lastNAVDate": 1781802000000}
                    }
                ]
            }
        }).encode('utf-8')
        
        # Context manager cho block "with urllib.request.urlopen(...) as response:"
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        # 1. Test quỹ bình thường
        result_dcde = self.adapter.fetch("DCDE")
        self.assertEqual(result_dcde.price, 28702.0)
        
        # 2. Test quỹ cần mapping tên (SSI-SCA -> SSISCA)
        result_ssi = self.adapter.fetch("SSI-SCA")
        self.assertEqual(result_ssi.price, 43534.71)
        
        # 3. Test quỹ không có trong danh sách
        with self.assertRaises(NavFetchError):
            self.adapter.fetch("UNKNOWN-FUND")
            
        # 4. Xác minh cache file đã được tạo
        self.assertTrue(os.path.exists(self.adapter._get_cache_file_path()))

    @patch('clawbot.scraper.fmarket_adapter.urllib.request.urlopen')
    def test_fetch_api_error(self, mock_urlopen):
        """Kiểm tra adapter có raise lỗi nếu API sập không."""
        
        # Giả lập FMarket server bị lỗi 500 hoặc timeout
        mock_urlopen.side_effect = Exception("Connection Timeout")
        
        with self.assertRaises(NavFetchError) as context:
            self.adapter.fetch("DCDE")
            
        self.assertIn("Lỗi kết nối FMarket API", str(context.exception))

if __name__ == '__main__':
    unittest.main()
