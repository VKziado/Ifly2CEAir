# FSD.py
from selenium.webdriver.support.ui import Select

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from utils import get_window_handle_by_keyword
from utils import parse_timeline_on_page, transform_to_form_data,check_target_pages


def read_simulator_records(driver):
    """读取模拟机记录"""

    try:
        # ===== 使用你已有的检测函数 =====
        if not check_target_pages(driver):
            print("❌ 未检测到 iFly 或 东航雏鹰 页面，请检查环境")
            return None

        # ===== 原逻辑 =====
        handle = get_window_handle_by_keyword(driver, "fms.ifly.top")
        driver.switch_to.window(handle)

        ftd_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "FTD记录 - 时间线"))
        )
        ftd_link.click()

        raw_data = parse_timeline_on_page(driver)

        if not raw_data:
            print("❌ 未解析到数据")
            return None

        formatted_records = transform_to_form_data(raw_data)

        

        return formatted_records

    except Exception as e:
        print("❌ 读取模拟机记录失败，请检查环境")
        print(e)
        return None
    

current_index = 0
records_cache = []
driver_global = None

def preview_current():
    global current_index, records_cache

    if current_index >= len(records_cache):
        print("🎉 所有记录处理完毕！")
        return

    data = records_cache[current_index]

    print(f"\n{'='*50}")
    print(f"当前记录 {current_index+1}/{len(records_cache)}")
    print(f"日期: {data['trainingDate']}")
    print(f"类型: {data['trainModel']}")
    # 关键时间
    print(f"起始时刻: {data['M_takeoffTime']}")
    print(f"结束时刻: {data['M_landingTime']}")
    print(f"训练时长: {data['M_trainTime']}")
    
    print(f"{'='*50}")

def start_fill(form_data_list, driver):
    global current_index, records_cache, driver_global

    records_cache = form_data_list
    current_index = 0
    driver_global = driver

    print(f"✅ 开始录入，共 {len(records_cache)} 条")

    preview_current()

