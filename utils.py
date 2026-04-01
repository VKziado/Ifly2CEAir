from datetime import datetime
import io
import msvcrt
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib
import winreg
import zipfile
import urllib.request
import threading
import tkinter as tk
from tkinter import ttk

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


from selenium.webdriver.remote.webdriver import WebDriver



DEFAULT_FORM_CONFIG = {
    "flightSchoolName": "GN-001", 
    "trainModel": "SL_FTD", 
    "M_ftdModel": "B737-800", 
    "M_ftdGrade": "5", 
    "M_trainIns": "四川龙昊", 
    "M_trainType": "T", 
    "M_approachType": ["AT_01"], 
    "M_meterTime": "01:00", 
    "M_dayLandTimes": "0", 
    "M_nightLandTimes": "0", 
    "M_teachTime": "00:00", 
    "M_firstFlyDate": "", 
    "M_trainStage": "", 
    "M_isPass": "", 
    "M_comment": "训练正常，操作规范。",
}

# 中文-代码映射
mapping = {
    "训练机型": {"单发陆地": "SL_FLY", "单发陆地-FTD/FFS": "SL_FTD", "多发陆地": "ML_FLY", "多发陆地-FTD/FFS": "ML_FTD", "高性能": "HPA_FLY", "高性能-FTD/FFS": "HPA_FTD"},
    "机型": {"TB-10": "AM_01", "TB-20": "AM_02", "CAP-10": "AM_03", "Beech58": "AM_04", "Beech76": "AM_05", "Decathlon 8KCAB": "AM_06", "C-152": "AM_07", "C-172": "AM_08", "172S": "AM_08",
           "PA-34": "AM_09", "PA-44": "AM_10", "DA-42": "AM_11", "DA-20": "AM_12", "DA-40": "AM_13", "Kingair C-90": "AM_14", "C-525 CJ1+": "AM_15", "SR-20": "AM_16",
           "TECNAM": "AM_17", "MA600": "AM_18", "C-525 M2": "AM_19", "其他机型": "AM_20"},
    "进近方式": {"目视": "目视（visual）", "目视Visual": "目视（visual）" },  # 这里实际选择用点击实现
    "仪表类型": {"真实仪表": "R", "模拟仪表": "S", "无": "无", "非仪表": "无"},
    "训练类型": {"日常训练": "T", "训练": "T", "检查/考试": "E", "检查": "E","机长训练": "T"},
    "起飞场站": {"ZULP": "重庆梁平机场"},
    "着陆场站": {"ZULP": "重庆梁平机场"},

    # 次数类，直接填数字字符串
    "日间着陆次数": None,       # 对应 name="dayLandTimes"
    "夜间着陆次数": None,       # 对应 name="nightLandTimes"

    # 时间类，格式 'YYYY-MM-DD hh:ii'
    "出发时刻": None,           # 对应 name="takeoffTime"
    "到达时刻": None,           # 对应 name="landingTime"
    
   

    # 时分下拉框：直接从 data 读取 "hh:mm" 再拆分
    "转场时间": None,           # id="transitionsTimeDiv"
    "特技时间": None,           # id="spicTimeDiv"
    "仪表时间": None,           # id="meterTimeDiv"
    "单飞时间": None,           # id="soloFlyTimeDiv"
    "带飞时间": None,           # id="instrTimeDiv"
    "昼间训练时间": None,       # id="dayTrainTimeDiv"

    "夜间训练时间": None,       # id="nightTrainTimeDiv"

     # 日期类，格式 'YYYY-MM-DD'
    "训练日期": None,           # 对应 name="trainingDate"
}



