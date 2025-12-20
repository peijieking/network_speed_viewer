import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import matplotlib
matplotlib.use('TkAgg')
# 配置 matplotlib 使用中文字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']  # Windows 系统常用中文字体
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import psutil
import time
import threading
import json
import os
from datetime import datetime

class NetworkSpeedViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("网速查看器")
        self.root.geometry("800x600")
        
        # 初始化变量
        self.download_speed = 0
        self.upload_speed = 0
        self.download_history = []
        self.upload_history = []
        self.time_history = []
        self.max_data_points = 60  # 最多显示60个数据点
        self.running = True
        self.traffic_data = self.load_traffic_data()
        
        # 创建界面
        self.create_widgets()
        
        # 启动网速监控线程
        self.monitor_thread = threading.Thread(target=self.monitor_network_speed)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        # 启动UI更新线程
        self.update_ui()

    def create_widgets(self):
        # 主容器
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        
        # 上半部分：实时网速显示
        speed_frame = ttk.Labelframe(main_frame, text="实时网速", padding=10)
        speed_frame.pack(fill=X, pady=(0, 10))
        
        # 下载速度
        download_label = ttk.Label(speed_frame, text="下载速度:")
        download_label.grid(row=0, column=0, padx=5, pady=5, sticky=W)
        self.download_var = tk.StringVar(value="0.00 KB/s")
        download_display = ttk.Label(speed_frame, textvariable=self.download_var, font=("Arial", 16))
        download_display.grid(row=0, column=1, padx=5, pady=5, sticky=W)
        
        # 上传速度
        upload_label = ttk.Label(speed_frame, text="上传速度:")
        upload_label.grid(row=1, column=0, padx=5, pady=5, sticky=W)
        self.upload_var = tk.StringVar(value="0.00 KB/s")
        upload_display = ttk.Label(speed_frame, textvariable=self.upload_var, font=("Arial", 16))
        upload_display.grid(row=1, column=1, padx=5, pady=5, sticky=W)
        
        # 下半部分：折线图和控制
        chart_frame = ttk.Labelframe(main_frame, text="网速趋势", padding=10)
        chart_frame.pack(fill=BOTH, expand=YES)
        
        # 控制按钮
        control_frame = ttk.Frame(chart_frame)
        control_frame.pack(fill=X, pady=(0, 10))
        
        refresh_btn = ttk.Button(control_frame, text="刷新图表", command=self.refresh_chart, bootstyle=SUCCESS)
        refresh_btn.pack(side=LEFT, padx=5)
        
        stats_btn = ttk.Button(control_frame, text="流量统计", command=self.show_traffic_stats, bootstyle=INFO)
        stats_btn.pack(side=LEFT, padx=5)
        
        # 折线图
        self.fig = Figure(figsize=(7, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_title("网速变化趋势")
        self.ax.set_xlabel("时间")
        self.ax.set_ylabel("速度 (KB/s)")
        self.ax.grid(True)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=YES)

    def monitor_network_speed(self):
        old_bytes_sent = psutil.net_io_counters().bytes_sent
        old_bytes_recv = psutil.net_io_counters().bytes_recv
        
        while self.running:
            time.sleep(1)
            
            new_stats = psutil.net_io_counters()
            new_bytes_sent = new_stats.bytes_sent
            new_bytes_recv = new_stats.bytes_recv
            
            # 计算速度 (KB/s)
            self.upload_speed = (new_bytes_sent - old_bytes_sent) / 1024
            self.download_speed = (new_bytes_recv - old_bytes_recv) / 1024
            
            old_bytes_sent = new_bytes_sent
            old_bytes_recv = new_bytes_recv
            
            # 更新历史数据
            current_time = time.strftime("%H:%M:%S")
            self.download_history.append(self.download_speed)
            self.upload_history.append(self.upload_speed)
            self.time_history.append(current_time)
            
            # 保持数据点数量
            if len(self.download_history) > self.max_data_points:
                self.download_history.pop(0)
                self.upload_history.pop(0)
                self.time_history.pop(0)
            
            # 更新流量统计
            self.update_traffic_data()

    def update_ui(self):
        # 更新速度显示
        self.download_var.set(f"{self.download_speed:.2f} KB/s")
        self.upload_var.set(f"{self.upload_speed:.2f} KB/s")
        
        # 更新图表
        self.update_chart()
        
        self.root.after(1000, self.update_ui)

    def update_chart(self):
        self.ax.clear()
        self.ax.set_title("网速变化趋势")
        self.ax.set_xlabel("时间")
        self.ax.set_ylabel("速度 (KB/s)")
        self.ax.grid(True)
        
        if self.time_history:
            # 只显示部分时间标签避免重叠
            x_ticks = range(len(self.time_history))
            self.ax.plot(x_ticks, self.download_history, label="下载", color="blue")
            self.ax.plot(x_ticks, self.upload_history, label="上传", color="green")
            self.ax.set_xticks(x_ticks[::5])
            self.ax.set_xticklabels(self.time_history[::5], rotation=45)
            self.ax.legend()
        
        self.canvas.draw()

    def refresh_chart(self):
        # 清空历史数据并刷新
        self.download_history = []
        self.upload_history = []
        self.time_history = []
        self.update_chart()

    def load_traffic_data(self):
        if os.path.exists("traffic_stats.json"):
            with open("traffic_stats.json", "r") as f:
                return json.load(f)
        return {}

    def save_traffic_data(self):
        with open("traffic_stats.json", "w") as f:
            json.dump(self.traffic_data, f, indent=4)

    def update_traffic_data(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.traffic_data:
            self.traffic_data[today] = {"download": 0, "upload": 0}
        
        # 转换为MB并累加
        self.traffic_data[today]["download"] += self.download_speed / 1024
        self.traffic_data[today]["upload"] += self.upload_speed / 1024

    def show_traffic_stats(self):
        stats_window = ttk.Toplevel(self.root)
        stats_window.title("流量统计")
        stats_window.geometry("500x400")
        
        # 创建滚动条
        canvas = tk.Canvas(stats_window)
        scrollbar = ttk.Scrollbar(stats_window, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 显示每日统计
        ttk.Label(scrollable_frame, text="每日流量统计", font=("Arial", 14, "bold")).pack(pady=10)
        
        for date in sorted(self.traffic_data.keys(), reverse=True):
            stats = self.traffic_data[date]
            frame = ttk.Frame(scrollable_frame)
            frame.pack(fill=X, padx=10, pady=5)
            
            date_label = ttk.Label(frame, text=date, width=15)
            date_label.pack(side=LEFT, padx=5)
            
            download_label = ttk.Label(frame, text=f"下载: {stats['download']:.2f} MB")
            download_label.pack(side=LEFT, padx=5)
            
            upload_label = ttk.Label(frame, text=f"上传: {stats['upload']:.2f} MB")
            upload_label.pack(side=LEFT, padx=5)

    def on_closing(self):
        self.running = False
        self.save_traffic_data()
        self.root.destroy()

if __name__ == "__main__":
    root = ttk.Window(themename="cosmo")
    app = NetworkSpeedViewer(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()