from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import pandas as pd
import time

def scrape_imda_moh(url, max_pages=None):
    """
    Scrape dữ liệu từ trang imda.moh.gov.vn
    """
    # Khởi tạo Chrome driver với các tùy chọn tối ưu
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  # Chạy ẩn - NHANH HƠN
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-images')  # Không load ảnh - NHANH HƠN
    options.add_argument('--disable-javascript')  # Tắt JS không cần thiết
    options.add_experimental_option("prefs", {
        "profile.managed_default_content_settings.images": 2,  # Chặn ảnh
        "profile.default_content_setting_values.notifications": 2,  # Chặn thông báo
    })
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)  # Timeout nếu load quá lâu
    
    all_data = []
    current_page = 1
    
    try:
        print(f"🌐 Đang truy cập: {url}\n")
        driver.get(url)
        
        # Đợi trang load - GIẢM THỜI GIAN
        print("⏳ Đang đợi trang load...")
        time.sleep(2)
        
        # Debug: In ra HTML để kiểm tra
        print("🔍 Đang kiểm tra cấu trúc trang...")
        
        while True:
            print(f"\n{'='*60}")
            print(f"📄 Đang scrape trang {current_page}")
            print(f"{'='*60}")
            
            try:
                # Đợi bảng với class oep-table xuất hiện
                try:
                    WebDriverWait(driver, 10).until(  # Giảm từ 20s xuống 10s
                        EC.presence_of_element_located((By.CLASS_NAME, "oep-table"))
                    )
                    print("✅ Đã tìm thấy bảng oep-table!")
                except TimeoutException:
                    print("❌ Không tìm thấy bảng oep-table sau 10 giây")
                    print("📸 Đang chụp screenshot để debug...")
                    driver.save_screenshot(f'debug_page_{current_page}.png')
                    
                    # In ra HTML một phần để debug
                    body = driver.find_element(By.TAG_NAME, "body")
                    print("\n🔍 HTML body (500 ký tự đầu):")
                    print(body.text[:500])
                    break
                
                # Lấy bảng với class oep-table
                tables = driver.find_elements(By.CLASS_NAME, "oep-table")
                print(f"📊 Tìm thấy {len(tables)} bảng oep-table")
                
                if not tables:
                    print("❌ Không có bảng nào!")
                    break
                
                # Thử từng bảng (có thể có nhiều bảng trên trang)
                page_data = []
                for table_idx, table in enumerate(tables):
                    print(f"\n🔍 Đang kiểm tra bảng {table_idx + 1}...")
                    
                    rows = table.find_elements(By.TAG_NAME, "tr")
                    print(f"   Số hàng trong bảng: {len(rows)}")
                    
                    if len(rows) < 2:  # Bỏ qua bảng rỗng hoặc chỉ có header
                        continue
                    
                    for i, row in enumerate(rows):
                        # Kiểm tra xem có phải header không
                        ths = row.find_elements(By.TAG_NAME, "th")
                        if ths:
                            print(f"   Hàng {i}: Header row (bỏ qua)")
                            continue
                        
                        cols = row.find_elements(By.TAG_NAME, "td")
                        
                        if len(cols) == 0:
                            continue
                        
                        print(f"   Hàng {i}: {len(cols)} cột")
                        
                        # In ra nội dung để debug
                        if i <= 2:  # In 2 hàng đầu để debug
                            col_texts = [col.text.strip()[:30] for col in cols]
                            print(f"      Nội dung: {col_texts}")
                        
                        try:
                            if len(cols) >= 4:  # Bảng chính có ít nhất 4 cột
                                stt = cols[0].text.strip()
                                ma_ho_so = cols[1].text.strip()
                                
                                # Lấy thông tin hồ sơ
                                thong_tin = ""
                                link = ""
                                try:
                                    thong_tin_elem = cols[2].find_element(By.TAG_NAME, "a")
                                    thong_tin = thong_tin_elem.text.strip()
                                    link = thong_tin_elem.get_attribute('href')
                                except:
                                    thong_tin = cols[2].text.strip()
                                
                                # Lấy ngày thu hồi
                                ngay_thu_hoi = ""
                                try:
                                    col2_html = cols[2].get_attribute('innerHTML')
                                    if 'Ngày thu hồi:' in col2_html:
                                        parts = col2_html.split('Ngày thu hồi:')
                                        if len(parts) > 1:
                                            ngay_thu_hoi = parts[1].strip().split('<')[0].strip()
                                except:
                                    pass
                                
                                ten_doanh_nghiep = cols[3].text.strip()
                                
                                # Chỉ thêm nếu có dữ liệu thực sự
                                if stt or ma_ho_so or thong_tin or ten_doanh_nghiep:
                                    row_data = {
                                        'STT': stt,
                                        'Mã hồ sơ': ma_ho_so,
                                        'Thông tin hồ sơ': thong_tin,
                                        'Ngày thu hồi': ngay_thu_hoi,
                                        'Tên doanh nghiệp': ten_doanh_nghiep,
                                        'Link': link
                                    }
                                    
                                    page_data.append(row_data)
                            
                        except Exception as e:
                            print(f"   ⚠️ Lỗi khi parse hàng {i}: {e}")
                            continue
                
                if page_data:
                    all_data.extend(page_data)
                    print(f"\n✅ Đã scrape {len(page_data)} dòng từ trang {current_page}")
                    print(f"📊 Tổng cộng: {len(all_data)} dòng")
                else:
                    print(f"\n⚠️ Không tìm thấy dữ liệu trên trang {current_page}")
                    if current_page == 1:
                        print("📸 Chụp screenshot để debug...")
                        driver.save_screenshot('debug_no_data.png')
                
                # Kiểm tra giới hạn số trang
                if max_pages and current_page >= max_pages:
                    print(f"\n🛑 Đã đạt giới hạn {max_pages} trang")
                    break
                
                # Tìm và click nút phân trang
                try:
                    print("\n🔍 Đang tìm nút 'Tiếp theo'...")
                    
                    # Đợi một chút
                    time.sleep(2)
                    
                    # Thử nhiều cách tìm nút next
                    next_button = None
                    
                    # Cách 1: Tìm theo text
                    try:
                        next_links = driver.find_elements(By.XPATH, "//a[contains(text(), 'Tiếp theo') or contains(text(), 'Next') or contains(text(), '›')]")
                        if next_links:
                            next_button = next_links[0]
                            print(f"   ✅ Tìm thấy nút theo text: '{next_button.text}'")
                    except:
                        pass
                    
                    # Cách 2: Tìm trong pagination div
                    if not next_button:
                        try:
                            pagination = driver.find_element(By.CLASS_NAME, "taglib-page-iterator")
                            links = pagination.find_elements(By.TAG_NAME, "a")
                            for link in links:
                                if link.text.strip() in ['Tiếp theo', 'Next', '›', '»', '→']:
                                    next_button = link
                                    print(f"   ✅ Tìm thấy nút trong pagination: '{link.text}'")
                                    break
                        except:
                            pass
                    
                    # Cách 3: Tìm số trang tiếp theo
                    if not next_button:
                        try:
                            next_page_num = current_page + 1
                            next_button = driver.find_element(By.XPATH, f"//a[text()='{next_page_num}']")
                            print(f"   ✅ Tìm thấy nút trang {next_page_num}")
                        except:
                            pass
                    
                    if next_button:
                        # Kiểm tra nút có bị disable không
                        classes = next_button.get_attribute('class') or ''
                        if 'disabled' in classes.lower():
                            print("   🏁 Nút 'Tiếp theo' bị disable - Đã hết trang!")
                            break
                        
                        # Scroll đến nút
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                        time.sleep(1)
                        
                        # Click
                        try:
                            next_button.click()
                            print("   ✅ Đã click nút 'Tiếp theo'")
                        except:
                            # Thử click bằng JavaScript
                            driver.execute_script("arguments[0].click();", next_button)
                            print("   ✅ Đã click bằng JavaScript")
                        
                        # Đợi trang mới load
                        time.sleep(4)
                        current_page += 1
                    else:
                        print("   🏁 Không tìm thấy nút 'Tiếp theo' - Đã hết trang!")
                        break
                    
                except Exception as e:
                    print(f"   ⚠️ Lỗi khi tìm nút phân trang: {e}")
                    print("   🏁 Dừng scraping")
                    break
                
            except Exception as e:
                print(f"❌ Lỗi nghiêm trọng: {e}")
                import traceback
                traceback.print_exc()
                break
        
        # Tạo DataFrame
        if all_data:
            df = pd.DataFrame(all_data)
            print(f"\n{'='*60}")
            print(f"✅ HOÀN THÀNH! Tổng cộng {len(df)} dòng dữ liệu")
            print(f"{'='*60}")
            return df
        else:
            print("\n❌ Không có dữ liệu!")
            return None
            
    except Exception as e:
        print(f"❌ Lỗi nghiêm trọng: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        print("\n🔚 Đóng trình duyệt...")
        driver.quit()


def main():
    # URL của trang web
    url = "https://imda.moh.gov.vn/van-ban-thu-hoi?p_p_id=vanbanthuhoi_WAR_trangthietbiyteportlet&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-1&p_p_col_count=1&_vanbanthuhoi_WAR_trangthietbiyteportlet_jspPage=%2Fhtml%2Fttbyte%2Fportlet%2Fvanbanthuhoi%2Fview.jsp"
    print("\n" + "="*60)
    print("🚀 SCRAPER CHO IMDA.MOH.GOV.VN")
    print("="*60 + "\n")
    
    # Nhập số trang muốn scrape
    try:
        max_pages_input = input("Nhập số trang muốn scrape (Enter = tất cả): ").strip()
        max_pages = int(max_pages_input) if max_pages_input.isdigit() and int(max_pages_input) > 0 else None
    except:
        max_pages = None
    
    # Scrape dữ liệu
    df = scrape_imda_moh(url, max_pages=max_pages)
    
    # Lưu file
    if df is not None and not df.empty:
        # Lưu CSV
        csv_file = 'van_ban_thu_hoi.csv'
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"\n💾 Đã lưu file: {csv_file}")
        
        # Lưu Excel
        try:
            excel_file = 'van_ban_thu_hoi.xlsx'
            df.to_excel(excel_file, index=False, engine='openpyxl')
            print(f"💾 Đã lưu file: {excel_file}")
        except:
            print("⚠️ Không thể lưu Excel (cần cài: pip install openpyxl)")
        
        # Hiển thị preview
        print("\n" + "="*80)
        print("📊 PREVIEW DỮ LIỆU (10 dòng đầu):")
        print("="*80)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', 50)
        print(df.head(10).to_string(index=False))
        
        # Thống kê
        print("\n" + "="*80)
        print("📈 THỐNG KÊ:")
        print("="*80)
        print(f"Tổng số bản ghi: {len(df)}")
        print(f"Số doanh nghiệp unique: {df['Tên doanh nghiệp'].nunique()}")
        if len(df) > 0:
            print(f"\nTop 5 doanh nghiệp có nhiều văn bản thu hồi nhất:")
            print(df['Tên doanh nghiệp'].value_counts().head(5))
    else:
        print("\n❌ Không có dữ liệu để lưu!")
        print("\n💡 GỢI Ý:")
        print("   1. Kiểm tra file screenshot đã tạo: debug_page_1.png")
        print("   2. Thử tăng thời gian chờ trong code")
        print("   3. Kiểm tra xem website có chặn bot không")


if __name__ == "__main__":
    main()