class DownloadDialog:
    def __init__(self, master, chrome_version, save_path=None):
        """
        master: Tk 根窗口
        chrome_version: Chrome 主版本号，用于拼接下载地址
        save_path: 保存路径，如果为空，默认 tools/chromedriver.exe
        """
        self.master = master
        self.chrome_version = chrome_version
        self.save_path = save_path or os.path.join("tools", "chromedriver.exe")

        self.window = tk.Toplevel(master)
        self.window.title("下载 ChromeDriver")
        self.window.geometry("400x120")
        self.window.resizable(False, False)

        ttk.Label(self.window, text=f"正在下载 ChromeDriver {chrome_version}...", font=("微软雅黑", 10)).pack(pady=10)

        self.progress_var = tk.DoubleVar()
        self.progressbar = ttk.Progressbar(self.window, variable=self.progress_var, maximum=100)
        self.progressbar.pack(fill="x", padx=20, pady=10)

        self.status_label = ttk.Label(self.window, text="")
        self.status_label.pack()

        # 开始下载线程
        threading.Thread(target=self.start_download, daemon=True).start()

    def start_download(self):
        try:
            tools_dir = os.path.dirname(self.save_path)

            # ❗ 先删除旧的 ChromeDriver 文件夹或旧 exe
            if os.path.exists(self.save_path):
                os.remove(self.save_path)

            for root_dir, dirs, files in os.walk(tools_dir):
                for d in dirs:
                    folder_path = os.path.join(root_dir, d)
                    shutil.rmtree(folder_path, ignore_errors=True)

            # 下载 zip
            download_url = f"https://storage.googleapis.com/chrome-for-testing-public/{self.chrome_version}/win64/chromedriver-win64.zip"
            zip_data = self.download_with_progress(download_url)
            if not zip_data:
                self.status_label.config(text="❌ 下载失败")
                return

            os.makedirs(tools_dir, exist_ok=True)

            # 解压 zip 到临时目录
            with zipfile.ZipFile(io.BytesIO(zip_data)) as zip_ref:
                zip_ref.extractall(tools_dir)

            # 找到解压出的 chromedriver.exe
            exe_path = None
            for root_dir, dirs, files in os.walk(tools_dir):
                if "chromedriver.exe" in files:
                    exe_path = os.path.join(root_dir, "chromedriver.exe")
                    break

            if not exe_path:
                self.status_label.config(text="❌ 未找到 chromedriver.exe")
                return

            # 移动 exe 到目标位置
            shutil.move(exe_path, self.save_path)

            # 删除临时解压的文件夹
            for root_dir, dirs, files in os.walk(tools_dir):
                for d in dirs:
                    folder_path = os.path.join(root_dir, d)
                    if os.path.exists(folder_path) and folder_path != os.path.dirname(self.save_path):
                        shutil.rmtree(folder_path, ignore_errors=True)

            self.status_label.config(text="✅ 下载完成")
            self.progress_var.set(100)

        except Exception as e:
            self.status_label.config(text=f"❌ 下载异常: {e}")

    def download_with_progress(self, url, timeout_no_progress=10):
        try:
            with urllib.request.urlopen(url) as response:
                total_size = int(response.getheader('Content-Length', 0))
                downloaded = 0
                start_time = time.time()
                last_progress_time = start_time
                chunk_size = 8192
                data = b""

                while True:
                    chunk = response.read(chunk_size)
                    now = time.time()
                    if not chunk:
                        break

                    if len(chunk) > 0:
                        last_progress_time = now

                    if now - last_progress_time > timeout_no_progress:
                        self.status_label.config(text="❌ 下载超时")
                        return None

                    data += chunk
                    downloaded += len(chunk)
                    percent = (downloaded / total_size * 100) if total_size else 0
                    self.progress_var.set(percent)
                    self.window.update_idletasks()

                return data

        except Exception as e:
            self.status_label.config(text=f"❌ 下载异常: {e}")
            return None



def is_debug_browser_connected(host="127.0.0.1", port=9222, timeout=2):
    """
    检测 Chrome 是否已开启调试模式并可连接

    返回:
        True  -> 已连接
        False -> 未连接
    """
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except:
        return False

