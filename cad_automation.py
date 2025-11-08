import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import os
import time
from pathlib import Path
import re
import json
import webbrowser
import threading

class CADAutomationApp:
    def __init__(self, root):
        self.generated_scripts = []
        self.script_folder = r'D:\PhamManh'
        self.cad_exe = r"C:\Program Files\Autodesk\AutoCAD 2021\acad.exe"
        self.root = root
        self.root.title("CAD Automation Studio")
        self.root.geometry("800x600")
        self.root.configure(bg='#1e1e2e')
        # Cho phép resize
        self.root.minsize(600, 400)
        self.coordinates = []
        self.script_content = ""
        self.script_path = ""
        # Mặc định: polyline + point + text
        self.draw_type = tk.StringVar(value='polyline')
        self.layer_name = tk.StringVar(value='BOUNDARY')
        self.color = tk.StringVar(value='1')
        self.close_poly = tk.BooleanVar(value=True)
        # Lưu đường dẫn PDF vừa chuyển đổi
        self.converted_pdf_path = None
        self.setup_ui()
    def setup_ui(self):
        header = tk.Frame(self.root, bg='#2d2d44', height=80)
        header.pack(fill='x', padx=10, pady=10)
        title = tk.Label(header, text="⚡ CAD AUTOMATION STUDIO", 
                        font=('Segoe UI', 20, 'bold'), 
                        fg='#f39c12', bg='#2d2d44')
        title.pack(pady=15)
        subtitle = tk.Label(header, text="Tự động vẽ CAD từ dữ liệu Excel/CSV", 
                           font=('Segoe UI', 10), 
                           fg='#95a5a6', bg='#2d2d44')
        subtitle.pack()
        content = tk.Frame(self.root, bg='#1e1e2e')
        content.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Tạo canvas với scrollbar cho left panel
        left_canvas_frame = tk.Frame(content, bg='#1e1e2e')
        left_canvas_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        left_canvas = tk.Canvas(left_canvas_frame, bg='#2d2d44', highlightthickness=0)
        left_scrollbar = tk.Scrollbar(left_canvas_frame, orient="vertical", command=left_canvas.yview)
        scrollable_left = tk.Frame(left_canvas, bg='#2d2d44')
        
        scrollable_left.bind(
            "<Configure>",
            lambda e: left_canvas.configure(scrollregion=left_canvas.bbox("all"))
        )
        
        left_canvas.create_window((0, 0), window=scrollable_left, anchor="nw")
        left_canvas.configure(yscrollcommand=left_scrollbar.set)
        
        left_canvas.pack(side="left", fill="both", expand=True)
        left_scrollbar.pack(side="right", fill="y")
        
        # Hỗ trợ scroll bằng mouse wheel
        def _on_mousewheel(event):
            left_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        left_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        left_panel = scrollable_left
        
        # === PHẦN DATALAB PLAYGROUND ===
        datalab_frame = tk.LabelFrame(left_panel, text="🌐 DATALAB PLAYGROUND", 
                                      font=('Segoe UI', 10, 'bold'),
                                      fg='white', bg='#2d2d44', 
                                      relief='groove', bd=2)
        datalab_frame.pack(pady=15, padx=15, fill='x')
        
        btn_convert_image = tk.Button(datalab_frame, text="🖼️ Chuyển ảnh sang PDF", 
                                      command=self.convert_image_to_pdf_and_upload,
                                      bg='#3498db', fg='white', 
                                      font=('Segoe UI', 9, 'bold'),
                                      relief='flat', padx=15, pady=8,
                                      cursor='hand2')
        btn_convert_image.pack(fill='x', pady=5)
        
        btn_datalab = tk.Button(datalab_frame, text="🌐 Mở Datalab Playground", 
                                command=self.open_datalab_playground,
                                bg='#9b59b6', fg='white', 
                                font=('Segoe UI', 9, 'bold'),
                                relief='flat', padx=15, pady=8,
                                cursor='hand2')
        btn_datalab.pack(fill='x', pady=5)
        
        info_label = tk.Label(datalab_frame, 
                             text="1. Chọn ảnh → Tự động chuyển PDF\n2. Bấm 'Mở Datalab' → Tự động upload PDF\n3. Copy kết quả (HTML/Markdown/JSON)\n4. Paste vào ô bên dưới → Tự động mở CAD",
                             font=('Segoe UI', 7),
                             fg='#95a5a6', bg='#2d2d44',
                             justify='left', anchor='w')
        info_label.pack(fill='x', padx=10, pady=3)
        
        # Text box để paste kết quả từ Datalab
        tk.Label(datalab_frame, text="📋 Dán kết quả từ Datalab:", 
                fg='#ecf0f1', bg='#2d2d44').pack(anchor='w', padx=10, pady=(10,5))
        
        self.datalab_result_text = scrolledtext.ScrolledText(
            datalab_frame, 
            height=5,  # Giảm từ 8 xuống 5
            bg='#34495e', 
            fg='#ecf0f1',
            font=('Consolas', 9),
            relief='flat',
            wrap=tk.WORD
        )
        self.datalab_result_text.pack(fill='x', padx=10, pady=5)  # Chỉ fill x, không expand
        
        # Bind event để tự động parse khi paste
        # Detect Ctrl+V (Paste)
        self.datalab_result_text.bind('<Control-v>', lambda e: self.root.after(300, self._check_and_auto_parse))
        self.datalab_result_text.bind('<KeyRelease>', self.on_text_change)
        self.datalab_result_text.bind('<Button-1>', self.on_text_click)  # Detect paste via mouse
        # Detect khi text thay đổi (paste có thể không trigger KeyRelease)
        self.datalab_result_text.bind('<FocusOut>', lambda e: self.root.after(200, self._check_and_auto_parse))
        
        info_auto = tk.Label(datalab_frame, 
                            text="💡 Paste → Tự động parse → Tạo script → Mở CAD | Hỗ trợ: HTML/Markdown/JSON/Blocks",
                            font=('Segoe UI', 7),
                            fg='#95a5a6', bg='#2d2d44',
                            justify='left', anchor='w')
        info_auto.pack(fill='x', padx=10, pady=5)
        status = tk.Frame(self.root, bg='#34495e', height=30)
        status.pack(fill='x', side='bottom')
        self.status_label = tk.Label(status, text="⚡ Sẵn sàng - Dán kết quả từ Datalab để bắt đầu", 
                                     font=('Segoe UI', 9), 
                                     fg='#ecf0f1', bg='#34495e',
                                     anchor='w')
        self.status_label.pack(fill='x', padx=10, pady=5)
    def convert_image_to_pdf_and_upload(self):
        """Chuyển ảnh sang PDF và lưu đường dẫn để upload sau"""
        # Chọn file ảnh
        image_file = filedialog.askopenfilename(
            title="Chọn file ảnh để chuyển sang PDF",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.tiff *.gif"),
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("All files", "*.*")
            ]
        )
        
        if not image_file:
            return
        
        # Chuyển đổi ảnh sang PDF trong thread riêng
        thread = threading.Thread(
            target=self._convert_image_worker,
            args=(image_file,),
            daemon=True
        )
        thread.start()
    
    def _convert_image_worker(self, image_file):
        """Worker thread để chuyển đổi ảnh sang PDF"""
        try:
            self.root.after(0, lambda: self.status_label.config(
                text=f"📸 Đang chuyển đổi ảnh sang PDF..."
            ))
            
            pdf_path = self._convert_image_to_pdf(image_file)
            
            if pdf_path:
                # Lưu đường dẫn PDF để upload sau
                self.converted_pdf_path = pdf_path
                
                self.root.after(0, lambda: self.status_label.config(
                    text=f"✅ Đã chuyển đổi sang PDF: {os.path.basename(pdf_path)}"
                ))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Thành công",
                    f"Đã chuyển đổi ảnh sang PDF!\n\n"
                    f"File PDF: {os.path.basename(pdf_path)}\n"
                    f"Đường dẫn: {pdf_path}\n\n"
                    f"Bây giờ bạn có thể:\n"
                    f"1. Nhấn nút '🌐 Mở Datalab Playground' để tự động upload PDF\n"
                    f"2. Copy kết quả từ Datalab\n"
                    f"3. Paste vào ô bên dưới → Tự động mở CAD"
                ))
            else:
                self.root.after(0, lambda: self.status_label.config(text="❌ Không thể chuyển đổi"))
                
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda: messagebox.showerror(
                "Lỗi",
                f"Lỗi khi chuyển đổi ảnh:\n{error_msg}"
            ))
            self.root.after(0, lambda: self.status_label.config(text="❌ Lỗi"))
    
    def _convert_image_to_pdf(self, image_file):
        """Chuyển đổi ảnh sang PDF"""
        try:
            from PIL import Image
            
            self.root.after(0, lambda: self.status_label.config(
                text=f"📸 Đang xử lý ảnh: {os.path.basename(image_file)}..."
            ))
            
            # Mở ảnh
            img = Image.open(image_file)
            
            # Chuyển sang RGB nếu cần (PDF không hỗ trợ RGBA)
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode in ('RGBA', 'LA'):
                    rgb_img.paste(img, mask=img.split()[-1])
                img = rgb_img
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Tạo tên file PDF (cùng thư mục với ảnh gốc)
            pdf_path = os.path.splitext(image_file)[0] + "_converted.pdf"
            
            # Lưu dưới dạng PDF với độ phân giải cao
            img.save(pdf_path, "PDF", resolution=300.0)
            
            
            return pdf_path
            
        except ImportError:
            self.root.after(0, lambda: messagebox.showerror(
                "Lỗi",
                "Chưa cài đặt Pillow!\n\n"
                "Vui lòng chạy lệnh:\n"
                "pip install Pillow"
            ))
            return None
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda: messagebox.showerror(
                "Lỗi",
                f"Không thể chuyển đổi ảnh sang PDF:\n{error_msg}"
            ))
            return None
    
    def open_datalab_playground(self):
        """Mở Datalab Playground và tự động upload PDF nếu có"""
        # Kiểm tra xem có PDF vừa chuyển đổi không
        if self.converted_pdf_path and os.path.exists(self.converted_pdf_path):
            # Tự động upload PDF
            self.status_label.config(text="🌐 Đang mở Datalab và upload PDF...")
            thread = threading.Thread(
                target=self._auto_datalab_worker,
                args=(self.converted_pdf_path,),
                daemon=True
            )
            thread.start()
        else:
            # Chỉ mở trình duyệt nếu không có PDF
            url = "https://www.datalab.to/app/playground/documents/new"
            webbrowser.open(url)
            self.status_label.config(text="🌐 Đã mở Datalab Playground - Upload PDF và copy kết quả")
            messagebox.showinfo(
                "Hướng dẫn",
                "1. Upload file PDF vào Datalab Playground\n"
                "2. Đợi Datalab xử lý (có thể mất vài phút)\n"
                "3. Copy kết quả (HTML/Markdown/JSON) từ Datalab\n"
                "4. Dán vào ô 'Dán kết quả từ Datalab' bên dưới\n"
                "5. Tự động parse và mở CAD"
            )
    
    def on_text_change(self, event=None):
        """Xử lý khi text thay đổi - tự động parse sau khi paste"""
        # Đợi một chút để paste hoàn tất
        self.root.after(500, self._check_and_auto_parse)
    
    def on_text_click(self, event=None):
        """Xử lý khi click vào text box - để detect paste"""
        # Đợi một chút để paste hoàn tất
        self.root.after(300, self._check_and_auto_parse)
    
    def _check_and_auto_parse(self):
        """Kiểm tra và tự động parse nếu có data"""
        try:
            result_text = self.datalab_result_text.get("1.0", tk.END).strip()
            
            # Chỉ parse nếu có đủ data (ít nhất 100 ký tự)
            if len(result_text) < 100:
                return
            
            # Kiểm tra xem đã parse chưa (tránh parse lại nhiều lần)
            if hasattr(self, '_last_parsed_text') and self._last_parsed_text == result_text:
                return
            
            # Kiểm tra xem có phải là data mới không
            # Nếu có coordinates rồi và text giống nhau, không parse lại
            if self.coordinates and hasattr(self, '_last_parsed_text') and self._last_parsed_text == result_text:
                return
            
            # Đánh dấu đang parse
            self._last_parsed_text = result_text
            
            self.status_label.config(text="⚡ Tự động parse kết quả từ Datalab...")
            self.root.update()
            
            # Parse trong thread riêng để không block UI
            thread = threading.Thread(
                target=self._auto_parse_worker,
                args=(result_text,),
                daemon=True
            )
            thread.start()
            
        except Exception as e:
            print(f"Lỗi khi check auto parse: {e}")
    
    def _auto_parse_worker(self, result_text):
        """Worker thread để parse tự động"""
        try:
            # Gọi parse function trong main thread
            self.root.after(0, lambda: self._do_auto_parse(result_text))
        except Exception as e:
            print(f"Lỗi trong auto parse worker: {e}")
    
    def _do_auto_parse(self, result_text):
        """Thực hiện parse tự động"""
        try:
            # Parse kết quả
            self.parse_datalab_result()
            
            # Tự động tạo script nếu parse thành công
            if self.coordinates:
                self.generate_script()
                self.status_label.config(
                    text=f"✅ Đã tạo script! Đang mở AutoCAD..."
                )
                
                # Tự động mở CAD sau khi tạo script
                self.root.after(500, self.auto_draw_cad)
        except Exception as e:
            # Nếu parse lỗi, không hiển thị lỗi (có thể user chưa paste xong)
            # Chỉ log để debug
            print(f"Lỗi auto parse (có thể chưa paste xong): {e}")
            # Reset để có thể thử lại
            if hasattr(self, '_last_parsed_text'):
                del self._last_parsed_text
    
    def auto_datalab_process(self):
        """Tự động hóa hoàn toàn: Upload PDF → Parse → Tạo script"""
        # Chọn file PDF
        filename = filedialog.askopenfilename(
            title="Chọn file PDF để tự động xử lý",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if not filename:
            return
        
        # Kiểm tra Selenium
        try:
            from selenium import webdriver
            from selenium.webdriver.edge.service import Service
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.common.keys import Keys
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
        except ImportError:
            messagebox.showerror(
                "Lỗi",
                "Chưa cài đặt Selenium!\n\n"
                "Vui lòng chạy lệnh:\n"
                "pip install selenium\n\n"
                "EdgeDriver thường được tự động quản lý bởi Selenium."
            )
            return
        
        # Chạy trong thread riêng để không block UI
        thread = threading.Thread(
            target=self._auto_datalab_worker,
            args=(filename,),
            daemon=True
        )
        thread.start()
    
    def _check_browser_running(self, process_name):
        """Kiểm tra trình duyệt có đang chạy không"""
        try:
            import psutil
            return any(process_name.lower() in p.name().lower() for p in psutil.process_iter(['name']))
        except ImportError:
            try:
                import subprocess
                result = subprocess.run(['tasklist'], capture_output=True, text=True)
                return process_name.lower() in result.stdout.lower()
            except:
                return False
    
    def _auto_datalab_worker(self, pdf_path):
        """Worker thread để tự động hóa Datalab"""
        try:
            from selenium import webdriver
            from selenium.webdriver.edge.service import Service
            from selenium.webdriver.edge.options import Options
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.common.keys import Keys
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            self.root.after(0, lambda: self.status_label.config(
                text="🚀 Đang khởi động trình duyệt Edge..."
            ))
            
            # Thiết lập Edge options
            edge_options = Options()
            # edge_options.add_argument('--headless')  # Bỏ comment nếu muốn chạy ẩn
            edge_options.add_argument('--disable-blink-features=AutomationControlled')
            edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            edge_options.add_experimental_option('useAutomationExtension', False)
            
            # Sử dụng profile Edge hiện có để giữ session/cookies
            import tempfile
            driver = None
            use_remote_debugging = False
            
            if os.name == 'nt':  # Windows
                edge_user_data = os.path.expanduser(r"~\AppData\Local\Microsoft\Edge\User Data")
                
                # Kiểm tra Edge có đang chạy không
                edge_running = self._check_browser_running("msedge.exe")
                
                if edge_running:
                    # Nếu Edge đang chạy, thử kết nối với Edge hiện có qua remote debugging
                    self.root.after(0, lambda: self.status_label.config(
                        text="🔍 Đang thử kết nối với Edge đang chạy..."
                    ))
                    
                    try:
                        # Thử kết nối với remote debugging port 9222
                        from selenium.webdriver.remote.webdriver import WebDriver as RemoteWebDriver
                        from selenium.webdriver.remote.remote_connection import RemoteConnection
                        
                        # Kiểm tra xem có thể kết nối không
                        import urllib.request
                        try:
                            urllib.request.urlopen('http://localhost:9222/json', timeout=2)
                            # Có thể kết nối, dùng remote debugging
                            driver = webdriver.Remote(
                                command_executor='http://localhost:9222',
                                options=edge_options
                            )
                            use_remote_debugging = True
                            self.root.after(0, lambda: self.status_label.config(
                                text="✅ Đã kết nối với Edge đang chạy (có session và cookies)"
                            ))
                        except:
                            # Không thể kết nối, dùng profile riêng
                            automation_profile = os.path.join(tempfile.gettempdir(), "edge_automation_profile")
                            os.makedirs(automation_profile, exist_ok=True)
                            edge_options.add_argument(f"--user-data-dir={automation_profile}")
                            self.root.after(0, lambda: self.status_label.config(
                                text="⚠️ Edge đang chạy nhưng không có remote debugging.\nĐể có session, đóng Edge và mở lại bằng:\nmsedge.exe --remote-debugging-port=9222"
                            ))
                    except Exception as e:
                        # Lỗi khi thử remote debugging, dùng profile riêng
                        automation_profile = os.path.join(tempfile.gettempdir(), "edge_automation_profile")
                        os.makedirs(automation_profile, exist_ok=True)
                        edge_options.add_argument(f"--user-data-dir={automation_profile}")
                        print(f"Không thể kết nối remote debugging: {e}")
                elif os.path.exists(edge_user_data):
                    # Edge không chạy, có thể dùng profile hiện có
                    edge_options.add_argument(f"--user-data-dir={edge_user_data}")
                    edge_options.add_argument("--profile-directory=Default")
                    self.root.after(0, lambda: self.status_label.config(
                        text="✅ Đang dùng Edge profile hiện có để giữ session"
                    ))
                else:
                    # Không tìm thấy profile, dùng profile tạm
                    automation_profile = os.path.join(tempfile.gettempdir(), "edge_automation_profile")
                    os.makedirs(automation_profile, exist_ok=True)
                    edge_options.add_argument(f"--user-data-dir={automation_profile}")
            
            # Khởi động Edge (nếu chưa kết nối qua remote debugging)
            if not driver:
                try:
                    # Thử tìm EdgeDriver trong PATH hoặc thư mục hiện tại
                    driver_path = None
                    possible_paths = [
                        r"D:\edgedriver-win64\msedgedriver.exe",
                        r"C:\edgedriver\msedgedriver.exe",
                        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedgedriver.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedgedriver.exe",
                        "msedgedriver.exe",
                        "msedgedriver"
                    ]
                    
                    for path in possible_paths:
                        if os.path.exists(path):
                            driver_path = path
                            break
                    
                    if driver_path:
                        service = Service(driver_path)
                        driver = webdriver.Edge(service=service, options=edge_options)
                    else:
                        # Thử dùng EdgeDriverManager nếu có
                        try:
                            from selenium.webdriver.edge.service import Service
                            from webdriver_manager.microsoft import EdgeChromiumDriverManager
                            service = Service(EdgeChromiumDriverManager().install())
                            driver = webdriver.Edge(service=service, options=edge_options)
                        except:
                            # Fallback: dùng Edge mặc định (Selenium sẽ tự tìm)
                            driver = webdriver.Edge(options=edge_options)
                
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Lỗi",
                        f"Không thể khởi động Edge:\n{str(e)}\n\n"
                        "Vui lòng:\n"
                        "1. Cài đặt Microsoft Edge\n"
                        "2. EdgeDriver thường được tự động quản lý bởi Selenium\n"
                        "3. Hoặc tải EdgeDriver từ:\n"
                        "https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/"
                    ))
                    return
            
            wait = WebDriverWait(driver, 60)
            
            try:
                # Mở Datalab Playground
                self.root.after(0, lambda: self.status_label.config(
                    text="🌐 Đang mở Datalab Playground..."
                ))
                driver.get("https://www.datalab.to/app/playground/documents/new")
                
                # Đợi trang load
                time.sleep(3)
                
                # Tìm input file upload
                self.root.after(0, lambda: self.status_label.config(
                    text="📤 Đang tìm nút upload file..."
                ))
                
                # Có thể có nhiều cách upload file
                # Cách 1: Tìm input type="file"
                file_input = None
                try:
                    # Thử tìm input file
                    file_input = wait.until(EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "input[type='file']")
                    ))
                except TimeoutException:
                    # Thử tìm button upload
                    try:
                        upload_btn = wait.until(EC.element_to_be_clickable(
                            (By.XPATH, "//button[contains(text(), 'Upload') or contains(text(), 'Chọn')]")
                        ))
                        upload_btn.click()
                        time.sleep(1)
                        file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
                    except:
                        pass
                
                if not file_input:
                    raise Exception("Không tìm thấy nút upload file!")
                
                # Upload file
                self.root.after(0, lambda: self.status_label.config(
                    text=f"📤 Đang upload: {os.path.basename(pdf_path)}..."
                ))
                
                file_input.send_keys(os.path.abspath(pdf_path))
                time.sleep(2)
                
                # Đợi quá trình xử lý
                self.root.after(0, lambda: self.status_label.config(
                    text="⏳ Đang đợi Datalab xử lý PDF (có thể mất 1-3 phút)..."
                ))
                
                # Đợi kết quả xuất hiện (có thể là textarea, div, hoặc button để copy)
                # Thử tìm các element có chứa kết quả
                result_text = None
                max_wait_time = 300  # 5 phút
                start_time = time.time()
                
                while time.time() - start_time < max_wait_time:
                    try:
                        # Thử tìm kết quả ở các format khác nhau
                        # Format 1: Textarea chứa JSON/HTML/Markdown
                        result_elements = driver.find_elements(
                            By.CSS_SELECTOR, 
                            "textarea, pre, code, div[class*='result'], div[class*='output']"
                        )
                        
                        for elem in result_elements:
                            text = elem.text or elem.get_attribute('value') or elem.get_attribute('innerText')
                            if text and len(text) > 100:  # Kết quả thường dài
                                result_text = text
                                break
                        
                        if result_text:
                            break
                        
                        # Kiểm tra xem có thông báo "Processing" không
                        processing_indicators = driver.find_elements(
                            By.XPATH,
                            "//*[contains(text(), 'Processing') or contains(text(), 'Đang xử lý') or contains(text(), 'Loading')]"
                        )
                        
                        if not processing_indicators:
                            # Có thể đã xử lý xong
                            time.sleep(2)
                            # Thử click vào tab HTML hoặc Markdown để lấy kết quả
                            try:
                                html_tab = driver.find_element(By.XPATH, "//*[contains(text(), 'HTML')]")
                                html_tab.click()
                                time.sleep(2)
                            except:
                                pass
                            
                            try:
                                markdown_tab = driver.find_element(By.XPATH, "//*[contains(text(), 'Markdown')]")
                                markdown_tab.click()
                                time.sleep(2)
                            except:
                                pass
                        
                        time.sleep(3)
                        self.root.after(0, lambda: self.status_label.config(
                            text=f"⏳ Đang đợi... ({int(time.time() - start_time)}s)"
                        ))
                        
                    except Exception as e:
                        print(f"Lỗi khi tìm kết quả: {e}")
                        time.sleep(2)
                
                if not result_text:
                    # Thử lấy toàn bộ text của trang
                    try:
                        body = driver.find_element(By.TAG_NAME, "body")
                        result_text = body.text
                    except:
                        pass
                
                if not result_text or len(result_text) < 50:
                    raise Exception("Không tìm thấy kết quả từ Datalab sau khi xử lý!")
                
                # Đóng trình duyệt
                driver.quit()
                
                # Parse kết quả
                self.root.after(0, lambda: self.status_label.config(
                    text="📝 Đang parse kết quả từ Datalab..."
                ))
                
                # Gọi parse function trong main thread
                self.root.after(0, lambda: self._parse_auto_result(result_text))
                
            except Exception as e:
                driver.quit()
                error_msg = str(e)
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi tự động hóa",
                    f"Lỗi khi tự động hóa Datalab:\n{error_msg}\n\n"
                    "Có thể:\n"
                    "1. Datalab đang xử lý quá lâu\n"
                    "2. Cấu trúc trang web đã thay đổi\n"
                    "3. Cần đăng nhập vào Datalab\n\n"
                    "Hãy thử cách thủ công: Mở Datalab Playground và copy kết quả thủ công."
                ))
                self.root.after(0, lambda: self.status_label.config(text="❌ Lỗi tự động hóa"))
                
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda: messagebox.showerror(
                "Lỗi",
                f"Lỗi không mong đợi:\n{error_msg}"
            ))
            self.root.after(0, lambda: self.status_label.config(text="❌ Lỗi"))
    
    def _parse_auto_result(self, result_text):
        """Parse kết quả tự động từ Datalab"""
        try:
            # Điền vào text box
            self.datalab_result_text.delete("1.0", tk.END)
            self.datalab_result_text.insert("1.0", result_text)
            
            # Tự động parse
            self.parse_datalab_result()
            
            # Tự động tạo script
            if self.coordinates:
                self.generate_script()
                # Tự động mở CAD, không cần thông báo
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi parse kết quả tự động:\n{str(e)}")
    
    def parse_datalab_result(self):
        """Parse kết quả từ Datalab Playground - hỗ trợ JSON, HTML, Markdown, Blocks"""
        try:
            result_text = self.datalab_result_text.get("1.0", tk.END).strip()
            
            if not result_text:
                messagebox.showwarning("Cảnh báo", "Vui lòng dán kết quả từ Datalab vào ô trên!")
                return
            
            self.status_label.config(text="⏳ Đang parse kết quả từ Datalab...")
            self.root.update()
            
            # Xác định format dựa trên nội dung
            result_text_lower = result_text.lower()
            
            # Thử parse JSON trước
            if result_text.strip().startswith('{') or result_text.strip().startswith('['):
                try:
                    result = json.loads(result_text)
                    print("📄 Phát hiện format: JSON")
                    self.parse_datalab_json(result)
                    return
                except json.JSONDecodeError:
                    pass
            
            # Kiểm tra HTML
            if '<table' in result_text_lower or '<tr' in result_text_lower or '<td' in result_text_lower:
                print("📄 Phát hiện format: HTML")
                self.parse_datalab_html(result_text)
                return
            
            # Kiểm tra Markdown (có thể có bảng markdown)
            if '|' in result_text and ('---' in result_text or result_text.count('|') > 5):
                print("📄 Phát hiện format: Markdown")
                self.parse_datalab_markdown(result_text)
                return
            
            # Kiểm tra Blocks format (có thể là text có cấu trúc)
            if any(keyword in result_text_lower for keyword in ['block', 'cell', 'row']):
                print("📄 Phát hiện format: Blocks")
                self.parse_datalab_blocks(result_text)
                return
            
            # Nếu không phải format nào trên, thử parse như text thông thường
            print("📄 Phát hiện format: Text/Plain")
            self.parse_datalab_text(result_text)
                
        except Exception as e:
            error_detail = str(e)
            print(f"\n❌ LỖI CHI TIẾT: {error_detail}")
            import traceback
            print(traceback.format_exc())
            messagebox.showerror("Lỗi", f"Không thể parse kết quả từ Datalab:\n{error_detail}")
            self.status_label.config(text="❌ Lỗi parse")
    
    def parse_datalab_json(self, result):
        """Parse JSON từ Datalab"""
        coords_list = []
        
        # Kiểm tra xem result có phải là list không
        if isinstance(result, list):
            # Nếu là list, tìm table trong list
            for item in result:
                if isinstance(item, dict) and "tables" in item:
                    result = item
                    break
            # Nếu vẫn là list, có thể là list of tables
            if isinstance(result, list):
                tables = result
            else:
                tables = result.get("tables", [])
        else:
            # Kiểm tra xem có tables không
            tables = result.get("tables", [])
        
        if not tables:
            print("⚠️ Không tìm thấy tables trong response!")
            print(f"📋 Các keys có trong result: {list(result.keys()) if isinstance(result, dict) else 'N/A'}")
            
            # Thử tìm text trong toàn bộ document
            if isinstance(result, dict):
                full_text = result.get("text", "") or result.get("content", "") or result.get("full_text", "")
                if full_text:
                    print(f"📝 Tìm thấy text: {full_text[:500]}")
                    # Thử parse từ text
                    return self.parse_datalab_text(str(full_text))
            
            raise Exception("Không tìm thấy bảng trong file! Có thể file không có bảng hoặc OCR không nhận diện được.\n\nHãy thử:\n- Chọn format HTML hoặc Markdown từ Datalab\n- Hoặc copy text trực tiếp từ bảng")
        
        print(f"✅ Tìm thấy {len(tables)} bảng")
        
        for table_idx, table in enumerate(tables):
            print(f"\n📊 Xử lý bảng {table_idx + 1}/{len(tables)}")
            rows = table.get("rows", [])
            print(f"   → Số hàng: {len(rows)}")
            
            if not rows:
                continue
            
                header_found = False
            header_row_idx = -1
            
            # Tìm header row
            for i, row in enumerate(rows):
                        cells = row.get("cells", [])
            if len(cells) < 2:
                    continue

            header_text = " ".join([c.get("text", "").lower() for c in cells])
            print(f"   Row {i}: {header_text[:100]}")
                
                # Tìm các từ khóa header
            keywords = ['stt', 'x', 'y', 'toa do', 'tọa độ', 'diem', 'điểm', 'x(m)', 'y(m)']
            if any(k in header_text for k in keywords):
                                header_found = True
            header_row_idx = i
            print(f"   ✅ Tìm thấy header ở row {i}")
            break
            
            # Nếu không tìm thấy header, thử dùng row đầu tiên làm header
            if not header_found and len(rows) > 0:
                print("   ⚠️ Không tìm thấy header, thử dùng row đầu tiên")
                header_row_idx = 0
                header_found = True
            
            # Parse data rows
            start_row = header_row_idx + 1 if header_found else 0
            for i in range(start_row, len(rows)):
                row = rows[i]
                cells = row.get("cells", [])
                
                if len(cells) < 2:
                                continue

                try:
                    # Thử các cách parse khác nhau
                    stt_str = ""
                    x_str = ""
                    y_str = ""
                    
                    # Cách 1: 3 cột (STT, X, Y)
                    if len(cells) >= 3:
                        stt_str = cells[0].get("text", "").strip()
                        x_str = cells[1].get("text", "").strip()
                        y_str = cells[2].get("text", "").strip()
                    # Cách 2: 2 cột (X, Y) - dùng index làm STT
                    elif len(cells) >= 2:
                        stt_str = str(i - start_row + 1)
                        x_str = cells[0].get("text", "").strip()
                        y_str = cells[1].get("text", "").strip()
                    
                    # Làm sạch dữ liệu
                    x_str = x_str.replace(',', '.').replace(' ', '')
                    y_str = y_str.replace(',', '.').replace(' ', '')
                    
                    # Bỏ qua nếu không có dữ liệu
                    if not x_str or not y_str:
                        continue
                    
                    # Parse số
                    try:
                                x = float(x_str)
                                y = float(y_str)
                    except ValueError:
                        print(f"   ⚠️ Không parse được số: X={x_str}, Y={y_str}")
                        continue
                    
                    # Parse STT
                    if not stt_str or not stt_str.isdigit():
                        stt = i - start_row + 1
                    else:
                        stt = int(stt_str)
                    
                    coords_list.append({'stt': str(stt), 'x': x, 'y': y})
                    print(f"   ✅ Row {i}: STT={stt}, X={x}, Y={y}")
                    
                except Exception as e:
                    print(f"   ❌ Lỗi parse row {i}: {str(e)}")
                    continue

        # Loại trùng và sắp xếp
        if not coords_list:
            raise Exception("Không tìm thấy tọa độ hợp lệ trong file!")
        
        seen = set()
        unique_coords = []
        for c in coords_list:
            if c['stt'] not in seen:
                seen.add(c['stt'])
                unique_coords.append(c)
        
        try:
            unique_coords.sort(key=lambda c: int(c['stt']))
        except:
            unique_coords.sort(key=lambda c: float(c.get('x', 0)))
        
        self.coordinates = unique_coords
        print(f"\n✅ Đã trích xuất {len(self.coordinates)} điểm tọa độ!")
        
        # Hiển thị kết quả
        self.display_coordinates()
    
    def parse_datalab_html(self, html_text):
        """Parse HTML table từ Datalab"""
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            # Nếu không có BeautifulSoup, parse bằng regex
            print("⚠️ BeautifulSoup không có, dùng regex để parse HTML")
            return self.parse_datalab_html_regex(html_text)
        
        coords_list = []
        soup = BeautifulSoup(html_text, 'html.parser')
        tables = soup.find_all('table')
        
        if not tables:
            raise Exception("Không tìm thấy bảng HTML trong kết quả!")
        
        print(f"✅ Tìm thấy {len(tables)} bảng HTML")
        
        for table_idx, table in enumerate(tables):
            print(f"\n📊 Xử lý bảng HTML {table_idx + 1}/{len(tables)}")
            rows = table.find_all('tr')
            
            if not rows:
                continue
            
            header_found = False
            header_row_idx = -1
            
            # Tìm header
            for i, row in enumerate(rows):
                cells = row.find_all(['td', 'th'])
                if len(cells) < 2:
                    continue
                
                header_text = " ".join([c.get_text().strip().lower() for c in cells])
                keywords = ['stt', 'x', 'y', 'toa do', 'tọa độ', 'diem', 'điểm', 'x(m)', 'y(m)']
                
                if any(k in header_text for k in keywords):
                    header_found = True
                    header_row_idx = i
                    print(f"   ✅ Tìm thấy header ở row {i}")
                    break
            
            if not header_found and len(rows) > 0:
                header_row_idx = 0
                header_found = True
            
            # Parse data rows
            start_row = header_row_idx + 1 if header_found else 0
            for i in range(start_row, len(rows)):
                row = rows[i]
                cells = row.find_all(['td', 'th'])
                
                if len(cells) < 2:
                    continue
                
                try:
                    # Lấy text từ cells
                    cell_texts = [c.get_text().strip() for c in cells]
                    
                    stt_str = ""
                    x_str = ""
                    y_str = ""
                    
                    if len(cell_texts) >= 3:
                        stt_str = cell_texts[0]
                        x_str = cell_texts[1]
                        y_str = cell_texts[2]
                    elif len(cell_texts) >= 2:
                        stt_str = str(i - start_row + 1)
                        x_str = cell_texts[0]
                        y_str = cell_texts[1]
                    
                    # Làm sạch và parse
                    x_str = x_str.replace(',', '.').replace(' ', '')
                    y_str = y_str.replace(',', '.').replace(' ', '')
                    
                    if not x_str or not y_str:
                        continue
                    
                    x = float(x_str)
                    y = float(y_str)
                    
                    if not stt_str or not stt_str.isdigit():
                        stt = i - start_row + 1
                    else:
                        stt = int(stt_str)
                    
                    coords_list.append({'stt': str(stt), 'x': x, 'y': y})
                    print(f"   ✅ Row {i}: STT={stt}, X={x}, Y={y}")
                    
                except (ValueError, IndexError) as e:
                    print(f"   ⚠️ Bỏ qua row {i}: {str(e)}")
                    continue
        
        if not coords_list:
            raise Exception("Không tìm thấy tọa độ hợp lệ trong HTML!")
        
        self._finalize_coordinates(coords_list, "HTML")
    
    def parse_datalab_html_regex(self, html_text):
        """Parse HTML bằng regex khi không có BeautifulSoup"""
        coords_list = []
        
        # Tìm tất cả các <tr>
        tr_pattern = r'<tr[^>]*>(.*?)</tr>'
        rows = re.findall(tr_pattern, html_text, re.DOTALL | re.IGNORECASE)
        
        print(f"✅ Tìm thấy {len(rows)} hàng HTML")
        
        header_found = False
        start_row = 0
        
        for i, row_html in enumerate(rows):
            # Tìm tất cả <td> hoặc <th>
            td_pattern = r'<t[dh][^>]*>(.*?)</t[dh]>'
            cells = re.findall(td_pattern, row_html, re.DOTALL | re.IGNORECASE)
            
            if len(cells) < 2:
                continue
            
            # Làm sạch text từ HTML
            cell_texts = []
            for cell in cells:
                # Loại bỏ HTML tags
                text = re.sub(r'<[^>]+>', '', cell)
                text = text.strip()
                cell_texts.append(text)
            
            # Kiểm tra header
            if not header_found:
                header_text = " ".join(cell_texts).lower()
                keywords = ['stt', 'x', 'y', 'toa do', 'tọa độ']
                if any(k in header_text for k in keywords):
                    header_found = True
                    start_row = i + 1
                    print(f"   ✅ Tìm thấy header ở row {i}")
                    continue
            
            # Parse data (bỏ qua header)
            if i < start_row:
                continue
            
            try:
                if len(cell_texts) >= 3:
                    stt_str = cell_texts[0]
                    x_str = cell_texts[1].replace(',', '.').replace(' ', '')
                    y_str = cell_texts[2].replace(',', '.').replace(' ', '')
                elif len(cell_texts) >= 2:
                    stt_str = str(i - start_row + 1)
                    x_str = cell_texts[0].replace(',', '.').replace(' ', '')
                    y_str = cell_texts[1].replace(',', '.').replace(' ', '')
                else:
                    continue
                
                if not x_str or not y_str:
                    continue
                
                x = float(x_str)
                y = float(y_str)
                stt = int(stt_str) if stt_str.isdigit() else (i - start_row + 1)
                
                coords_list.append({'stt': str(stt), 'x': x, 'y': y})
                print(f"   ✅ Row {i}: STT={stt}, X={x}, Y={y}")
                
            except (ValueError, IndexError):
                continue
        
        if not coords_list:
            raise Exception("Không tìm thấy tọa độ hợp lệ trong HTML!")
        
        self._finalize_coordinates(coords_list, "HTML")
    
    def parse_datalab_markdown(self, markdown_text):
        """Parse Markdown table từ Datalab"""
        coords_list = []
        lines = markdown_text.split('\n')
        
        # Tìm bảng markdown (bắt đầu bằng | và có separator ---)
        table_start = -1
        table_end = -1
        
        for i, line in enumerate(lines):
            if '|' in line and not line.strip().startswith('|--'):
                if table_start == -1:
                    table_start = i
                table_end = i
            elif line.strip().startswith('|---'):
                # Dòng separator, bỏ qua
                continue
        
        if table_start == -1:
            raise Exception("Không tìm thấy bảng Markdown!")
        
        print(f"✅ Tìm thấy bảng Markdown từ dòng {table_start + 1} đến {table_end + 1}")
        
        header_found = False
        start_row = table_start
        
        for i in range(table_start, table_end + 1):
            line = lines[i].strip()
            if not line or line.startswith('|---'):
                continue
            
            # Tách các cột bằng |
            cells = [c.strip() for c in line.split('|')]
            # Loại bỏ phần tử rỗng ở đầu và cuối
            cells = [c for c in cells if c]
            
            if len(cells) < 2:
                continue
            
            # Kiểm tra header
            if not header_found:
                header_text = " ".join(cells).lower()
                keywords = ['stt', 'x', 'y', 'toa do', 'tọa độ', 'diem', 'điểm']
                if any(k in header_text for k in keywords):
                    header_found = True
                    start_row = i + 1
                    print(f"   ✅ Tìm thấy header ở dòng {i + 1}: {header_text[:50]}")
                    continue
            
            # Parse data
            if i < start_row:
                continue
            
            try:
                if len(cells) >= 3:
                    stt_str = cells[0]
                    x_str = cells[1].replace(',', '.').replace(' ', '')
                    y_str = cells[2].replace(',', '.').replace(' ', '')
                elif len(cells) >= 2:
                    stt_str = str(i - start_row + 1)
                    x_str = cells[0].replace(',', '.').replace(' ', '')
                    y_str = cells[1].replace(',', '.').replace(' ', '')
                else:
                    continue
                
                if not x_str or not y_str:
                    continue
                
                x = float(x_str)
                y = float(y_str)
                stt = int(stt_str) if stt_str.isdigit() else (i - start_row + 1)
                
                coords_list.append({'stt': str(stt), 'x': x, 'y': y})
                print(f"   ✅ Dòng {i + 1}: STT={stt}, X={x}, Y={y}")
                
            except (ValueError, IndexError) as e:
                print(f"   ⚠️ Bỏ qua dòng {i + 1}: {str(e)}")
                continue
        
        if not coords_list:
            raise Exception("Không tìm thấy tọa độ hợp lệ trong Markdown!")
        
        self._finalize_coordinates(coords_list, "Markdown")
    
    def parse_datalab_blocks(self, blocks_text):
        """Parse Blocks format từ Datalab - có thể là text có cấu trúc"""
        coords_list = []
        
        # Blocks có thể có nhiều format khác nhau
        # Thử parse như text có cấu trúc
        lines = blocks_text.split('\n')
        
        print(f"📊 Đang parse Blocks format ({len(lines)} dòng)")
        
        # Tìm các pattern phổ biến trong Blocks
        # Có thể là: STT X Y hoặc các format khác
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            # Pattern 1: STT X Y (các số cách nhau bằng space hoặc tab)
            match = re.search(r'^(\d+)[\s\t]+([\d,\.]+)[\s\t]+([\d,\.]+)', line)
            if match:
                stt = match.group(1)
                x = float(match.group(2).replace(',', '.'))
                y = float(match.group(3).replace(',', '.'))
                coords_list.append({'stt': stt, 'x': x, 'y': y})
                print(f"   ✅ Dòng {line_num}: STT={stt}, X={x}, Y={y}")
                continue
            
            # Pattern 2: X, Y (2 số cách nhau)
            match = re.search(r'([\d,\.]+)[\s\t,]+([\d,\.]+)', line)
            if match:
                x = float(match.group(1).replace(',', '.'))
                y = float(match.group(2).replace(',', '.'))
                # Kiểm tra xem có phải tọa độ hợp lệ không (thường là số lớn)
                if x > 1000 or y > 1000:  # Tọa độ thường lớn
                    coords_list.append({'stt': str(line_num), 'x': x, 'y': y})
                    print(f"   ✅ Dòng {line_num}: STT={line_num}, X={x}, Y={y}")
        
        if not coords_list:
            # Nếu không tìm thấy, thử parse như text thông thường
            print("⚠️ Không tìm thấy pattern Blocks, thử parse như text")
            return self.parse_datalab_text(blocks_text)
        
        self._finalize_coordinates(coords_list, "Blocks")
    
    def parse_datalab_text(self, text):
        """Parse text từ Datalab (nếu không phải JSON)"""
        # Tìm các pattern tọa độ trong text
        coords_list = []
        
        lines = text.split('\n')
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            # Thử pattern 1: STT X Y
            match = re.search(r'^(\d+)\s+([\d,\.]+)\s+([\d,\.]+)', line)
            if match:
                stt = match.group(1)
                x = float(match.group(2).replace(',', '.'))
                y = float(match.group(3).replace(',', '.'))
                coords_list.append({'stt': stt, 'x': x, 'y': y})
                continue
            
            # Thử pattern 2: X Y (dùng line number làm STT)
            match = re.search(r'^([\d,\.]+)[\s,]+([\d,\.]+)', line)
            if match:
                x_str = match.group(1).replace(',', '.').replace(' ', '')
                y_str = match.group(2).replace(',', '.').replace(' ', '')
                try:
                    x = float(x_str)
                    y = float(y_str)
                    # Kiểm tra xem có phải tọa độ hợp lệ không
                    if abs(x) > 10 or abs(y) > 10:  # Tọa độ thường lớn
                        coords_list.append({'stt': str(line_num), 'x': x, 'y': y})
                except ValueError:
                    pass
        
        if not coords_list:
            raise Exception("Không tìm thấy tọa độ trong text! Đảm bảo format: STT X Y hoặc X Y")
        
        self._finalize_coordinates(coords_list, "Text")
    
    def _finalize_coordinates(self, coords_list, format_name):
        """Xử lý cuối cùng cho tọa độ đã parse"""
        if not coords_list:
                    raise Exception("Không tìm thấy tọa độ hợp lệ!")

        # Loại trùng
        seen = set()
        unique_coords = []
        for c in coords_list:
            if c['stt'] not in seen:
                seen.add(c['stt'])
                unique_coords.append(c)
        
        # Sắp xếp
        try:
            unique_coords.sort(key=lambda c: int(c['stt']))
        except:
            try:
                unique_coords.sort(key=lambda c: float(c.get('x', 0)))
            except:
                pass
        
        self.coordinates = unique_coords
        print(f"\n✅ Đã trích xuất {len(self.coordinates)} điểm tọa độ từ {format_name}!")
        
        # Hiển thị kết quả
        self.display_coordinates()
    
    def display_coordinates(self):
        """Hiển thị thông tin tọa độ đã parse"""
        if not self.coordinates:
            raise Exception("Không có dữ liệu!")
        
        self.status_label.config(text=f"✅ Đã parse {len(self.coordinates)} điểm từ Datalab")
    
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Chọn file dữ liệu",
            filetypes=[
                ("Excel", "*.xlsx *.xls"),
                ("CSV/TXT", "*.csv *.txt"),
                ("Tất cả", "*.*")
            ]
        )
        if filename:
            self.file_label.config(text=os.path.basename(filename))
            self.load_data(filename)
    def load_data(self, filename):
        try:
            self.coordinates = []
            self.status_label.config(text="Đang xử lý...")
            self.root.update()

            # ==================== EXCEL / CSV ====================
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.pdf')):
                messagebox.showinfo(
                    "Thông tin",
                    "Để xử lý PDF/ảnh, vui lòng:\n"
                    "1. Nhấn nút 'Mở Datalab Playground'\n"
                    "2. Upload PDF vào Datalab\n"
                    "3. Copy kết quả và paste vào ô 'Dán kết quả từ Datalab'\n"
                    "4. Nhấn 'Parse từ Datalab'"
                )
                return
            elif filename.endswith(('.xlsx', '.xls')):
                from openpyxl import load_workbook
                wb = load_workbook(filename, data_only=True)
                ws = wb.active
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if len(row) < 3: continue
                    try:
                        stt = str(row[0])
                        y = float(str(row[1]).replace(',', '.'))
                        x = float(str(row[2]).replace(',', '.'))
                        self.coordinates.append({'stt': stt, 'x': x, 'y': y})
                    except: continue
            else:
                import chardet
                with open(filename, 'rb') as f: raw = f.read()
                enc = chardet.detect(raw)['encoding'] or 'utf-8'
                with open(filename, 'r', encoding=enc, errors='ignore') as f:
                    for line in f:
                        line = line.strip()
                        if not line or any(x in line.lower() for x in ['hiệu', 'canh']): continue
                        p = line.split()
                        if len(p) < 3: continue
                        try:
                            stt = p[0]
                            y = float(p[1].replace(',', '.'))
                            x = float(p[2].replace(',', '.'))
                            self.coordinates.append({'stt': stt, 'x': x, 'y': y})
                        except: continue

            # ==================== HIỂN THỊ ====================
            if not self.coordinates:
                raise Exception("Không có dữ liệu!")

            self.status_label.config(text=f"Đã đọc {len(self.coordinates)} điểm")

        except Exception as e:
            messagebox.showerror("Lỗi", f"{str(e)}")
            self.status_label.config(text="Lỗi")
    def generate_script(self):
        import os
        if not self.coordinates:
            self.status_label.config(text="❌ Chưa có dữ liệu!")
            return
        
        os.makedirs(self.script_folder, exist_ok=True)
        
        layer = self.layer_name.get()
        color = self.color.get()
        
        # ========== TẠO FILE AUTOLISP (.lsp) ==========
        lsp_lines = []
        lsp_lines.append("; AutoLISP Script - Combined POLYLINE + POINT + TEXT\n")
        lsp_lines.append(f"; Tong so diem: {len(self.coordinates)}\n")
        lsp_lines.append("; Generated by CAD Automation Studio\n\n")
        
        # Định nghĩa hàm để vẽ
        lsp_lines.append("(defun c:combined ()\n")
        lsp_lines.append("  ; === TAO LAYER ===\n")
        lsp_lines.append(f'  (command "._-LAYER" "N" "{layer}" "C" "{color}" "{layer}" "S" "{layer}" "")\n')
        lsp_lines.append("\n")
        
        # 1. Vẽ POLYLINE
        lsp_lines.append("  ; === PHAN 1: VE POLYLINE ===\n")
        lsp_lines.append('  (command "._PLINE")\n')
        for coord in self.coordinates:
            lsp_lines.append(f'  (command "{coord["x"]},{coord["y"]}")\n')
        if self.close_poly.get():
            lsp_lines.append('  (command "C")\n')  # Đóng polyline
        lsp_lines.append("\n")
        
        # 2. Vẽ POINT
        lsp_lines.append("  ; === PHAN 2: VE DIEM ===\n")
        for coord in self.coordinates:
            lsp_lines.append(f'  (command "._POINT" "{coord["x"]},{coord["y"]}")\n')
        lsp_lines.append("\n")
        
        # 3. Vẽ TEXT
        lsp_lines.append("  ; === PHAN 3: VE TEXT ===\n")
        for coord in self.coordinates:
            # TEXT command: point, height, rotation, text
            lsp_lines.append(f'  (command "._TEXT" "{coord["x"]+0.5},{coord["y"]+0.5}" "2" "0" "{coord["stt"]}")\n')
        lsp_lines.append("\n")
        
        # 4. Zoom
        lsp_lines.append("  ; === ZOOM ===\n")
        lsp_lines.append('  (command "._ZOOM" "E")\n')
        lsp_lines.append('  (princ "\\n✅ Da ve xong: POLYLINE + POINT + TEXT")\n')
        lsp_lines.append("  (princ)\n")
        lsp_lines.append(")\n\n")
        
        # Tự động chạy hàm khi load file
        lsp_lines.append("; Tu dong chay khi load file\n")
        lsp_lines.append("(c:combined)\n")
        
        # Lưu file .lsp
        script_path = os.path.join(self.script_folder, "combined.lsp")
        lsp_content = "".join(lsp_lines)
        
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(lsp_content)
        
        # Cập nhật generated_scripts
        if not hasattr(self, "generated_scripts"):
            self.generated_scripts = []
        self.generated_scripts = [script_path]
        
        # Lưu nội dung
        self.script_content = lsp_content
        self.status_label.config(text=f"✅ Đã tạo script: {os.path.basename(script_path)}")
    def save_script(self):
        if not self.script_content:
            messagebox.showwarning("Cảnh báo", "Chưa có script! Vui lòng tạo script trước.")
            return
        filename = filedialog.asksaveasfilename(
            defaultextension=".scr",
            filetypes=[("Script files", "*.scr"), ("All files", "*.*")]
        )
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.script_content)
            self.script_path = filename
            self.status_label.config(text=f"💾 Đã lưu: {os.path.basename(filename)}")
            messagebox.showinfo("Thành công", f"Script đã được lưu:\n{filename}")
    def auto_draw_cad(self):
        import os, subprocess, time
        
        # Kiểm tra script content trước
        if not self.script_content:
            self.status_label.config(text="❌ Chưa có script!")
            return
        
        cad_exe = self.cad_exe
        if not os.path.exists(cad_exe):
            self.status_label.config(text=f"❌ Không tìm thấy AutoCAD tại: {cad_exe}")
            return
        
        # Đảm bảo script đã được lưu
        if not hasattr(self, "generated_scripts") or not self.generated_scripts:
            # Nếu chưa có file, tạo lại
            self.generate_script()
        
        script_path = self.generated_scripts[0] if self.generated_scripts else None
        if not script_path or not os.path.exists(script_path):
            messagebox.showerror("Lỗi", f"Không tìm thấy script file!")
            return
        
        self.status_label.config(text="⏳ Đang mở AutoCAD và chạy script...")
        self.root.update()
        
        try:
            self.status_label.config(text=f"▶️ Đang chạy: {os.path.basename(script_path)}")
            self.root.update()
            
            # Nếu là file .lsp, cần load bằng cách khác vì script .scr không chạy AutoLISP trực tiếp
            if script_path.endswith('.lsp'):
                # Tạo script .scr để load file .lsp bằng lệnh APPLOAD
                loader_script_path = script_path.replace('.lsp', '_loader.scr')
                # Đổi đường dẫn backslash thành forward slash cho AutoCAD
                lsp_path_cad = script_path.replace("\\", "/")
                
                # Tạo script với lệnh AutoLISP trong script (một số AutoCAD hỗ trợ)
                loader_content = f"; Load AutoLISP file\n"
                loader_content += f"; AutoCAD script co the chay AutoLISP trong mot so truong hop\n"
                loader_content += f"(load \"{lsp_path_cad}\")\n"
                loader_content += f"\n"
                
                with open(loader_script_path, "w", encoding="utf-8") as f:
                    f.write(loader_content)
                
                # Chạy loader script
                subprocess.Popen([cad_exe, "/b", loader_script_path], shell=True)
                
                msg = f"✅ Đã gửi AutoLISP file tới AutoCAD!\n\n"
                msg += f"File: {os.path.basename(script_path)}\n"
                msg += f"Đường dẫn: {script_path}\n\n"
                msg += f"⚠️ Lưu ý: Nếu không tự động chạy, vui lòng:\n\n"
                msg += f"1. Mở AutoCAD\n"
                msg += f"2. Gõ lệnh: APPLOAD\n"
                msg += f"3. Chọn file combined.lsp\n"
                msg += f"4. Bấm Load\n\n"
                msg += f"Hoặc gõ trực tiếp:\n"
                msg += f'(load "{lsp_path_cad}")\n\n'
                msg += f"File .lsp sẽ tự động chạy khi được load."
            
            # Đợi một chút để AutoCAD khởi động
            time.sleep(3)
            
            self.status_label.config(text="✅ Đã gửi script tới AutoCAD!")
            
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể mở AutoCAD:\n{str(e)}")
            self.status_label.config(text="❌ Lỗi khi chạy AutoCAD")
def main():
    root = tk.Tk()
    try:
        root.iconbitmap('icon.ico')
    except:
        pass
    app = CADAutomationApp(root)
    root.mainloop()
if __name__ == '__main__':
    main()