def fill_current():
    global current_index, records_cache, driver_global

    if current_index >= len(records_cache):
        print("没有可填写的数据")
        return

    data = records_cache[current_index]
    driver = driver_global

    handle = get_window_handle_by_keyword(driver, "pilot.ceair.com")
    if handle:
        driver.switch_to.window(handle)

    try:
        print(f"\n📝 正在填写第 {current_index+1}/{len(records_cache)} 条记录...")

        # ===== 页面检查 =====
        try:
            WebDriverWait(driver, 10).until(EC.title_contains("训练任务上报"))
        except Exception as e:
            print("❌ 未进入训练任务上报页面:", e)
            return

        # ===== 如果在履历页，点击新增 =====
        if "训练任务上报履历" in driver.title:
            try:
                button = driver.find_element(By.XPATH, "//button[@class='contTextCls' and contains(@onclick, 'newAndEdit')]")
                button.click()
            except Exception as e:
                print(f"⚠️ 点击新增按钮失败: {e}")

        wait = WebDriverWait(driver, 10)

        # ==========================================
        # 1. 训练机型
        # ==========================================
        try:
            train_model_name = "trainModel" if driver.find_elements(By.NAME, "trainModel") else "trainType"
            train_model_select = Select(wait.until(EC.presence_of_element_located((By.NAME, train_model_name))))
            val = data.get("trainModel", "")
            if val:
                train_model_select.select_by_value(val)
        except Exception as e:
            print(f"训练机型选择失败: {e}")

        # ==========================================
        # 2. 训练日期
        # ==========================================
        try:
            val = data.get("trainingDate", "")
            training_input = driver.find_element(By.NAME, "trainingDate")
            driver.execute_script("arguments[0].removeAttribute('readonly')", training_input)
            driver.execute_script("""
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """, training_input, val)
        except Exception as e:
            print(f"训练日期输入失败: {e}")

        # ==========================================
        # 3. 模拟机信息（文本框）
        # ==========================================
        text_fields = {
            "M_ftdModel": "M_ftdModel",
            "M_ftdGrade": "M_ftdGrade",
            "M_trainIns": "M_trainIns",
        }

        for html_name, data_key in text_fields.items():
            try:
                val = data.get(data_key, "")
                if val:
                    elem = driver.find_element(By.NAME, html_name)
                    elem.clear()
                    elem.send_keys(val)
            except Exception as e:
                print(f"文本框 {html_name} 填写失败: {e}")

        # ==========================================
        # 4. 时间填写
        # ==========================================
        def fill_time(div_id, field_name):
            try:
                val = data[field_name]
                hh, mm = val.split(":", 1)
                container = driver.find_element(By.ID, div_id)
                Select(container.find_element(By.CLASS_NAME, "timeHours")).select_by_visible_text(hh)
                Select(container.find_element(By.CLASS_NAME, "timeMinute")).select_by_visible_text(mm)
                # print(f"   ✅ {field_name}: {val}")
            except KeyError:
                print(f"   ⚠️ {field_name} 不存在")
            except Exception as e:
                print(f"   ❌ {field_name} 失败: {e}")

        fill_time("M_trainTimeDiv", "M_trainTime")
        fill_time("M_teachTimeDiv", "M_teachTime")

        # 起飞时间
        try:
            val = data["M_takeoffTime"]
            elem = driver.find_element(By.NAME, "M_takeoffTime")
            driver.execute_script("""
                arguments[0].removeAttribute('readonly');
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """, elem, val)
        except Exception as e:
            print(f"M_takeoffTime 设置失败: {e}")

        # 落地时间
        try:
            val = data["M_landingTime"]
            elem = driver.find_element(By.NAME, "M_landingTime")
            driver.execute_script("""
                arguments[0].removeAttribute('readonly');
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """, elem, val)
        except Exception as e:
            print(f"M_landingTime 设置失败: {e}")

        # ==========================================
        # 5. 着陆次数
        # ==========================================
        try:
            if data.get("M_dayLandTimes"):
                driver.find_element(By.NAME, "M_dayLandTimes").send_keys(data["M_dayLandTimes"])
            if data.get("M_nightLandTimes"):
                driver.find_element(By.NAME, "M_nightLandTimes").send_keys(data["M_nightLandTimes"])
        except Exception as e:
            print(f"着陆次数填写失败: {e}")

        # ==========================================
        # 6. 评语
        # ==========================================
        try:
            remark_input = wait.until(EC.presence_of_element_located((By.NAME, "remark")))
            remark_input.clear()
            remark_input.send_keys(data.get("M_comment", ""))
        except Exception as e:
            print(f"评语输入失败: {e}")

        # ==========================================
        # 完成
        # ==========================================
        print(f"✅ 第 {current_index+1} 条填写完成，请手动提交")

    except Exception as e:
        print(f"❌ 填写失败: {e}")


def next_record():
    global current_index, records_cache

    if current_index >= len(records_cache) - 1:
        print("⚠️ 已经是最后一条了")
        return

    current_index += 1
    print(f"➡️ 切换到第 {current_index+1} 条")
    preview_current()


def prev_record():
    global current_index

    if current_index <= 0:
        print("⚠️ 已经是第一条了")
        return

    current_index -= 1
    print(f"⬅️ 返回到第 {current_index+1} 条")
    preview_current()