def download_with_progress(url, progress_var=None, status_label=None, timeout_no_progress=10):
    """
    下载文件并通过 progress_var 更新进度条，status_label 更新状态
    """
    try:
        with urllib.request.urlopen(url) as response:
            total_size = int(response.getheader('Content-Length', 0))
            downloaded = 0
            start_time = time.time()
            last_progress_time = start_time

            chunk_size = 8192
            data = b""

            while True:
                chunk = response.read(chunk_size)
                now = time.time()

                if not chunk:
                    break

                if len(chunk) > 0:
                    last_progress_time = now

                if now - last_progress_time > timeout_no_progress:
                    if status_label:
                        status_label.config(text="❌ 下载超时")
                    return None

                data += chunk
                downloaded += len(chunk)

                percent = (downloaded / total_size * 100) if total_size else 0

                # 更新进度条
                if progress_var:
                    progress_var.set(percent)

                # 更新状态文字（可选显示速度/剩余时间）
                if status_label:
                    elapsed = now - start_time
                    speed = downloaded / elapsed if elapsed > 0 else 0
                    remaining = (total_size - downloaded) / speed if speed > 0 else 0

                    def fmt(size):
                        for unit in ['B', 'KB', 'MB', 'GB']:
                            if size < 1024:
                                return f"{size:.2f}{unit}"
                            size /= 1024
                        return f"{size:.2f}TB"

                    status_label.config(
                        text=f"📦 {percent:.2f}% | {fmt(downloaded)}/{fmt(total_size)} | ⚡ {fmt(speed)}/s | ⏳ {remaining:.1f}s"
                    )

                # 强制刷新 GUI
                if progress_var or status_label:
                    status_label.update_idletasks() if status_label else None

            # 完成
            if progress_var:
                progress_var.set(100)
            if status_label:
                status_label.config(text="✅ 下载完成")
            return data

    except Exception as e:
        if status_label:
            status_label.config(text=f"❌ 下载异常: {e}")
        return None

def download_and_replace_chromedriver(master, chrome_version):
    """使用 Chrome for Testing 官方源下载对应版本 ChromeDriver，弹窗显示进度"""
    try:
        dlg = DownloadDialog(master, chrome_version)
        master.wait_window(dlg.window)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        tools_dir = os.path.join(base_dir, "tools")
        extracted_path = os.path.join(tools_dir, "chromedriver-win64", "chromedriver.exe")
        target_path = os.path.join(tools_dir, "chromedriver.exe")

        if not os.path.exists(extracted_path):
            print("❌ ChromeDriver 下载或解压失败")
            return False

        if os.path.exists(target_path):
            os.remove(target_path)

        shutil.move(extracted_path, target_path)
        shutil.rmtree(os.path.join(tools_dir, "chromedriver-win64"), ignore_errors=True)

        print("✅ ChromeDriver 已更新到 tools/chromedriver.exe")
        return True

    except Exception as e:
        print(f"❌ 自动下载失败: {e}")
        return False

    except Exception as e:
        print(f"❌ 自动下载失败: {e}")
        return False

