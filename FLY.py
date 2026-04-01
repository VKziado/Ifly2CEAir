import time


from utils import get_window_handle_by_keyword
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select

import re


			
# 中文-代码映射
mapping = {
    "训练机型": {"单发陆地": "SL_FLY", "单发陆地-FTD/FFS": "SL_FTD", "多发陆地": "ML_FLY", "多发陆地-FTD/FFS": "ML_FTD", "高性能": "HPA_FLY", "高性能-FTD/FFS": "HPA_FTD"},
    "机型": {"TB-10": "AM_01", "TB-20": "AM_02", "CAP-10": "AM_03", "Beech58": "AM_04", "Beech76": "AM_05", "Decathlon 8KCAB": "AM_06", "C-152": "AM_07", "C-172": "AM_08", "172S": "AM_08",
           "PA-34": "AM_09", "PA-44": "AM_10", "DA-42": "AM_11", "DA-20": "AM_12", "DA-40": "AM_13", "Kingair C-90": "AM_14", "C-525 CJ1+": "AM_15", "SR-20": "AM_16",
           "TECNAM": "AM_17","P2006T": "AM_17", "DA42NG": "AM_17",  "MA600": "AM_18", "C-525 M2": "AM_19", "其他机型": "AM_20"},
    "进近方式": {"目视": "目视（visual）", "目视Visual": "目视（visual）" },  # 这里实际选择用点击实现
    "仪表类型": {"真实仪表": "R", "模拟仪表": "S", "无": "无", "非仪表": "无"},
    "训练类型": {"训练 / 带飞":"T","日常训练": "T", "训练": "T", "检查 / 带飞": "T", "检查": "T","训练 / 机长训练": "T","考试 / 带飞":"E"},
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

def read_iFly(driver):
    

    wait = WebDriverWait(driver, 5)

    print(f"当前页面标题: {driver.title}")

    # # ✅ 直接检查页面（不再阻塞）
    # if "飞行记录 - 详情" not in driver.title:
    #     print("❌ 请先打开飞行记录详情页")
    #     return None

    try:
        # 切换窗口
        handle = get_window_handle_by_keyword(driver, "fms.ifly.top")
        driver.switch_to.window(handle)
    except Exception as e:
        print(f"❌ 切换窗口失败: {e}")
        return None

    # 等待详情区域
    try:
        details_div = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.details"))
        )
    except:
        print("❌ 未找到详情页面")
        return None

    # ==========================================
    # 解析数据
    # ==========================================
    dd_elements = details_div.find_elements(By.TAG_NAME, "dd")

    data = {}
    for dd in dd_elements:
        try:
            title_span = dd.find_element(By.CSS_SELECTOR, "span.title")
            title = title_span.text.strip().rstrip("：")

            full_text = dd.text.strip()
            idx = full_text.find(title)
            value = full_text[idx + len(title):].lstrip("：: \n") if idx != -1 else ""

            data[title] = value
        except:
            continue

    # ==========================================
    # 数据整理
    # ==========================================

    # 训练机型
    training_plane = "单发陆地"

    # 机型 + 机号
    plane_raw = next((v for k, v in data.items() if "机型" in k and "机号" in k), "")
    plane_type, plane_number = "", ""

    if plane_raw:
        parts = re.split(r"[／/]", plane_raw)
        if len(parts) >= 2:
            plane_type = parts[0].strip()
            plane_number = parts[1].strip()
        else:
            plane_type = plane_raw.strip()

    # ==========================================
    # 根据机型判断训练机型
    # ==========================================
    single_engine_types = {"172S", "DA40"}
    multi_engine_types = {"DA42NG", "P2006T"}

    if plane_type.upper() in single_engine_types:
        training_plane = "单发陆地"
    elif plane_type.upper() in multi_engine_types:
        training_plane = "多发陆地"

    # 教员
    instructor_name = "".join(re.findall(r"[\u4e00-\u9fa5]", data.get("教员", "")))

    # 时间处理函数
    def time_to_min(t):
        try:
            h, m = map(int, t.split(":"))
            return h * 60 + m
        except:
            return 0

    def min_to_time(m):
        return f"{m//60:02d}:{m%60:02d}"

    # 昼夜时间
    duration_raw = data.get("昼 / 夜时长", "")
    day_duration, night_duration = ("00:00", "00:00")
    if "/" in duration_raw:
        d, n = duration_raw.split("/")
        day_duration, night_duration = d.strip(), n.strip()

    total_time = min_to_time(time_to_min(day_duration) + time_to_min(night_duration))

    # 飞行类型
    training_type_raw = data.get("飞行类型", "")
    is_solo = "单飞" in training_type_raw
    is_instructor = "带飞" in training_type_raw
    is_captain = "机长训练" in training_type_raw
    is_spic = "SPIC" in training_type_raw.upper()

    if is_captain:
        solo_time = total_time
        captain_time = total_time
        instructor_time = "00:00"
    elif is_solo:
        solo_time = total_time
        instructor_time = "00:00"
        captain_time = "00:00"
    elif is_instructor:
        solo_time = "00:00"
        instructor_time = total_time
        captain_time = "00:00"
    else:
        solo_time = instructor_time = captain_time = "00:00"

    spic_time = "00:00"
    if is_spic:
        spic_time = total_time

    # 起降机场
    airport_raw = data.get("起飞~降落机场", "")
    airport_start, airport_end = ("", "")
    if "~" in airport_raw:
        a, b = airport_raw.split("~")
        airport_start, airport_end = a.strip(), b.strip()

    # 起降时间
    time_raw = data.get("出发~到达时间", "")
    start_time, end_time = ("", "")
    if "~" in time_raw:
        s, e = time_raw.split("~")
        start_time, end_time = s.strip(), e.strip()

    # 起落次数
    landing_raw = data.get("昼 / 夜起落", "")
    day_landings, night_landings = ("0", "0")
    if "/" in landing_raw:
        d, n = landing_raw.split("/")
        day_landings, night_landings = d.strip(), n.strip()

    # 仪表/转场
    instrument_time, transit_time, stunt_time = ("00:00", "00:00", "00:00")
    parts = data.get("仪表/转场/螺旋:", "").split("/")
    if len(parts) == 3:
        instrument_time, transit_time, stunt_time = [p.strip() for p in parts]

    # ==========================================
    # ✅ 返回结构化数据（关键！！）
    # ==========================================
    result = {
        "training_plane": training_plane,
        "plane_type": plane_type,
        "plane_number": plane_number,
        "instructor_name": instructor_name,
        "approach": data.get("进近方式", ""),
        "instrument_type": data.get("模拟/真实仪表", ""),
        "training_type": training_type_raw,
        "airport_start": airport_start,
        "airport_end": airport_end,
        "start_time": start_time,
        "end_time": end_time,
        "training_date": data.get("飞行日期", ""),
        "day_landings": day_landings,
        "night_landings": night_landings,
        "day_duration": day_duration,
        "night_duration": night_duration,
        "solo_time": solo_time,
        "instructor_time": instructor_time,
        "captain_time": captain_time,
        "instrument_time": instrument_time,
        "spic_time":spic_time,
        "transit_time": transit_time,
        "stunt_time": stunt_time,
        "remark": "正常训练"
    }

    print(f"""当前记录：
    训练机型：{result['training_plane']}
    机型：{result['plane_type']}
    航空器登记号：{result['plane_number']}
    教员姓名：{result['instructor_name']}
    进近方式：{result['approach']}
    仪表类型：{result['instrument_type']}
    训练类型：{result['training_type']}

    起飞机场：{result['airport_start']}
    降落机场：{result['airport_end']}

    出发时间：{result['start_time']}
    到达时间：{result['end_time']}
    训练日期：{result['training_date']}

    日间着陆次数：{result['day_landings']}
    夜间着陆次数：{result['night_landings']}

    昼间训练时间：{result['day_duration']}
    夜间训练时间：{result['night_duration']}

    单飞时间：{result['solo_time']}
    带飞时间：{result['instructor_time']}
    机长时间：{result['captain_time']}
    SPIC时间：{result['spic_time']}

    仪表时间：{result['instrument_time']}
    转场时间：{result['transit_time']}
    特技时间：{result['stunt_time']}

    备注：{result['remark']}
    """)
    print("=========================================")

    return result


