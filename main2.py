import concurrent.futures
import pandas as pd
import time
from tqdm import tqdm  # Thư viện tạo thanh tiến trình
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# Cấu hình URL gốc
# BASE_URL_TEMPLATE = "https://imda.moh.gov.vn/van-ban-thu-hoi?p_p_id=vanbanthuhoi_WAR_trangthietbiyteportlet&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_keyword=&_vanbanthuhoi_WAR_trangthietbiyteportlet_showHide=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiTu=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoTu=01%2F01%2F2025&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_tenDoanhNghiep=&_vanbanthuhoi_WAR_trangthietbiyteportlet_coQuanQuanLyId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_tthcId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_delta=10&_vanbanthuhoi_WAR_trangthietbiyteportlet_keywords=&_vanbanthuhoi_WAR_trangthietbiyteportlet_advancedSearch=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_andOperator=true&_vanbanthuhoi_WAR_trangthietbiyteportlet_resetCur=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_cur={}"
# BASE_URL_TEMPLATE = "https://imda.moh.gov.vn/van-ban-thu-hoi?p_p_id=vanbanthuhoi_WAR_trangthietbiyteportlet&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_keyword=&_vanbanthuhoi_WAR_trangthietbiyteportlet_showHide=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiTu=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoTu=01%2F01%2F2024&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_tenDoanhNghiep=&_vanbanthuhoi_WAR_trangthietbiyteportlet_coQuanQuanLyId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_tthcId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_delta=10&_vanbanthuhoi_WAR_trangthietbiyteportlet_keywords=&_vanbanthuhoi_WAR_trangthietbiyteportlet_advancedSearch=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_andOperator=true&_vanbanthuhoi_WAR_trangthietbiyteportlet_resetCur=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_cur={}"
BASE_URL_TEMPLATE = "https://imda.moh.gov.vn/van-ban-thu-hoi?p_p_id=vanbanthuhoi_WAR_trangthietbiyteportlet&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_keyword=&_vanbanthuhoi_WAR_trangthietbiyteportlet_showHide=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiTu=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayGuiDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoTu=01%2F01%2F2024&_vanbanthuhoi_WAR_trangthietbiyteportlet_ngayCongBoDen=&_vanbanthuhoi_WAR_trangthietbiyteportlet_tenDoanhNghiep=&_vanbanthuhoi_WAR_trangthietbiyteportlet_coQuanQuanLyId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_tthcId=0&_vanbanthuhoi_WAR_trangthietbiyteportlet_delta=75&_vanbanthuhoi_WAR_trangthietbiyteportlet_keywords=&_vanbanthuhoi_WAR_trangthietbiyteportlet_advancedSearch=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_andOperator=true&_vanbanthuhoi_WAR_trangthietbiyteportlet_resetCur=false&_vanbanthuhoi_WAR_trangthietbiyteportlet_cur={}"
def get_driver():
    """Khởi tạo driver với cấu hình tối ưu"""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  # Chạy ẩn
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-images')
    options.add_argument('--disable-javascript') # Nếu trang web cho phép chạy không JS thì bật dòng này sẽ rất nhanh
    # Chặn load ảnh để tiết kiệm băng thông
    prefs = {"profile.managed_default_content_settings.images": 2}
    options.add_experimental_option("prefs", prefs)
    return webdriver.Chrome(options=options)

def scrape_single_page(page_number):
    """Hàm xử lý cho 1 trang duy nhất (Worker)"""
    url = BASE_URL_TEMPLATE.format(page_number)
    driver = None
    page_data = []
    
    try:
        driver = get_driver()
        driver.set_page_load_timeout(20)
        driver.get(url)
        
        # Đợi bảng xuất hiện
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "oep-table"))
            )
        except TimeoutException:
            # Trang không có dữ liệu hoặc load lỗi
            return []

        tables = driver.find_elements(By.CLASS_NAME, "oep-table")
        if not tables:
            return []

        # Lấy bảng đầu tiên tìm thấy
        table = tables[0]
        rows = table.find_elements(By.TAG_NAME, "tr")
        
        for row in rows:
            cols = row.find_elements(By.TAG_NAME, "td")
            if not cols: continue # Bỏ qua header hoặc hàng rỗng
            
            # Xử lý parsing dữ liệu (giống logic cũ của bạn)
            try:
                if len(cols) >= 4:
                    stt = cols[0].text.strip()
                    ma_ho_so = cols[1].text.strip()
                    
                    # Lấy thông tin & Link
                    thong_tin = cols[2].text.strip()
                    link = ""
                    try:
                        a_tag = cols[2].find_element(By.TAG_NAME, "a")
                        link = a_tag.get_attribute('href')
                    except: pass
                    
                    # Lấy ngày thu hồi (nếu có trong text)
                    ngay_thu_hoi = ""
                    if "Ngày thu hồi:" in thong_tin:
                         parts = thong_tin.split('Ngày thu hồi:')
                         if len(parts) > 1:
                             ngay_thu_hoi = parts[1].strip()

                    ten_doanh_nghiep = cols[3].text.strip()
                    
                    if stt or ma_ho_so:
                        page_data.append({
                            'Page': page_number,
                            'STT': stt,
                            'Mã hồ sơ': ma_ho_so,
                            'Thông tin hồ sơ': thong_tin,
                            'Ngày thu hồi': ngay_thu_hoi,
                            'Tên doanh nghiệp': ten_doanh_nghiep,
                            'Link': link
                        })
            except Exception:
                continue

    except Exception as e:
        # Ghi nhận lỗi nhưng không dừng chương trình
        return [] 
    finally:
        if driver:
            driver.quit() # Quan trọng: Đóng browser sau khi xong việc
            
    return page_data

def main():
    print("🚀 Bắt đầu Scraper Đa luồng IMDA...")
    
    # Thiết lập số trang
    START_PAGE = 1
    END_PAGE = 183
    
    # Số luồng chạy song song (Tùy cấu hình máy)
    # Máy 8GB RAM -> 3-4 workers
    # Máy 16GB RAM -> 6-8 workers
    MAX_WORKERS = 12
    
    all_results = []
    
    # Tạo danh sách các trang cần cào
    pages_to_scrape = range(START_PAGE, END_PAGE + 1)
    
    print(f"📦 Tổng số trang: {len(pages_to_scrape)}")
    print(f"⚙️ Số luồng xử lý: {MAX_WORKERS}")

    # Sử dụng ThreadPoolExecutor để chạy đa luồng
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit các task vào pool
        # map sẽ trả về kết quả theo đúng thứ tự của list đầu vào
        results = list(tqdm(executor.map(scrape_single_page, pages_to_scrape), total=len(pages_to_scrape), unit="page"))
        
        # Gộp kết quả từ các luồng
        for res in results:
            if res:
                all_results.extend(res)

    # Lưu dữ liệu
    if all_results:
        df = pd.DataFrame(all_results)
        print("\n" + "="*60)
        print(f"✅ HOÀN THÀNH! Tổng cộng {len(df)} dòng dữ liệu.")
        
        # Lưu CSV
        csv_file = 'imda_data_full.csv'
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"💾 Đã lưu CSV: {csv_file}")
        
        # Lưu Excel
        try:
            excel_file = 'imda_data_full.xlsx'
            df.to_excel(excel_file, index=False)
            print(f"💾 Đã lưu Excel: {excel_file}")
        except:
            print("⚠️ Không thể lưu file Excel (thiếu openpyxl)")
            
        # Preview
        print("\nTop 5 dòng đầu:")
        print(df.head())
    else:
        print("❌ Không thu thập được dữ liệu nào.")

if __name__ == "__main__":
    main()