def get_chrome_version_from_registry():
    reg_paths = [
        (winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Google\Chrome\BLBeacon"),
    ]

    for root, path in reg_paths:
        try:
            key = winreg.OpenKey(root, path)
            version, _ = winreg.QueryValueEx(key, "version")
            winreg.CloseKey(key)
            if version:
                return version
        except FileNotFoundError:
            continue
        except Exception:
            continue

    return None


def check_chrome_and_driver(master=None):
    """
    检测 Chrome 和 ChromeDriver 版本，如果未安装或版本不匹配可弹窗下载
    master: Tk 根窗口对象，用于弹窗下载
    """
    print("=" * 50)
    print("🔍 正在检测环境依赖...")
    print("-" * 50)

    # 1️⃣ 获取 Chrome 版本（注册表）
    chrome_version = get_chrome_version_from_registry()

    if not chrome_version:
        print("❌ 无法获取 Chrome 版本")
        print("=" * 50)
        return False, None, None

    print(f"✅ Chrome版本: {chrome_version}")

    # 先获取 tools 文件夹路径
    tools_dir = get_resource_path("tools")

    # 如果不存在就创建
    if not os.path.exists(tools_dir):
        os.makedirs(tools_dir)

    # 2️⃣ 获取 ChromeDriver 路径
    chromedriver_path = get_resource_path(os.path.join("tools", "chromedriver.exe"))

    # ❗ ChromeDriver 不存在 → 弹窗下载
    if not os.path.exists(chromedriver_path):
        print(f"❌ 未找到 ChromeDriver: {chromedriver_path}")
        print("=" * 50)

        if master:
            print("⚠️ 弹窗下载 ChromeDriver...")
            DownloadDialog(master, chrome_version, save_path=chromedriver_path)
            

        else:
            print("❌ ChromeDriver 不存在且未传入 root，无法弹窗下载")
        
        print("=" * 50)
        return False, chrome_version, None

    # 3️⃣ 获取现有 ChromeDriver 版本
    try:
        result = subprocess.run(
            [chromedriver_path, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        output = (result.stdout + result.stderr).strip()
        match = re.search(r'(\d+\.\d+\.\d+\.\d+)', output)
        if not match:
            print("❌ 无法解析 ChromeDriver 版本")
            print("=" * 50)
            return False, chrome_version, None
        driver_version = match.group(1)
    except Exception as e:
        print(f"❌ 获取 ChromeDriver 版本失败: {e}")
        print("=" * 50)
        return False, chrome_version, None

    print(f"✅ ChromeDriver版本: {driver_version}")

    # 4️⃣ 主版本号对比
    chrome_major = chrome_version.split('.')[0]
    driver_major = driver_version.split('.')[0]

    if chrome_major != driver_major:
        print("⚠️ 版本不匹配")
        print(f"Chrome: {chrome_major}  Driver: {driver_major}")

        if master:
            print("⚠️ 弹窗自动更新 ChromeDriver...")
            DownloadDialog(master, chrome_version, save_path=chromedriver_path)
        else:
            print("❌ 版本不匹配且未传入 root，无法弹窗更新")

        print("=" * 50)
        return False, chrome_version, driver_version

    print("✅ 版本匹配")
    print("=" * 50)
    return True, chrome_version, driver_version

def get_window_handle_by_keyword(driver, keyword: str):
    """
    根据标题或 URL 中的关键词，返回匹配的窗口句柄。
    如果找不到返回 None。
    """
    for handle in driver.window_handles:
        driver.switch_to.window(handle)
        title = driver.title
        url = driver.current_url
        if keyword in title or keyword in url:
            return handle
    return None


def get_resource_path(relative_path):
    """获取资源文件的绝对路径，兼容PyInstaller打包"""
    if getattr(sys, 'frozen', False):
        # 如果是打包后的 exe，资源在临时解压目录 sys._MEIPASS 中
        base_path = os.path.dirname(sys.executable)  # exe 所在目录
    else:
        # 如果是开发环境，资源在当前脚本所在目录
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


    

def is_debug_port_open(host='127.0.0.1', port=9222):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)  # 2秒超时
    try:
        s.connect((host, port))
        s.close()
        return True
    except:
        return False

def wait_for_user():
    print("按回车重试，按 ESC 退出...")
    while True:
        key = msvcrt.getch()
        if key == b'\r':  # 回车
            return True
        elif key == b'\x1b':  # ESC
            print("程序已退出。")
            sys.exit(0)

def get_driver():
    try:
        options = webdriver.ChromeOptions()
        options.add_argument('--log-level=3')
        options.debugger_address = "127.0.0.1:9222"
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

        # 👉 获取 Chrome 路径
        def get_chrome_path():
            import winreg

            paths = [
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
            ]

            for path in paths:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path)
                    value, _ = winreg.QueryValueEx(key, None)
                    winreg.CloseKey(key)
                    return value
                except:
                    continue

            return "chrome.exe"

        chrome_path = get_chrome_path()

        # 👉 用户数据目录
        user_data_dir = os.path.join(os.getcwd(), "chrome_profile")
        os.makedirs(user_data_dir, exist_ok=True)

        print("正在启动 Chrome（调试模式）...")

        subprocess.Popen([
            chrome_path,
            "--remote-debugging-port=9222",
            f'--user-data-dir={user_data_dir}'
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 👉 等待启动
        for _ in range(10):
            time.sleep(1)
            if is_debug_port_open():
                break
        else:
            raise Exception("Chrome 启动超时")

        chromedriver_path = get_resource_path("tools/chromedriver.exe")

        if not os.path.exists(chromedriver_path):
            raise Exception("chromedriver 不存在")

        service = Service(executable_path=chromedriver_path)
        driver = webdriver.Chrome(service=service, options=options)

        return driver

    except Exception:
        print("请检测环境")
        return None

def get_existing_driver():
    """
    连接到已开启调试模式的 Chrome，不会启动新浏览器

    返回:
        driver 或 None
    """
    try:
       

        # ===== 配置连接 =====
        options = webdriver.ChromeOptions()
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

        chromedriver_path = get_resource_path("tools/chromedriver.exe")
        service = Service(executable_path=chromedriver_path)

        # ===== 连接现有浏览器 =====
        driver = webdriver.Chrome(service=service, options=options)

        return driver

    except WebDriverException as e:
        print("❌ 连接浏览器失败，请检测环境")
        print(e)
        return None
    except Exception as e:
        print("❌ 未知错误，请检测环境")
        print(e)
        return None


def check_target_pages(driver):
    """
    检测是否已打开 iFly 和 东航雏鹰 页面

    返回:
        (found_ifly, found_ceair)
    """
    try:
        found_ifly = False
        found_ceair = False

        for handle in driver.window_handles:
            driver.switch_to.window(handle)
            try:
                current_url = driver.current_url

                if "fms.ifly.top" in current_url:
                    found_ifly = True
                elif "pilot.ceair.com" in current_url:
                    found_ceair = True

            except:
                continue

        return found_ifly, found_ceair

    except Exception:
        return False, False


def parse_timeline_on_page(driver):
    """
    从当前浏览器页面的 .layui-timeline 元素中解析训练记录。
    """
    records = []
    try:
        # 等待页面加载，确保时间线元素出现
        print("⏳ 正在从网页加载数据...")

        print("⏳ 正在等待 'FTD记录' 页面加载...")
        # 等待页面加载，直到标题包含 "FTD记录"
        WebDriverWait(driver, 10).until(lambda d: "FTD记录" in d.title)

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "layui-timeline"))
        )
        
        # 找到所有时间线项目
        timeline_items = driver.find_elements(By.CLASS_NAME, "layui-timeline-item")
        
        for item in timeline_items:
            record = {}
            
            # 提取日期
            try:
                # 查找包含日期的 h3 标签
                title_elem = item.find_element(By.CLASS_NAME, "layui-timeline-title")
                title_text = title_elem.text
                
                
                # 使用正则表达式从 "2026年03月16日" 提取年、月、日
                date_match = re.search(r'(\d{4})年(\d{2})月(\d{2})日', title_text)
                if date_match:
                    record['raw_year'] = date_match.group(1)
                    record['raw_month'] = date_match.group(2)
                    record['raw_day'] = date_match.group(3)
                else:
                    print(f"  ❌ 未能从 '{title_text}' 中解析出日期，跳过此项。")
                    continue
                    
            except:
                # 如果找不到日期标题，则跳过此项
                continue
            
            # 提取详细信息列表
            detail_items = item.find_elements(By.TAG_NAME, "li")
            
            for detail in detail_items:
                text = detail.text
                
                if '开始~结束时间' in text:
                    # 从 "[03-16 17:45 ~ 03-16 18:45]" 中提取时间
                    time_match = re.search(r'\[(.*?)\s*~\s*(.*?)\]', text, re.DOTALL)
                    if time_match:
                        record['raw_start'] = time_match.group(1).strip()
                        record['raw_end'] = time_match.group(2).strip()
                
                elif '飞行模拟设备' in text:
                    # 从 "飞行模拟设备：<span>FSD-523</span>" 中提取设备名称
                    device_raw = text.replace('飞行模拟设备：', '').strip()
                    # 假设设备名是第一个单词
                    record['device'] = device_raw.split(' ')[0]
                
                elif '总时长' in text:
                    # 从 "总时长：01:00" 中提取时长
                    duration_match = re.search(r'(\d{1,2}:\d{2})', text)
                    if duration_match:
                        duration_hhmm = duration_match.group(1)
                        # 确保小时是两位数
                        parts = duration_hhmm.split(':')
                        record['duration_hhmm'] = f"{int(parts[0]):02d}:{parts[1]}"

            # 只有当记录包含必要的日期和时间信息时，才将其加入列表
            if 'raw_start' in record and 'raw_end' in record:
                records.append(record)
    
    except Exception as e:
        print(f"❌ 解析网页数据时出错: {e}")
    
    print(f"✅ 成功从网页解析到 {len(records)} 条未确认的训练记录。")
    return records