def fill_form_interactive(form_data_list, driver):
   

    total = len(form_data_list)
    
    for i, data in enumerate(form_data_list):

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


              
        
        # --- 交互询问 ---
        while True:

            # --- 打印待填信息 (工单预览) ---
            print(f"\n{'='*60}")
            print(f"  📋 待填记录预览: 第 {i+1}/{total} 条")
            print(f"{'='*60}")
            
            # 1. 基础信息
            print(f"  📅 训练日期: {data['trainingDate']}")
            print(f"  🚁 训练类型: {data['trainModel']}")
            
            # 2. 设备信息
            print(f"\n  💻 航空器型号: {data['M_ftdModel']}")
            print(f"  🏅 模拟机等级: {data['M_ftdGrade']}")
            print(f"  🏢 训练机构: {data['M_trainIns']}")
            
            # 3. 关键时间
            print(f"\n  ⏱️ 起始时刻: {data['M_takeoffTime']}")
            print(f"  ⏱️ 结束时刻: {data['M_landingTime']}")
            print(f"  ⌛ 训练时长: {data['M_trainTime']}")
            print(f"  ⌛ 仪表时间: {data['M_meterTime']}")
            
            # 4. 其他数据
            # print(f"\n  🎯 进近方式: {data['M_approachType']}")
            print(f"  ☀️ 昼间着陆: {data['M_dayLandTimes']} 次")
            print(f"  🌙 夜间着陆: {data['M_nightLandTimes']} 次")
            print(f"  📝 教员评语: {data['M_comment']}")
            
            print(f"{'='*60}")

            user_input = input(f">>> 按 [回车] 填写第{i+1}/{total}条, 输入 's' 跳过, 输入 'q' 退出: ").lower().strip()  
            if user_input == 'q' or user_input == 'quit':
                print("\n🛑 用户选择退出，程序结束。")
                input("按回车键关闭浏览器...")
                driver.quit()
                return # 直接结束函数
            
            elif user_input == 's' or user_input == 'skip':
                print(f"⏭️ 已跳过第 {i+1} 条记录。")
                break # 跳出 while 循环，进入下一个 for 循环（下一条记录）
            
            elif user_input == '': # 回车键
                # 开始填表逻辑
                try:
                    print("  📝 正在填写表单...")

                    # 检查标题并点击加号按钮
                    if "训练任务上报履历" in driver.title:
                        button = driver.find_element(By.XPATH, "//button[@class='contTextCls' and contains(@onclick, 'newAndEdit')]")
                        button.click()


                    # 训练机型 select，页面名称可能是trainModel或trainType，注意确认
                    train_model_name = "trainModel" if driver.find_elements(By.NAME, "trainModel") else "trainType"
                    try:
                        train_model_select = Select(wait.until(EC.presence_of_element_located((By.NAME, train_model_name))))
                        train_model_value = data['trainModel']
                        if train_model_value:
                            train_model_select.select_by_value(train_model_value)
                    except Exception as e:
                        print(f"训练机型选择失败: {e}")
                    
                    # 训练日期 trainingDate
                    try:
                        val = data['trainingDate']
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

                    
                     # ==========================================
                    # 3. 模拟机信息与下拉框 (新补充)
                    # ==========================================
                    # 文本框映射: HTML name -> data key
                    text_fields = {
                        "M_ftdModel": "M_ftdModel",      # 模拟机型号
                        "M_ftdGrade": "M_ftdGrade",      # 模拟机等级
                        "M_trainIns": "M_trainIns",      # 训练机构
                    }
                    
                    # 下拉框映射 (单选)
                    select_fields = {
                        "M_trainType": "M_trainType",    # 训练类别
                        "M_isPass": "M_isPass",          # 是否通过
                        "M_trainStage": "M_trainStage",  # 训练阶段
                    }

                    # 填写文本框
                    for html_name, data_key in text_fields.items():
                        try:
                            val = data.get(data_key, "")
                            if val:
                                elem = driver.find_element(By.NAME, html_name)
                                elem.send_keys(val)
                        except Exception as e:
                            print(f"文本框 {html_name} 填写失败: {e}")

                    # ==========================================
                    # ==========================================
                    #  时间部分
                    # ==========================================

                    # 通用函数：从 data 字典读取 HH:MM 并拆分
                    def fill_time(div_id, field_name):
                        try:
                            val = data[field_name]  # 直接从字典取值
                            hh, mm = val.split(":", 1)
                            container = driver.find_element(By.ID, div_id)
                            Select(container.find_element(By.CLASS_NAME, "timeHours")).select_by_visible_text(hh)
                            Select(container.find_element(By.CLASS_NAME, "timeMinute")).select_by_visible_text(mm)
                            # print(f"   ✅ {field_name} 设置成功: {val}")
                        except KeyError:
                            # 如果 data 字典里没有这个 key，说明该项为空，跳过即可
                            print(f"   ⚠️ {field_name} 在数据中未找到，已跳过")
                        except Exception as e:
                            print(f"   ❌ {field_name} 设置失败: {e}")

                    # 调用函数填写各个时间
                    # 注意：这里的第一个参数是 HTML 中的 div 容器的 id
                    # fill_time("M_meterTimeDiv", "M_meterTime")  # 仪表时间 (id 为 M_meterTimeDiv)
                    fill_time("M_trainTimeDiv", "M_trainTime")  # 训练时间 (id 应为 M_trainTimeDiv)
                    fill_time("M_teachTimeDiv", "M_teachTime")  # 教学时间 (id 应为 M_teachTimeDiv)

                    # 起始和结束时刻，直接从 data 字典读取完整时间字符串并填充
                    try:
                        takeoff_val = data["M_takeoffTime"]  # 例如 "2026-03-16 17:45"
                        elem = driver.find_element(By.NAME, "M_takeoffTime")
                        driver.execute_script("""
                            arguments[0].removeAttribute('readonly');
                            arguments[0].value = arguments[1];
                            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                        """, elem, takeoff_val)
                    except KeyError:
                        print(f"   ⚠️ M_takeoffTime 在数据中未找到，已跳过")
                    except Exception as e:
                        print(f"   ❌ M_takeoffTime 设置失败: {e}")

                    try:
                        landing_val = data["M_landingTime"]  # 例如 "2026-03-16 18:45"
                        elem = driver.find_element(By.NAME, "M_landingTime")
                        driver.execute_script("""
                            arguments[0].removeAttribute('readonly');
                            arguments[0].value = arguments[1];
                            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                        """, elem, landing_val)
                    except KeyError:
                        print(f"   ⚠️ M_landingTime 在数据中未找到，已跳过")
                    except Exception as e:
                        print(f"   ❌ M_landingTime 设置失败: {e}")

                    # print("  🕐 时间信息填写完成。")
                    # ==========================================
                    # 7. 着陆次数
                    # ==========================================
                    try:
                        day_land = data.get("M_dayLandTimes", "")
                        night_land = data.get("M_nightLandTimes", "")
                        
                        if day_land:
                            driver.find_element(By.NAME, "M_dayLandTimes").send_keys(day_land)
                        if night_land:
                            driver.find_element(By.NAME, "M_nightLandTimes").send_keys(night_land)
                    except Exception as e:
                        print(f"着陆次数填写失败: {e}")

                    # 评语
                    try:
                        remark_input = wait.until(EC.presence_of_element_located((By.NAME, "remark")))
                        remark_input.clear()
                        remark_input.send_keys(data['M_comment'])
                    except Exception as e:
                        print(f"评语输入失败: {e}")
                    # 填写完成
                    
                    print(f"{i+1}/{total} 填写完成,请检查数据是否正确。")
                    # 等待用户按回车，准备处理下一条
                    input("提交后，按 [回车] 键加载下一条记录...")
                    break
                
                except Exception as e:
                    print(f"  ❌ 填写出错: {e}")
                    print("  请检查页面是否已打开，或元素名称是否正确。")
                    # 出错后不自动退出，让用户选择是重试还是跳过
                    continue 
            
            
            
            
            
            
            else:
                print("  无效输入，请重试。")

    print("\n🎉 所有记录处理完毕！")

