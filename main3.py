import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
import re
import pandas as pd
import concurrent.futures
from tqdm import tqdm
import urllib3
import time
import random

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- CẤU HÌNH ---
MAX_WORKERS = 5  # Giữ thấp để tránh lỗi 503

def create_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

def get_smart_value(soup, patterns):
    """
    Tìm giá trị linh hoạt dựa trên một danh sách các mẫu regex (patterns).
    Thử từng pattern, nếu thấy thì trả về ngay.
    """
    if isinstance(patterns, str):
        patterns = [patterns]

    for pattern in patterns:
        try:
            # Tìm node chứa text khớp pattern
            label_node = soup.find(string=re.compile(pattern, re.IGNORECASE))
            if label_node:
                parent = label_node.find_parent()
                
                # Cách 1: Tìm trong thẻ span class="text_value" (Ưu tiên cao nhất)
                value_span = parent.find("span", class_="text_value")
                if value_span:
                    return value_span.get_text(strip=True)
                
                # Cách 2: Lấy text sau dấu hai chấm (:)
                full_text = parent.get_text(separator=" ", strip=True)
                parts = re.split(r'[:]', full_text, 1)
                if len(parts) > 1:
                    clean_text = parts[1].strip()
                    # Loại bỏ dấu chấm thừa ở cuối nếu có
                    if clean_text.endswith('.'): clean_text = clean_text[:-1]
                    return clean_text
        except:
            continue
    return ""

def extract_equipment_list(soup):
    """
    Hàm đặc biệt để lấy danh sách thiết bị từ bảng (dành cho hồ sơ mua bán)
    """
    items = []
    try:
        # Tìm div chứa bảng danh sách
        main_don = soup.find("div", class_="main_don")
        if main_don:
            table = main_don.find("table")
            if table:
                rows = table.find_all("tr")
                # Bỏ qua hàng đầu tiên (Header)
                for row in rows[1:]:
                    cols = row.find_all("td")
                    # Cột thứ 2 thường là Tên thiết bị
                    if len(cols) >= 2:
                        text = cols[1].get_text(strip=True)
                        if text:
                            items.append(text)
    except:
        pass
    
    # Nếu danh sách quá dài, chỉ lấy 5 cái đầu rồi thêm dấu "..." để Excel không bị tràn
    if len(items) > 0:
        full_list = "; ".join(items)
        # Giới hạn độ dài text trả về (Excel giới hạn 32k ký tự, nhưng ta nên để ngắn gọn)
        if len(full_list) > 3000: 
            return full_list[:3000] + "... (và nhiều thiết bị khác)"
        return full_list
    return ""

