import tkinter as tk
from tkinter import ttk, messagebox
import sys

class TextRedirector:
    """将 print 输出重定向到 Text 控件"""
    def __init__(self, text_widget):
        self.text_widget = text_widget

    def write(self, msg):
        self.text_widget.insert(tk.END, msg)
        self.text_widget.see(tk.END)

    def flush(self):
        pass


def create_ui(
    check_env_callback,
    open_browser_callback,
    read_record_callback=None,
    input_record_callback=None,
    skip_callback=None,
    next_callback=None,
    connect_browser_callback=None, 
    real_read_callback=None,
    real_input_callback=None,
    version="v2.0.0",
    date="2026.04.01",
    author="newMark Studio"           
):
    root = tk.Tk()
    root.title("lu了吗")
    root.geometry("800x450")
    root.minsize(650, 380)

   

    # ===== 菜单栏（一级菜单直接显示帮助和声明） =====
    menubar = tk.Menu(root)
    menubar.add_command(label="帮助", command=lambda: messagebox.showinfo("帮助", "1.需要谷歌浏览器，安装完成后先检测环境并从本软件中打开\n2.在打开的浏览器中打开ifly以及东航雏鹰日报履历页面\n3.真机需要先在ifly中点开需要录入的飞行记录详情，再依次点击读取，录入\n4.由于数据区别，飞行类型（检查/考试）需要自行注意\n5.模拟机直接点击读取记录，再依次选择是否录入"))
    menubar.add_command(label="声明", command=lambda: messagebox.showinfo("声明", "本软件仅仅用于辅助填写信息\n请务必仔细检查信息是否正确\n若因使用本软件造成的信息填写错误\n后果自负"))
    menubar.add_command(
    label="版本信息",
    command=lambda: messagebox.showinfo(
        "版本信息",
        f"软件版本: {version}\n日期: {date}\n作者: {author}"
    )
)
    root.config(menu=menubar)

    # ===== 顶部按钮 =====
    top_frame = ttk.Frame(root)
    top_frame.grid(row=0, column=0, sticky="ew", pady=5)
    top_frame.columnconfigure(0, weight=1)
    top_frame.columnconfigure(1, weight=1)
    top_frame.columnconfigure(2, weight=1)
    
    ttk.Button(top_frame, text="环境检测", command=lambda: check_env_callback(root)).grid(row=0, column=0, padx=5)
    ttk.Button(top_frame, text="打开浏览器", command=open_browser_callback).grid(row=0, column=1, padx=5)

    # ===== 模式切换勾选框 =====
    mode_var = tk.StringVar(value="real")  # 默认真机模式

    def switch_mode():
        mode = mode_var.get()
        if mode == "real":
            for w in sim_widgets:
                w.config(state="disabled")
            for w in real_widgets:
                w.config(state="normal")
        else:
            for w in sim_widgets:
                w.config(state="normal")
            for w in real_widgets:
                w.config(state="disabled")

    mode_check = ttk.Checkbutton(
        top_frame,
        text="真机模式",
        variable=mode_var,
        onvalue="real",
        offvalue="sim",
        command=switch_mode
    )
    mode_check.grid(row=0, column=2, padx=5)

    # ===== 中间区域（真机/模拟机） =====
    main_frame = ttk.Frame(root)
    main_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
    main_frame.columnconfigure(0, weight=1, uniform="group")
    main_frame.columnconfigure(1, weight=1, uniform="group")
    main_frame.rowconfigure(0, weight=0)  # 固定中间按钮区域高度

    # 左侧：真机
    left_frame = ttk.LabelFrame(main_frame, text="真机", padding=10)
    left_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
    left_frame.columnconfigure(0, weight=1)
    
    real_btn_frame = ttk.Frame(left_frame)
    real_btn_frame.pack(pady=5)
    btn_connect = ttk.Button(real_btn_frame, text="连接浏览器", command=connect_browser_callback)
    btn_read = ttk.Button(real_btn_frame, text="读取记录", command=real_read_callback)
    btn_input = ttk.Button(real_btn_frame, text="录入记录", command=real_input_callback)
    btn_connect.grid(row=0, column=0, padx=5, pady=5)
    btn_read.grid(row=0, column=1, padx=5, pady=5)
    btn_input.grid(row=0, column=2, padx=5, pady=5)
    real_widgets = [btn_connect, btn_read, btn_input]

    # 右侧：模拟机
    right_frame = ttk.LabelFrame(main_frame, text="模拟机", padding=10)
    right_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
    right_frame.columnconfigure(0, weight=1)
    
    sim_row1 = ttk.Frame(right_frame)
    sim_row1.pack(pady=5)
    btn_read_sim = ttk.Button(sim_row1, text="读取记录", command=read_record_callback)
    btn_input_sim = ttk.Button(sim_row1, text="录入", command=input_record_callback)
    btn_read_sim.pack(side="left", padx=5)
    btn_input_sim.pack(side="left", padx=5)
    
    sim_row2 = ttk.Frame(right_frame)
    sim_row2.pack(pady=5)
    btn_next = ttk.Button(sim_row2, text="下一条", command=skip_callback)
    btn_prev = ttk.Button(sim_row2, text="上一条", command=next_callback)
    btn_next.pack(side="left", padx=5)
    btn_prev.pack(side="left", padx=5)
    sim_widgets = [btn_read_sim, btn_input_sim, btn_next, btn_prev]

    # 初始化状态
    switch_mode()

    # ===== 输出框（信息框随窗口扩大） =====
    output_frame = ttk.Frame(root)
    output_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)
    output_frame.columnconfigure(0, weight=1)
    output_frame.rowconfigure(0, weight=1)
    text_output = tk.Text(output_frame, wrap="word")
    text_output.grid(row=0, column=0, sticky="nsew")
    scrollbar = ttk.Scrollbar(output_frame, command=text_output.yview)
    scrollbar.grid(row=0, column=1, sticky="ns")
    text_output.config(yscrollcommand=scrollbar.set)

    # ===== 自适应布局 =====
    root.rowconfigure(1, weight=0)  # 中间按钮区高度固定
    root.rowconfigure(2, weight=1)  # 输出框占用剩余空间，随窗口扩大
    root.columnconfigure(0, weight=1)

    # 重定向 print
    sys.stdout = TextRedirector(text_output)
    sys.stderr = TextRedirector(text_output)

    return root