def set_bootstrap_date(driver, input_name, date_str):

    """
    设置 Bootstrap Datepicker 日期控件的值并触发必要事件
    :param driver: Selenium WebDriver 实例
    :param input_name: 表单 input 的 name，如 "takeoffTime"
    :param date_str: 日期字符串，格式 "YYYY-MM-DD"
    """
    try:
        input_elem = driver.find_element(By.NAME, input_name)
        
        # 去掉 readonly
        driver.execute_script("arguments[0].removeAttribute('readonly')", input_elem)
        
        # 设置 value 并触发 change/input 事件
        script = '''
        var input = arguments[0];
        input.value = arguments[1];
        input.setAttribute("value", arguments[1]);
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        '''
        driver.execute_script(script, input_elem, date_str)

        print(f"{input_name} 设置成功: {date_str}")
        
    except Exception as e:
        print(f"{input_name} 设置失败: {e}")

def parse_ifly_html(file_path):
    records = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        soup = BeautifulSoup(html_content, 'html.parser')
        timeline_items = soup.find_all('li', class_='layui-timeline-item')
        
        for item in timeline_items:
            record = {}
            title_tag = item.find('h3', class_='layui-timeline-title')
            if title_tag:
                title_text = title_tag.get_text(strip=True)
                date_match = re.search(r'(\d{4})年(\d{2})月(\d{2})日', title_text)
                if date_match:
                    record['raw_year'] = date_match.group(1)
                    record['raw_month'] = date_match.group(2)
                    record['raw_day'] = date_match.group(3)
            
            details = item.find_all('li')
            for detail in details:
                text = detail.get_text(strip=True)
                if '开始~结束时间' in text:
                    time_match = re.search(r'\[(.*?)\s*~\s*(.*?)\]', text, re.DOTALL)
                    if time_match:
                        record['raw_start'] = time_match.group(1).strip()
                        record['raw_end'] = time_match.group(2).strip()
                elif '飞行模拟设备' in text:
                    device_raw = text.replace('飞行模拟设备：', '')
                    record['device'] = device_raw.split(' ')[0]
                elif '总时长' in text:
                    duration_match = re.search(r'(\d{1,2}:\d{2})', text)
                    if duration_match:
                        duration_hhmm = duration_match.group(1)
                        parts = duration_hhmm.split(':')
                        record['duration_hhmm'] = f"{int(parts[0]):02d}:{parts[1]}"
            records.append(record)
    except Exception as e:
        print(f"解析错误: {e}")
    return records