def fill_form(data, driver):
    
    
    handle = get_window_handle_by_keyword(driver, "pilot.ceair.com")          
    driver.switch_to.window(handle)

    # 检查title是否为 训练任务上报
    try:
        WebDriverWait(driver, 10).until(EC.title_contains("训练任务上报"))
        # print("成功跳转到训练任务上报页面")
    except Exception as e:
        print("跳转到训练任务上报页面失败:", e)
        driver.quit()
        return
    
    # 等待页面加载
    #time.sleep(3)

    # 检查标题并点击加号按钮
    if "训练任务上报履历" in driver.title:
        button = driver.find_element(By.XPATH, "//button[@class='contTextCls' and contains(@onclick, 'newAndEdit')]")
        button.click()
        # print("已点击加号按钮")
    
    
    wait = WebDriverWait(driver, 10)

    
    # 训练日期 trainingDate
    try:
        val = data.get("training_date", "")
        training_input = driver.find_element(By.NAME, "trainingDate")
        driver.execute_script("arguments[0].removeAttribute('readonly')", training_input)
        driver.execute_script("""
            arguments[0].value = arguments[1];
            arguments[0].setAttribute('value', arguments[1]);
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        """, training_input, val)
        # print(f"训练日期设置成功: {val}")
    except Exception as e:
        print(f"训练日期输入失败: {e}")


    # 训练机型 select，页面名称可能是trainModel或trainType，注意确认
    train_model_name = "trainModel" if driver.find_elements(By.NAME, "trainModel") else "trainType"
    try:
        train_model_select = Select(wait.until(EC.presence_of_element_located((By.NAME, train_model_name))))
        train_model_value = mapping["训练机型"].get(data.get("training_plane"), "")
        if train_model_value:
            train_model_select.select_by_value(train_model_value)
    except Exception as e:
        print(f"训练机型选择失败: {e}")

    # 机型 select
    try:
        ac_type_select = Select(wait.until(EC.presence_of_element_located((By.NAME, "acTypeCode"))))
        ac_type_value = mapping["机型"].get(data.get("plane_type"), "")
        if ac_type_value:
            ac_type_select.select_by_value(ac_type_value)
    except Exception as e:
        print(f"机型选择失败: {e}")

    # 教员姓名 input
    try:
        instructor_input = wait.until(EC.presence_of_element_located((By.NAME, "instructorName")))
        instructor_input.clear()
        instructor_input.send_keys(data.get("instructor_name", ""))
    except Exception as e:
        print(f"教员姓名输入失败: {e}")

    # 航空器登记号 input
    try:
        sn_fly_input = wait.until(EC.presence_of_element_located((By.NAME, "snFly")))
        sn_fly_input.clear()
        sn_fly_input.send_keys(data.get("plane_number", ""))
    except Exception as e:
        print(f"航空器登记号输入失败: {e}")

    # 进近方式 - 点击下拉展开，再选择对应项
    # 进近方式（多选）
    try:
        dropdown_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-toggle='dropdown']")))
        dropdown_button.click()
        time.sleep(0.5)

        raw_value = data.get("approach", "").strip()
        if raw_value:
            raw_values = [x.strip() for x in raw_value.split(",")]
            for rv in raw_values:
                mapped_value = mapping.get("进近方式", {}).get(rv, rv)
                option_xpath = f"//span[@class='text' and normalize-space(text())='{mapped_value}']/ancestor::a[1]"
                option_element = wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath)))
                option_element.click()
        # 点击空白处收起下拉
        body = driver.find_element(By.TAG_NAME, "body")
        ActionChains(driver).move_to_element_with_offset(body, 0, 0).click().perform()
    except Exception as e:
        print(f"进近方式选择失败: {e}")

    # 仪表类型 select
    try:
        meter_type_select = Select(wait.until(EC.presence_of_element_located((By.NAME, "meterType"))))
        meter_value = mapping["仪表类型"].get(data.get("instrument_type"), "")
        if meter_value:
            meter_type_select.select_by_value(meter_value)
    except Exception as e:
        print(f"仪表类型选择失败: {e}")

    # 训练类型 select
    try:
        train_type_select = Select(wait.until(EC.presence_of_element_located((By.NAME, "trainType"))))
        train_type_value = mapping["训练类型"].get(data.get("training_type"), "")
        if train_type_value:
            train_type_select.select_by_value(train_type_value)
    except Exception as e:
        print(f"训练类型选择失败: {e}")

    # 起飞场站 input
    try:
        takeoff_input = wait.until(EC.presence_of_element_located((By.NAME, "takeoffStation")))
        takeoff_input.clear()
        raw_value = data.get("airport_start", "").strip()
        mapped_value = mapping.get("起飞场站", {}).get(raw_value, raw_value)  
        takeoff_input.send_keys(mapped_value)
    except Exception as e:
        print(f"起飞场站输入失败: {e}")

    # 着陆场站 input
    try:
        landing_input = wait.until(EC.presence_of_element_located((By.NAME, "landingStation")))
        landing_input.clear()
        raw_value = data.get("airport_end", "").strip()
        mapped_value = mapping.get("着陆场站", {}).get(raw_value, raw_value)  
        landing_input.send_keys(mapped_value)
    except Exception as e:
        print(f"着陆场站输入失败: {e}")



     # 日间着陆次数 dayLandTimes
    try:
        val = data.get("day_landings", "0")
        day_land_input = driver.find_element(By.NAME, "dayLandTimes")
        day_land_input.clear()
        day_land_input.send_keys(val)
    except Exception as e:
        print(f"日间着陆次数输入失败: {e}")

    # 夜间着陆次数 nightLandTimes
    try:
        val = data.get("night_landings", "0")
        night_land_input = driver.find_element(By.NAME, "nightLandTimes")
        night_land_input.clear()
        night_land_input.send_keys(val)
    except Exception as e:
        print(f"夜间着陆次数输入失败: {e}")

    
    # 提取训练日期，作为日期前缀
    training_date_str = data.get("training_date", "").strip()

    # 出发时刻 takeoffTime
    try:
        time_str = data.get("start_time", "").strip()
        val = f"{training_date_str} {time_str}"  # 拼接成完整格式
        takeoff_input = driver.find_element(By.NAME, "takeoffTime")
        
        # 去掉 readonly 属性
        driver.execute_script("arguments[0].removeAttribute('readonly')", takeoff_input)
        
        # 设置值并触发 input 和 change 事件
        driver.execute_script("""
            arguments[0].value = arguments[1];
            arguments[0].setAttribute('value', arguments[1]);
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        """, takeoff_input, val)
        
        # print(f"出发时刻设置成功: {val}")

    except Exception as e:
        print(f"出发时刻输入失败: {e}")

    # 到达时刻 landingTime
    try:
        time_str = data.get("end_time", "").strip()
        val = f"{training_date_str} {time_str}"  # 拼接成完整格式
        landing_input = driver.find_element(By.NAME, "landingTime")
        
        # 去掉 readonly 属性
        driver.execute_script("arguments[0].removeAttribute('readonly')", landing_input)
        
        # 设置值并触发 input 和 change 事件
        driver.execute_script("""
            arguments[0].value = arguments[1];
            arguments[0].setAttribute('value', arguments[1]);
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        """, landing_input, val)
        
        # print(f"到达时刻设置成功: {val}")
    except Exception as e:
        print(f"到达时刻输入失败: {e}")

    # 点击空白区域关闭可能的弹窗或下拉
    body = driver.find_element(By.TAG_NAME, "body")
    ActionChains(driver).move_to_element_with_offset(body, 0, 0).click().perform()


    # 找到页面 body 元素
    body = driver.find_element(By.TAG_NAME, "body")
    # 在 (0,0) 位置点击一次，或根据需要调整偏移量
    ActionChains(driver).move_to_element_with_offset(body, 0, 0).click().perform()

    
    # ***************** 时间 ***********************
    
    # 通用函数：从 data 读取 HH:MM 并拆分
    def fill_time(div_id, field_name):
        try:
            val = data.get(field_name, "00:00")
            hh, mm = val.split(":", 1)
            container = driver.find_element(By.ID, div_id)
            Select(container.find_element(By.CLASS_NAME, "timeHours")).select_by_visible_text(hh)
            Select(container.find_element(By.CLASS_NAME, "timeMinute")).select_by_visible_text(mm)
        except Exception as e:
            print(f"{field_name} 设置失败: {e}")

    # 转场时间 transitionsTimeDiv
    fill_time("transitionsTimeDiv", "transit_time")
    # spic时间 spicTimeDiv
    fill_time("spicTimeDiv", "spic_time")
    # 仪表时间 meterTimeDiv
    fill_time("meterTimeDiv", "instrument_time")

    # 单飞时间 soloFlyTimeDiv
    fill_time("soloFlyTimeDiv", "solo_time'")

    # 带飞时间 instrTimeDiv
    fill_time("instrTimeDiv", "instructor_time")
    # 昼间训练时间 dayTrainTimeDiv
    fill_time("dayTrainTimeDiv", "day_duration")
    # 夜间训练时间 nightTrainTimeDiv
    fill_time("nightTrainTimeDiv", "night_duration")
    
    # 备注 textarea
    try:
        remark_input = wait.until(EC.presence_of_element_located((By.NAME, "remark")))
        remark_input.clear()
        remark_input.send_keys(data.get("remark", ""))
    except Exception as e:
        print(f"评语输入失败: {e}")
    # 填写完成
    print("填写完成,请检查数据是否正确。")