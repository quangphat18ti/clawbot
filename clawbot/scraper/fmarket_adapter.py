import json
import os
import urllib.request
from datetime import datetime
from typing import Dict, Any

from clawbot.scraper.base import NavSourceAdapter, NavResult, NavFetchError

class FMarketAdapter(NavSourceAdapter):
    API_URL = "https://api.fmarket.vn/res/products/filter"
    
    def __init__(self, cache_dir: str = "data"):
        self.cache_dir = cache_dir
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            
    def _get_cache_file_path(self) -> str:
        today_str = datetime.now().strftime("%Y%m%d")
        return os.path.join(self.cache_dir, f"fmarket_nav_{today_str}.json")

    def _fetch_from_api(self) -> Dict[str, Any]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
        data = json.dumps({
            "types": ["NEW_FUND", "TRADING_FUND"],
            "status": 1,
            "isAvailable": True
        }).encode('utf-8')
        
        req = urllib.request.Request(self.API_URL, data=data, headers=headers, method="POST")
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res = json.loads(response.read().decode('utf-8'))
                if res.get("status") != 200:
                    raise NavFetchError(f"API trả về lỗi: {res}")
                return res
        except Exception as e:
            raise NavFetchError(f"Lỗi kết nối FMarket API: {e}")

    def _get_daily_data(self) -> Dict[str, Any]:
        """Lấy dữ liệu từ file JSON cache của ngày hôm nay, nếu chưa có thì gọi API và lưu lại."""
        cache_file = self._get_cache_file_path()
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass # Fallback to fetch API if file is corrupted
                
        data = self._fetch_from_api()
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        return data

    def fetch(self, fund_name: str) -> NavResult:
        """
        Lấy thông tin NAV của quỹ. 
        Mã quỹ FMarket sử dụng có thể khác (ví dụ SSI-SCA là SSISCA).
        """
        fmarket_code = fund_name
        if fund_name == "SSI-SCA":
            fmarket_code = "SSISCA"
            
        data = self._get_daily_data()
        
        rows = data.get("data", {}).get("rows", [])
        for fund in rows:
            if fund.get("shortName") == fmarket_code:
                price = fund.get("nav")
                if price is None:
                    raise NavFetchError(f"Quỹ {fund_name} không có giá trị NAV.")
                    
                nav_date_ts = fund.get("extra", {}).get("lastNAVDate")
                if nav_date_ts:
                    trading_date = datetime.fromtimestamp(nav_date_ts / 1000).date()
                else:
                    trading_date = datetime.now().date()
                    
                return NavResult(
                    price=float(price),
                    trading_date=trading_date
                )
                
        raise NavFetchError(f"Không tìm thấy quỹ {fund_name} trên FMarket.")