def convert_raw_time(raw_time_str, year_str):
    if not raw_time_str or len(raw_time_str) < 11: return ""
    try:
        dt_str = f"{year_str}-{raw_time_str}"
        dt = datetime.strptime(dt_str, '%Y-%m-%d %H:%M')
        return dt.strftime('%Y-%m-%d %H:%M')
    except: return raw_time_str

def transform_to_form_data(raw_records):
    form_data_vector = []
    for rec in raw_records:
        year = rec.get('raw_year', str(datetime.now().year))
        form_item = DEFAULT_FORM_CONFIG.copy()
        form_item['trainingDate'] = f"{year}-{rec.get('raw_month', '01')}-{rec.get('raw_day', '01')}"
        form_item['M_takeoffTime'] = convert_raw_time(rec.get('raw_start'), year)
        form_item['M_landingTime'] = convert_raw_time(rec.get('raw_end'), year)
        
        
        # 修改后的逻辑：如果类型是 SL_FTD，model 应该为 C-172
        if form_item['trainModel'] == "SL_FTD":
            form_item['M_ftdModel'] = "C-172"
        elif form_item['trainModel'] == "ML_FTD":
            form_item['M_ftdModel'] = "DA42"
        # 否则，如果 ifly 文件中有 device 信息，则用它覆盖默认值
        elif 'device' in rec and rec['device']:
            form_item['M_ftdModel'] = rec['device']
        
        if 'duration_hhmm' in rec:
            form_item['M_trainTime'] = rec['duration_hhmm']
            if form_item['M_meterTime'] == "01:00": form_item['M_meterTime'] = rec['duration_hhmm']
        form_data_vector.append(form_item)
    return form_data_vector