def process_url(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    
    row_data = {
        "URL": url,
        "Tên cơ sở công bố": "",
        "Tên Trang thiết bị y tế": "",
        "Chủng loại": "",
        "Mục đích sử dụng": "",
        "Loại hồ sơ": "", # Thêm cột để phân biệt
        "Trạng thái": "Thất bại"
    }

    session = create_session()

    try:
        time.sleep(random.uniform(0.5, 1.0))
        response = session.get(url, headers=headers, verify=False, timeout=20)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # --- XỬ LÝ TÊN CƠ SỞ ---
            # Thử tìm "Tên cơ sở công bố" HOẶC "Tên cơ sở" HOẶC "Tên doanh nghiệp"
            row_data["Tên cơ sở công bố"] = get_smart_value(soup, [
                r"1\.\s*Tên cơ sở", 
                r"Tên cơ sở công bố", 
                r"Tên doanh nghiệp"
            ])

            # --- XỬ LÝ TÊN THIẾT BỊ ---
            # Thử cách 1: Tìm dòng text đơn lẻ (Hồ sơ sản phẩm)
            eq_name = get_smart_value(soup, [r"Tên trang thiết bị y tế", r"Tên sản phẩm"])
            
            if eq_name:
                row_data["Tên Trang thiết bị y tế"] = eq_name
                row_data["Loại hồ sơ"] = "Công bố sản phẩm"
                # Chỉ lấy chủng loại/mục đích nếu là hồ sơ sản phẩm
                row_data["Chủng loại"] = get_smart_value(soup, [r"Chủng loại", r"Model"])
                row_data["Mục đích sử dụng"] = get_smart_value(soup, [r"Mục đích sử dụng"])
            else:
                # Thử cách 2: Tìm trong bảng (Hồ sơ mua bán)
                table_eq_name = extract_equipment_list(soup)
                if table_eq_name:
                    row_data["Tên Trang thiết bị y tế"] = table_eq_name
                    row_data["Loại hồ sơ"] = "Đủ điều kiện mua bán (Danh sách)"
                    row_data["Chủng loại"] = "Nhiều loại (Xem chi tiết trong link)"
                    row_data["Mục đích sử dụng"] = "Mua bán trang thiết bị y tế"
                else:
                     row_data["Loại hồ sơ"] = "Không xác định"

            row_data["Trạng thái"] = "Thành công"
            
            # Kiểm tra lại lần cuối, nếu tên cơ sở vẫn rỗng dù status 200 -> Có thể web load thiếu
            if not row_data["Tên cơ sở công bố"]:
                 row_data["Trạng thái"] = "Thành công (Dữ liệu rỗng - Cần check lại mẫu HTML)"

        else:
            row_data["Trạng thái"] = f"Lỗi HTTP {response.status_code}"

    except Exception as e:
        row_data["Trạng thái"] = f"Lỗi: {str(e)}"
    finally:
        session.close()

    return row_data

def main(list_urls):
    results = []
    print(f"📡 Đang xử lý {len(list_urls)} URLs...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_url = {executor.submit(process_url, url): url for url in list_urls}
        for future in tqdm(concurrent.futures.as_completed(future_to_url), total=len(list_urls)):
            results.append(future.result())
            
    return pd.DataFrame(results)

# --- CHẠY THỬ VỚI LINK BẠN GỬI ---
if __name__ == "__main__":
    # Link test từ bạn
    # test_urls = [
    #     "https://imda.moh.gov.vn/xem-ho-so?p_p_id=xemhoso_WAR_oepdvcportlet_INSTANCE_kQO8yaBj8PpU&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1&_xemhoso_WAR_oepdvcportlet_INSTANCE_kQO8yaBj8PpU_redirectVanBanURL=%2Fvan-ban-thu-hoi%3Fp_p_id%3Dvanbanthuhoi_WAR_trangthietbiyteportlet%26p_p_lifecycle%3D0%26p_p_state%3Dnormal%26p_p_mode%3Dview%26p_p_col_id%3Dcolumn-1%26p_p_col_count%3D1%26_vanbanthuhoi_WAR_trangthietbiyteportlet_keyword%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_showHide%3D1%26_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiTu%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiDen%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoTu%3D01%252F01%252F2025%26_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoDen%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_tenDoanhNghiep%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_coQuanQuanLyId%3D0%26_vanbanthuhoi_WAR_trangthietbiyteportlet_tthcId%3D0%26_vanbanthuhoi_WAR_trangthietbiyteportlet_delta%3D10%26_vanbanthuhoi_WAR_trangthietbiyteportlet_keywords%3D%26_vanbanthuhoi_WAR_trangthietbiyteportlet_advancedSearch%3Dfalse%26_vanbanthuhoi_WAR_trangthietbiyteportlet_andOperator%3Dtrue%26_vanbanthuhoi_WAR_trangthietbiyteportlet_resetCur%3Dfalse%26_vanbanthuhoi_WAR_trangthietbiyteportlet_cur%3D875&_xemhoso_WAR_oepdvcportlet_INSTANCE_kQO8yaBj8PpU_mvcPath=%2Fhtml%2Fdvc%2Fportlet%2Fxemhoso%2Fview.jsp&_xemhoso_WAR_oepdvcportlet_INSTANCE_kQO8yaBj8PpU_hoSoId=111944"
    # ]
    
    # Nếu bạn muốn chạy file Excel, hãy bỏ comment dòng dưới
    try:
        df_input = pd.read_excel("imda_data_full.xlsx")
        test_urls = df_input["Link"].dropna().tolist()
    except: pass

    df = main(test_urls)
    
    print("\n--- KẾT QUẢ ---")
    pd.set_option('display.max_columns', None)
    pd.set_option('display.max_colwidth', 100)
    print(df.head())
    
    df.to_excel("ket_qua_fix_html.xlsx", index=False)