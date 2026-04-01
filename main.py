import utils
import FSD
import FLY
from ui import create_ui

driver = None  # 全局浏览器对象
real_records = None

# ===== 环境检测 =====
def check_env(root):
    print("执行环境检测...")

    # ❗ 传入 root，让下载可以弹窗
    is_ok, chrome_ver, driver_ver = utils.check_chrome_and_driver(master=root)

    if not is_ok:
        print("❌ 环境检测未通过")
        return

    print("✅ 环境检测通过")
    print(f"Chrome: {chrome_ver}")
    print(f"Driver: {driver_ver}")


# ===== 浏览器操作 =====
def open_browser():
    global driver
    driver = utils.get_driver()

    if driver:
        print("✅ 浏览器已连接")
    else:
        print("❌ 浏览器启动失败")


# ===== 模拟机操作 =====
def read_simulator():
    global driver
    if utils.is_debug_browser_connected():
        print("✅ 已连接调试浏览器")
        driver = utils.get_existing_driver()
    else:
        print("❌ 未连接调试浏览器")
        return
    
    if not driver:
        print("❌ 请先打开浏览器")
        return

    records = FSD.read_simulator_records(driver)
    if records:
        print("✅ 已加载数据")
        FSD.start_fill(records, driver)
    else:
        print("❌ 读取失败或无数据")


# ===== 真机操作 =====
def connect_real_browser():
    global driver
    if utils.is_debug_browser_connected():
        print("✅ 已连接调试浏览器")
        driver = utils.get_existing_driver()
    else:
        print("❌ 未连接调试浏览器")
        return
    
    if not driver:
        print("❌ 请先打开浏览器")
        return

def real_read():
    global real_records
    if utils.is_debug_browser_connected():
        print("✅ 已连接调试浏览器")
        driver = utils.get_existing_driver()
    else:
        print("❌ 未连接调试浏览器")
        return
    
    if not driver:
        print("❌ 请先打开浏览器")
        return

    records = FLY.read_iFly(driver)
    if not records:
        print("❌ 未读取到数据")
        return

    real_records = records  


def real_input():
    global real_records
    if utils.is_debug_browser_connected():
        driver = utils.get_existing_driver()

    if not driver:
        print("❌ 请先点击【打开浏览器】")
        return
    if not real_records:
        print("❌ 请先点击【读取】")
        return
    
    FLY.fill_form(real_records, driver)


# ===== 主程序入口 =====
if __name__ == "__main__":

    # ⚡ 包装函数，把 root 传进去
    def check_env_wrapper(root):
        check_env(root)

    def open_browser_wrapper():
        open_browser()

    def read_record_wrapper():
        read_simulator()

    # 把函数传进 UI
    root = create_ui(
        check_env_callback=check_env_wrapper,
        open_browser_callback=open_browser_wrapper,
        read_record_callback=read_record_wrapper,
        input_record_callback=FSD.fill_current,   # 录入
        skip_callback=FSD.next_record,            # 下一条
        next_callback=FSD.prev_record,            # 上一条
        connect_browser_callback=connect_real_browser,
        real_read_callback=real_read,
        real_input_callback=real_input
    )

    root.mainloop()